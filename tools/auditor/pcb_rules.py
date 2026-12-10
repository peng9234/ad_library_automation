"""R3 checks using layer artwork and dimensions recovered from the PcbLib."""

from collections import defaultdict
from dataclasses import replace
from itertools import combinations
from math import hypot

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from .checks import check, na
from .pcb_geometry import (
    EPS, artwork, copper_clearance, courtyard, layer_pads, mask_clearance, mask_windows,
    hole_axis, hole_shape, pad_shape, region_shape, silk_clearance, thermal_paste, track_axis,
)

PAD_TOLERANCE_MM = 0.01
FINE_PITCH_ABSOLUTE_FLOOR_MM = 0.10
SLOT_ANGLE_TOLERANCE_DEG = 0.5
ARC_ANGLE_TOLERANCE_DEG = 0.5
PAD_ARC_LAYERS = {"TopLayer", "TopSolder", "TopPaste"}


def _match_geometry(matrix):
    assignments = {}

    def assign(target, seen):
        for j, error in enumerate(matrix[target]):
            if error <= PAD_TOLERANCE_MM + 1e-12 and j not in seen:
                seen.add(j)
                if j not in assignments or assign(assignments[j], seen):
                    assignments[j] = target
                    return True
        return False

    if all(assign(i, set()) for i in range(len(matrix))):
        return max((matrix[i][j] for j, i in assignments.items()), default=0.0)
    return None


def arc_match_error(candidate, target):
    if candidate["layer"] != target.layer:
        return float("inf")
    start, end = candidate["start_deg"], candidate["end_deg"]
    full_sweep = abs(end - start) >= 360 - ARC_ANGLE_TOLERANCE_DEG
    if abs(target.end_deg - target.start_deg) >= 360:
        if not full_sweep:
            return float("inf")
    elif (end - start) % 360 == 0 or any(
        abs((actual - expected + 180) % 360 - 180) > ARC_ANGLE_TOLERANCE_DEG
        for actual, expected in ((start, target.start_deg), (end, target.end_deg))
    ):
        return float("inf")
    return max(hypot(candidate["cx_mm"] - target.center_mm[0], candidate["cy_mm"] - target.center_mm[1]),
               abs(candidate["radius_mm"] - target.radius_mm), abs(candidate["width_mm"] - target.width_mm))


def _region_match_error(candidate, actual, target, expected):
    if candidate["layer"] != target.layer or candidate["kind"] != 0 or not actual.is_valid or not actual.area:
        return float("inf")
    # Compare the boundary and the changed area in equivalent millimetres.
    return max(actual.boundary.hausdorff_distance(expected.boundary),
               actual.symmetric_difference(expected).area / max(actual.length, expected.length))


def pads(ctx):
    expected, actual = defaultdict(list), defaultdict(list)
    for pad in ctx.expected_fp.pads:
        expected[pad.designator].append(pad)
    for pad in ctx.footprint["pads"]:
        actual[pad["designator"]].append(pad)
    errors = []
    worst = 0.0
    for name in sorted(expected.keys() | actual.keys()):
        a, e = actual[name], expected[name]
        if len(a) != len(e):
            errors.append(f"{name}: {len(a)} saved, {len(e)} expected")
            continue
        # Match composite pads by a one-to-one bipartite assignment on all attributes.
        def match(candidate, target):
            error = max(abs(candidate[k] - getattr(target, k)) for k in (
                "x_mm", "y_mm", "width_mm", "height_mm"
            ))
            error = max(error, abs(candidate["hole_mm"] - (target.hole_mm or 0)),
                        abs(candidate["solder_mask_exp_mm"]-target.solder_mask_expansion_mm),
                        abs(candidate["paste_mask_exp_mm"]-target.paste_mask_expansion_mm))
            slotted = target.slot_length_mm is not None
            slot_angle_error = 0.0
            if slotted:
                error = max(error, abs(candidate["slot_length_mm"] - target.slot_length_mm))
                angle_delta = candidate["slot_rotation_deg"] - target.slot_rotation_deg
                slot_angle_error = abs((angle_delta + 90) % 180 - 90)
            category_matches = (
                candidate["layer"] == target.layer and candidate["shape"] == target.shape
                and candidate["plated"] == target.plated and candidate["stack_mode"] == 0
                and candidate["hole_shape"] == (2 if slotted else 0)
                and slot_angle_error <= SLOT_ANGLE_TOLERANCE_DEG
                and all(abs(offset) <= EPS for offset in candidate["hole_offset_mm"])
                and candidate["tenting_top"] != target.solder_mask_enabled
                and candidate["paste_enabled"] == target.paste_mask_enabled
                and abs(candidate["corner_radius_pct"] - round(target.corner_radius_pct)) <= 1e-8
                and abs(candidate["rotation_deg"] % 360) <= 1e-8
            )
            return error if category_matches else float("inf")

        deviation = _match_geometry([[match(candidate, target) for candidate in a] for target in e])
        if deviation is None:
            errors.append(f"{name}: incompatible pad or hole shape, dimensions, slot angle, or manufacturing settings")
        else:
            worst = max(worst, deviation)
    saved_arcs = [arc for arc in ctx.footprint.get("arcs", ()) if arc["layer"] in PAD_ARC_LAYERS]
    expected_arcs = getattr(ctx.expected_fp, "pad_arcs", ())
    if len(saved_arcs) != len(expected_arcs):
        errors.append(f"{len(saved_arcs)} saved pad arcs, {len(expected_arcs)} expected")
    else:
        deviation = _match_geometry([[arc_match_error(candidate, target) for candidate in saved_arcs]
                                     for target in expected_arcs])
        if deviation is None:
            errors.append("pad arcs do not match layer, center, radius, width or angles one-to-one")
        else:
            worst = max(worst, deviation)
    saved_regions = ctx.footprint.get("regions", ())
    expected_regions = getattr(ctx.expected_fp, "regions", ())
    if len(saved_regions) != len(expected_regions):
        errors.append(f"{len(saved_regions)} saved pad regions, {len(expected_regions)} expected")
    else:
        saved_shapes = [(region, region_shape(region)) for region in saved_regions]
        expected_shapes = [(region, Polygon(region.points_mm)) for region in expected_regions]
        deviation = _match_geometry([
            [_region_match_error(candidate, saved_shape, target, expected_shape)
             for candidate, saved_shape in saved_shapes]
            for target, expected_shape in expected_shapes
        ])
        if deviation is None:
            errors.append("pad regions do not match layer, kind or polygon geometry one-to-one")
        else:
            worst = max(worst, deviation)
    return check(not errors and bool(actual),
                 f"{sum(map(len, actual.values()))} pads, {len(saved_arcs)} pad arcs, "
                 f"{len(saved_regions)} pad regions; "
                 f"largest matched deviation {worst:.6g} mm (limit {PAD_TOLERANCE_MM:g} mm, "
                 f"slot and arc angles {SLOT_ANGLE_TOLERANCE_DEG:g} deg); {errors}")


def origin(ctx):
    footprint = ctx.footprint
    package = ctx.spec.package
    nominal = ctx.expected_fp
    pads_by_id = {p["designator"]: p for p in footprint["pads"]}
    first = package.pin1_designator or (
        "1" if any(p.designator == "1" for p in nominal.pads) else nominal.pads[0].designator
    )
    pin1 = pads_by_id[first]
    expected = next(p for p in nominal.pads if p.designator == first)
    x, y = pin1["x_mm"], pin1["y_mm"]
    delta = hypot(x-expected.x_mm, y-expected.y_mm)
    center_x = (nominal.body_bounds.xmin + nominal.body_bounds.xmax)/2
    center_y = (nominal.body_bounds.ymin + nominal.body_bounds.ymax)/2
    quadrant = package.pin1_quadrant
    side_ok = x >= center_x - EPS if quadrant.endswith("right") else x <= center_x + EPS
    row_ok = (quadrant in {"left", "right"}
              or (y <= center_y + EPS if quadrant.startswith("bottom") else y >= center_y - EPS))
    z = package.origin_convention != "tht_pin_1" or hypot(x, y) <= EPS
    return check(delta <= PAD_TOLERANCE_MM and side_ok and row_ok and z,
                 f"Pin {first} at ({x:.6g}, {y:.6g}) mm; delta {delta:.6g} mm; "
                 f"{package.origin_convention}, {package.pin1_quadrant}")


def _minimum(measurement, limit, name, tolerance=EPS):
    if measurement is None:
        return na(f"no independent {name} pair")
    value, *entities = measurement
    return check(value + tolerance >= limit,
                 f"{name} {value:.6f} mm ({', '.join(entities)}); minimum {limit:g} mm")


def _copper_threshold(approved, process):
    if approved is None:
        return process.min_copper_clearance_mm, 1e-10
    # Manufacturer dimensions at the floor can round down when AD23 saves integer coordinates.
    return approved, max(1e-10, min(EPS, approved - FINE_PITCH_ABSOLUTE_FLOOR_MM))


def copper(ctx):
    process = ctx.standards.pcb.process
    approved = ctx.spec.package.land_pattern.fine_pitch_copper_clearance_mm
    limit, tolerance = _copper_threshold(approved, process)
    result = _minimum(ctx.copper, limit, "copper clearance", tolerance)
    if approved is not None:
        detail = f"{result.detail}; user-approved fine-pitch manufacturer land floor {approved:g} mm"
        if limit < FINE_PITCH_ABSOLUTE_FLOOR_MM:
            return check(False, f"{detail}; absolute fine-pitch floor 0.10 mm")
        result = replace(result, detail=detail)
    if result.status == "FAIL" or not ctx.expected_fp.annular_rings:
        return result
    fp = ctx.footprint
    rings = [arc for arc in ctx.expected_fp.pad_arcs if arc.layer == "TopLayer"]
    npths = [pad for pad in fp["pads"] if not pad["plated"] and pad["hole_mm"]]
    limit = max(process.min_copper_clearance_mm, process.warn_copper_clearance_below_mm)
    nearest = min(((shape.distance(hole_shape(pad)), pad["designator"], ring.pad_designator, "TopLayer")
                   for actual, shape in artwork(fp, "TopLayer") if "cx_mm" in actual
                   for ring in rings if arc_match_error(actual, ring) <= PAD_TOLERANCE_MM + EPS
                   for pad in npths if hypot(pad["x_mm"] - ring.center_mm[0],
                                             pad["y_mm"] - ring.center_mm[1]) <= ring.radius_mm),
                  default=None)
    if nearest is None:
        return result
    acoustic = _minimum(nearest, limit, "NPTH to annular copper clearance")
    return check(acoustic.status == "PASS", f"{result.detail}; {acoustic.detail}")


def copper_margin(ctx):
    measured = ctx.copper
    process = ctx.standards.pcb.process
    approved = ctx.spec.package.land_pattern.fine_pitch_copper_clearance_mm
    effective_blocker, tolerance = _copper_threshold(approved, process)
    if measured is not None and measured[0] + tolerance < effective_blocker:
        return na("copper clearance is already below the blocker threshold")
    return _minimum(measured, process.warn_copper_clearance_below_mm, "copper process margin")


def mask_web(ctx):
    return _minimum(mask_clearance(ctx.footprint), ctx.standards.pcb.process.min_solder_mask_web_mm, "solder mask web")


def silk_width(ctx):
    fp = ctx.footprint
    shapes = artwork(fp, "TopOverlay") + artwork(fp, "BottomOverlay")
    if not shapes:
        return na("no silkscreen artwork")
    if any("points_mm" in item for item, _ in shapes):
        return check(False, "silkscreen region has no defined stroke width")
    widths = [item["width_mm"] if "width_mm" in item else min(
        abs(item["x2_mm"]-item["x1_mm"]), abs(item["y2_mm"]-item["y1_mm"])) for item, _ in shapes]
    minimum = ctx.standards.pcb.process.min_silkscreen_line_width_mm
    return check(min(widths) + EPS >= minimum, f"minimum silkscreen stroke {min(widths):.6f} mm; limit {minimum:g} mm")


def silk_gap(ctx):
    return _minimum(silk_clearance(ctx.footprint), ctx.standards.pcb.process.min_silkscreen_clearance_mm,
                    "silkscreen to copper or solder opening")


def annular_ring(ctx):
    drilled = [p for p in ctx.footprint["pads"] if p["hole_mm"] > 0 and p["plated"]]
    if not drilled:
        return na("no plated through holes")
    measurements = []
    for pad in drilled:
        if pad["stack_mode"] or pad["hole_shape"] not in (0, 2):
            raise ValueError(f"unsupported non-simple annular geometry on pad {pad['designator']}")
        copper = pad_shape(pad)
        axis = hole_axis(pad)
        # For a centered aligned slot this is the smaller of the minor-axis
        # and major-axis ring widths. It also checks the ends of rotated slots.
        axis_clearance = copper.boundary.distance(axis) if copper.covers(axis) else 0.0
        measurements.append((axis_clearance - pad["hole_mm"] / 2, pad["designator"]))
    return _minimum(min(measurements), ctx.standards.pcb.process.min_tht_annular_ring_mm, "annular ring")


def drill_allowance(ctx):
    drilled = [p for p in ctx.footprint["pads"] if p["hole_mm"] > 0 and p["plated"]]
    if not drilled:
        return na("no plated through holes")
    package = ctx.spec.package
    default_diameter = package.dimensions.tht_lead_diameter
    land = package.land_pattern
    overrides = land.tht_lead_diameters
    mechanical_slots = set()
    if land.source == "datasheet_recommended" and any(p.get("hole_shape") == 2 for p in drilled):
        mechanical = {name for exc in land.pin_mapping_exceptions if exc.kind == "mechanical"
                      for name in (exc.pad_designators or [exc.designator])}
        mechanical_slots = {pad.designator for pad in land.pads if pad.slot_length_mm is not None
                            and pad.designator in mechanical}
    margins = []
    sourced = []
    for pad in drilled:
        name = pad["designator"]
        if pad.get("hole_shape") == 2 and name in mechanical_slots and name not in overrides:
            sourced.append(name)
            continue
        diameter = overrides.get(name, default_diameter)
        if diameter is None:
            raise ValueError(f"missing maximum insertion diameter for plated hole {name}")
        margins.append((name, pad["hole_mm"] - diameter.high))
    by_designator = dict(margins)
    reported = by_designator if len(by_designator) == len(margins) else margins
    if land.source == "datasheet_recommended":
        return check(all(v > EPS for _, v in margins),
                     f"manufacturer recommended finished hole clearances {reported} mm (positive clearance > 0 required); "
                     f"mechanical slots verified against the drawing by R3-PCB-001: {sourced}")
    limits = ctx.standards.pcb.process.tht_drill_allowance_mm
    return check(all(limits.min - EPS <= v <= limits.max + EPS for _, v in margins),
                 f"finished hole allowances {reported} mm; {limits.min:g} to {limits.max:g} mm")


def paste_coverage(ctx):
    thermal = ctx.spec.package.dimensions.thermal_pad
    if thermal is None:
        return na("no declared exposed thermal pad")
    actual = thermal_paste(ctx.footprint, thermal.designator)
    limit = ctx.standards.pcb.process.thermal_pad_paste_coverage_percent
    return check(limit.min <= actual <= limit.max,
                 f"{thermal.designator}: {actual:.4f}% union of actual TopPaste apertures on copper; "
                 f"limit {limit.min:g} to {limit.max:g}%")


def _outline_delta(fp, expected, layer):
    given = [track_axis(t) for t in fp["tracks"] if t["layer"] == layer]
    geometry = unary_union(given)
    design = unary_union([LineString((line.start_mm, line.end_mm)) for line in expected])
    if geometry.is_empty or design.is_empty:
        return 0.0 if geometry.is_empty and design.is_empty else float("inf")
    return geometry.hausdorff_distance(design)


def _reference_outline_delta(tracks, expected):
    actual = [(track_axis(track), track["width_mm"]) for track in tracks]
    design = [(LineString((line.start_mm, line.end_mm)), line.width_mm) for line in expected]
    errors = [[max(axis.hausdorff_distance(target), abs(width - target_width))
               for target, target_width in design] for axis, width in actual]
    # Compare individual segments in both directions to detect missing edges and stray chords.
    return max(max(map(min, errors)), max(map(min, zip(*errors, strict=True))))


def layer_pairs(ctx):
    rules = ctx.standards.pcb.mechanical_layers
    fp = ctx.footprint
    expected = ctx.expected_fp
    land = ctx.spec.package.land_pattern
    ref_layer = f"Mechanical{rules.mechanical_outline}"
    counts = {kind: sum(item["layer"] == ref_layer for item in fp.get(kind, ()))
              for kind in ("tracks", "arcs", "fills", "regions", "bodies", "pads", "other")}
    count = sum(counts.values())
    breakdown = ", ".join(f"{kind}={n}" for kind, n in counts.items() if n)
    reference_detail = f"{ref_layer}: {count} primitives" + (f" ({breakdown})" if count else "")
    if land.include_reference_outline:
        if not (land.reference_outline_reason or "").strip():
            return check(False, f"{reference_detail}; reference_outline_reason required")
        if count != counts["tracks"]:
            return check(False, f"{reference_detail}; reference outline permits tracks only")
        if counts["tracks"] != len(expected.reference_outline) or not expected.reference_outline:
            return check(False, f"{reference_detail}; expected {len(expected.reference_outline)} reference tracks")
        tracks = [track for track in fp["tracks"] if track["layer"] == ref_layer]
        reference = _reference_outline_delta(tracks, expected.reference_outline)
        reference_detail += f"; reference outline delta {reference:.6g} mm (centerlines and widths)"
        if reference > PAD_TOLERANCE_MM:
            return check(False, f"{reference_detail}; limit {PAD_TOLERANCE_MM:g} mm")
    elif count:
        return check(False, f"{reference_detail}; expected zero without a Spec reference outline")

    pairs = ctx.pcb_lib["layer_pairs"]
    requirements = (("Assembly", rules.layer_pairs.assembly_3d), ("Courtyard", rules.layer_pairs.courtyard))
    layers_ok = True
    for kind, pair in requirements:
        top, bottom = f"Mechanical{pair.top}", f"Mechanical{pair.bottom}"
        matches = [p for p in pairs if top in (p["top"], p["bottom"]) or bottom in (p["top"], p["bottom"])]
        layers_ok &= matches == [dict(top=top, bottom=bottom, kind=kind, kind_verified=True)]
    assembly_layer = f"Mechanical{rules.mechanical_assembly_3d}"
    courtyard_layer = f"Mechanical{rules.mechanical_courtyard}"
    region_layers = {item["layer"] for item in fp.get("regions", ())}
    outline_regions = region_layers & {assembly_layer, courtyard_layer}
    assembly = _outline_delta(fp, expected.assembly, assembly_layer)
    courtyard_delta = _outline_delta(fp, expected.courtyard, courtyard_layer)
    body_layers = {body["layer"] for body in fp["bodies"]}
    return check(layers_ok and not outline_regions and max(assembly, courtyard_delta) <= PAD_TOLERANCE_MM
                 and body_layers == {assembly_layer},
                 f"{reference_detail}; layer pairs {pairs}; "
                 f"assembly/courtyard outline delta {assembly:.6g}/{courtyard_delta:.6g} mm; "
                 f"body layers {sorted(body_layers)}; regions on outline layers {sorted(outline_regions)}")


def courtyard_bounds(ctx):
    expected = ctx.expected_fp
    footprint = ctx.footprint
    layer = f"Mechanical{ctx.standards.pcb.mechanical_layers.mechanical_courtyard}"
    outline = courtyard(footprint, layer)
    body = expected.component_bounds
    body_shape = box(body.xmin, body.ymin, body.xmax, body.ymax)
    pads = [pad_shape(p) for p in footprint["pads"]]
    protected = unary_union([body_shape, *pads, *(shape for _, shape in artwork(footprint, "TopLayer"))])
    excess = expected.courtyard_excess_mm
    needed = protected.buffer(excess, join_style="mitre") if excess else protected
    return check(outline.buffer(EPS).covers(needed),
                 f"closed {layer} bounds {tuple(round(v, 6) for v in outline.bounds)} mm; "
                 f"required excess {excess:g} mm")


def pin_one_mark(ctx):
    fp = ctx.footprint
    expected = ctx.expected_fp.pin1_marker
    if expected is None:
        if any(a["layer"] == "TopOverlay" and abs(a["end_deg"] - a["start_deg"]) >= 359.5
               for a in fp["arcs"]):
            return check(False, "unexpected Pin 1 marker on non-polarized footprint")
        expected_silk = ctx.expected_fp.silkscreen
        tracks = [track for track in fp["tracks"] if track["layer"] == "TopOverlay"]
        if not expected_silk or len(tracks) != len(expected_silk):
            return check(False, f"non-polarized 2-pin SMD: {len(tracks)} TopOverlay outline tracks; "
                         f"expected {len(expected_silk)} with a non-empty outline")
        delta = _reference_outline_delta(tracks, expected_silk)
        if delta > PAD_TOLERANCE_MM:
            return check(False, f"non-polarized 2-pin SMD: TopOverlay outline delta {delta:.6g} mm; "
                         f"limit {PAD_TOLERANCE_MM:g} mm (centerlines and widths)")
        openings = mask_windows(fp)
        if any(shape.intersects(window) for _, shape in artwork(fp, "TopOverlay") for _, window in openings):
            return check(False, "non-polarized 2-pin SMD: TopOverlay artwork intersects a solder mask opening")
        return check(True, "non-polarized 2-pin SMD: no Pin 1 marker; "
                     f"verified {len(tracks)} TopOverlay outline tracks (delta {delta:.6g} mm)")
    x, y = expected.center_mm
    arcs = [a for a in fp["arcs"] if a["layer"] == "TopOverlay" and abs(a["end_deg"]-a["start_deg"]) >= 360
            and hypot(a["cx_mm"]-x, a["cy_mm"]-y) <= PAD_TOLERANCE_MM
            and 2*a["radius_mm"]+a["width_mm"] >= expected.diameter_mm-PAD_TOLERANCE_MM
            and a["width_mm"] + EPS >= ctx.standards.pcb.process.min_silkscreen_line_width_mm]
    if not arcs:
        return check(False, f"Pin 1 marker missing or misplaced near ({x:.6g}, {y:.6g}) mm")
    marked = unary_union([s for a, s in artwork(fp, "TopOverlay") if a in arcs])
    openings = mask_windows(fp)
    clear = all(marked.disjoint(window) for _, window in openings)
    package = ctx.spec.package
    quadrant_ok = True
    if package.pin1_designator is not None:
        body = ctx.expected_fp.body_bounds
        cx, cy = (body.xmin + body.xmax) / 2, (body.ymin + body.ymax) / 2
        quadrant = package.pin1_quadrant
        quadrant_ok = all(
            (a["cx_mm"] > cx if quadrant.endswith("right") else a["cx_mm"] < cx)
            and (quadrant in {"left", "right"} or
                 (a["cy_mm"] < cy if quadrant.startswith("bottom") else a["cy_mm"] > cy))
            for a in arcs
        )
    return check(clear and quadrant_ok, f"Pin 1 marker at ({x:.6g}, {y:.6g}) mm; "
                 f"unobstructed {clear}; declared quadrant satisfied {quadrant_ok}")


def no_overlapping_same_designator_pads(ctx):
    groups = defaultdict(list)
    for pad in ctx.footprint["pads"]:
        groups[pad["layer"], pad["designator"]].append(pad)
    errors = []
    for (layer, designator), group in sorted(groups.items()):
        if len(group) > 1 and any(a.distance(b) <= 1e-4 for a, b in combinations(map(pad_shape, group), 2)):
            errors.append(f"pad {designator!r}: {len(group)} pads on {layer} include an overlapping or abutting pair")

    custom_pads = [pad for pad in ctx.spec.package.land_pattern.pads if pad.custom_outline_mm is not None]
    if custom_pads:
        copper_regions = [shape.buffer(EPS) for region, shape in artwork(ctx.footprint, "TopLayer")
                          if "points_mm" in region]
        for pad in custom_pads:
            anchors = [saved for saved in groups["TopLayer", pad.designator] if not saved["hole_mm"]
                       and all(abs(saved[key] - getattr(pad, key)) <= PAD_TOLERANCE_MM
                               for key in ("x_mm", "y_mm", "width_mm", "height_mm"))]
            if len(anchors) == 1 and anchors[0]["tenting_top"] and not anchors[0]["paste_enabled"]:
                anchor = pad_shape(anchors[0])
                if any(region.covers(anchor) for region in copper_regions):
                    continue
            errors.append(f"pad {pad.designator!r} at ({pad.x_mm:g}, {pad.y_mm:g}) mm requires one "
                          "tented, paste-disabled anchor fully covered by a TopLayer region")
    return check(not errors, "; ".join(errors) or f"physical pad separation and {len(custom_pads)} custom anchors verified")


PCB_CHECKS = {
    "R3-PCB-001": pads, "R3-PCB-002": origin, "R3-PCB-003": copper, "R3-PCB-004": copper_margin,
    "R3-PCB-005": mask_web, "R3-PCB-006": silk_width, "R3-PCB-007": silk_gap, "R3-PCB-008": annular_ring,
    "R3-PCB-009": drill_allowance, "R3-PCB-010": paste_coverage, "R3-PCB-011": layer_pairs,
    "R3-PCB-012": courtyard_bounds, "R3-PCB-013": pin_one_mark,
    "R3-PCB-014": no_overlapping_same_designator_pads,
}
