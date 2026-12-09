"""Independent FreeCAD measurements, cross references and visual evidence."""

from dataclasses import asdict
from hashlib import sha256
import json
from math import hypot
from pathlib import PureWindowsPath
from types import SimpleNamespace

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from tools.model3d.builder import BBOX_KEYS, _contact_targets, inspect_step

from .checks import check, na
from .component_rules import mapped_pads
from .pcb_geometry import EPS, artwork, named_copper_regions, pad_shape
from .pcb_rules import PAD_TOLERANCE_MM, arc_match_error


def model_body(fp):
    bodies = fp["bodies"]
    if len(bodies) != 1:
        raise ValueError(f"expected one STEP body, found {len(bodies)}")
    return bodies[0]


def placement(body):
    # MODEL.2D.ROTATION is clockwise in the PCB plane; the 3D angles are right-handed.
    return ((body["rot_x"], body["rot_y"], body["rot_z"] - body["rotation_2d_deg"]),
            (body["x_mm"], body["y_mm"], body["dz_mm"]))


def digest(data):
    return sha256(data).hexdigest()


def measure_archive(ctx):
    angles, offset = ctx.expected_placement
    metrics = inspect_step(ctx.archive_path, standards=ctx.standards, rotation_deg=angles, offset_mm=offset)
    _write_measurements(ctx, "archive", metrics)
    return metrics


def measure_embed(ctx):
    body = model_body(ctx.footprint)
    model = body["model"]
    if not body["embed"] or not model or not model["embed"] or not model["step_bytes"]:
        raise ValueError("no extractable STEP body")
    path = ctx.report.output_dir / "embedded.step"
    path.write_bytes(model["step_bytes"])
    rotation, offset = placement(body)
    ctx.report.evidence["embedded_step"] = {"path": path.name, "sha256": digest(model["step_bytes"]),
                                             "rotation_deg": rotation, "offset_mm": offset}
    metrics = inspect_step(path, standards=ctx.standards, rotation_deg=rotation, offset_mm=offset)
    _write_measurements(ctx, "embedded", metrics)
    return metrics


def _write_measurements(ctx, name, metrics):
    path = ctx.report.output_dir / f"{name}.inspection.json"
    summary = {k: v for k, v in metrics.items() if k not in {"mesh", "bottom_slice", "seating_slice"}}
    summary["seating_slice"] = [{k: part[k] for k in ("solid_index", "bbox_mm")}
                                for part in metrics["seating_slice"]["pieces"]]
    path.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    ctx.report.evidence[f"{name}_inspection"] = path.name


def valid_step(ctx):
    good = all(m["is_valid"] and m["solid_count"] > 0 and m["volume_mm3"] > 0 for m in ctx.measurements)
    return check(good, "archive/embedded: " + " / ".join(
        f"{m['solid_count']} solids, {m['volume_mm3']:.6g} mm3" for m in ctx.measurements))


def _body_candidates(ctx, inspection):
    body = asdict(ctx.expected_fp.body_bounds)
    limit = ctx.standards.pcb.model_3d.max_bbox_error_mm
    return [(i, solid["bbox_mm"]) for i, solid in enumerate(inspection["solids"])
            if all(abs(solid["bbox_mm"][k]-v) <= limit + EPS for k, v in body.items())]


def _expected_z(ctx):
    package = ctx.spec.package
    dims = package.dimensions
    top = dims.body_height.nom + package.custom_tht_upper_length_mm
    if package.family == "pin_header":
        upper = dims.tht_pin_above_body_length or dims.lead_length
        top += upper.nom if upper else dims.tht_lead_diameter.nom / 2**0.5 * 4
    base = package.mounting_plane_z_mm if package.mount_type == "smd" else (
        -dims.tht_pin_tail_length.nom if dims.tht_pin_tail_length else None)
    return base, top


def envelope(ctx):
    dims = ctx.spec.package.dimensions
    package = ctx.spec.package
    expected = ctx.expected_fp.model_bounds
    base, top = _expected_z(ctx)
    dimensions = {"length": expected.xmax-expected.xmin, "width": expected.ymax-expected.ymin, "zmax": top}
    if base is not None:
        dimensions |= {"height": top-base, "zmin": base}
    errors = []
    for m in ctx.measurements:
        box = m["bbox_mm"]
        deviations = {key: abs(box[key]-value) for key, value in dimensions.items()}
        if package.family in {"sot23", "soic", "qfp", "qfn", "dfn", "pin_header"} or package.custom_tht_upper_length_mm:
            candidates = _body_candidates(ctx, m)
            if not candidates:
                return check(False, "no STEP solid matches the nominal molded body outline")
            _, body = min(candidates, key=lambda row: abs(row[1]["zmax"]-dims.body_height.nom))
            for key, value in (("length", dims.body_length.nom), ("width", dims.body_width.nom),
                               ("zmax", dims.body_height.nom), ("height", dims.body_height.nom-dims.standoff.nom)):
                deviations[f"body_{key}"] = abs(body[key]-value)
        errors.append({key: round(value, 9) for key, value in deviations.items()})
    tolerance = ctx.standards.pcb.model_3d.max_bbox_error_mm
    return check(all(max(values.values()) <= tolerance+EPS for values in errors),
                 f"archive/embedded envelope deviations {errors} mm; limit {tolerance:g} mm")


def seating(ctx):
    package = ctx.spec.package
    plane = package.mounting_plane_z_mm
    actual = []
    for m in ctx.measurements:
        if package.mount_type == "smd":
            actual.append(m["bbox_mm"]["zmin"])
        else:
            candidates = _body_candidates(ctx, m)
            if not candidates:
                return check(False, "through-hole body could not be identified from its XY envelope")
            _, body = min(candidates, key=lambda item: abs(item[1]["zmax"]-package.dimensions.body_height.nom))
            actual.append(body["zmin"])
    limit = ctx.standards.pcb.model_3d.max_seating_plane_error_mm
    return check(all(abs(value-plane) <= limit+EPS for value in actual),
                 f"archive/embedded seating Z {actual} mm; target {plane:g} +/- {limit:g} mm")


def project(mesh):
    vertices = mesh["vertices_mm"]
    polygons = [Polygon([vertices[i][:2] for i in triangle]) for triangle in mesh["triangles"]]
    return unary_union([polygon for polygon in polygons if polygon.area > 1e-14])


def _targets(ctx):
    targets = _contact_targets(ctx.spec, ctx.expected_fp)
    targets.update({r.designator: (r.x_mm, r.y_mm, None, None) for r in ctx.expected_fp.annular_rings})
    if targets and ctx.spec.package.family != "custom":
        return targets
    mechanical = {pad for e in ctx.spec.package.land_pattern.pin_mapping_exceptions if e.kind == "mechanical"
                  for pad in (e.pad_designators or [e.designator])}
    return {p.designator: (p.x_mm, p.y_mm, None, None) for p in ctx.expected_fp.pads
            if p.designator not in mechanical} | targets


def terminal_errors(ctx, measured):
    limit = ctx.standards.pcb.model_3d.max_pin_to_pad_xy_error_mm
    bbox_limit = ctx.standards.pcb.model_3d.max_bbox_error_mm
    fp = ctx.footprint
    targets = _targets(ctx)
    if not targets:
        return ["no nominal terminal or electrical pad positions"], {}
    found = {}
    errors = []
    exclude_body = ({i for i, _ in _body_candidates(ctx, measured)}
                    if ctx.spec.package.mount_type != "smd" else set())
    contacts = [piece for piece in measured["seating_slice"]["pieces"] if piece["solid_index"] not in exclude_body]
    available = set(range(len(contacts)))
    by_pin = {e.designator: set(e.pad_designators) or {e.designator}
              for e in ctx.spec.package.land_pattern.pin_mapping_exceptions
              if e.kind in {"multiple_pads", "shared"}}
    rings = {arc.pad_designator: arc for arc in ctx.expected_fp.pad_arcs if arc.layer == "TopLayer"}
    top_artwork = artwork(fp, "TopLayer") if rings else []
    copper_regions = named_copper_regions(fp)
    for name, (x, y, w, h) in targets.items():
        designators = by_pin.get(name, {name})
        named_pads = [pad_shape(p) for p in fp["pads"] if p["designator"] in designators]
        named_pads.extend(shape for owner, shape in copper_regions if owner in designators)
        candidates = []
        for index in available:
            b = contacts[index]["bbox_mm"]
            center = ((b["xmin"]+b["xmax"])/2, (b["ymin"]+b["ymax"])/2)
            error = hypot(center[0]-x, center[1]-y)
            if error <= limit+EPS and (w is None or max(abs(b["length"]-w), abs(b["width"]-h)) <= bbox_limit+EPS):
                candidates.append((error, index, center))
        if ring := rings.get(name):
            ring_copper = unary_union([shape for arc, shape in top_artwork if "cx_mm" in arc
                                       and arc_match_error(arc, ring) <= PAD_TOLERANCE_MM + 1e-12])
            allowed = ring_copper.buffer(limit)
            # A substrate island in the ring's center can share its XY center.
            # Only consider candidates whose projected material fits the annulus.
            for error, index, _ in sorted(candidates):
                projection = project(contacts[index])
                if projection.intersection(allowed).area > 0 and projection.difference(allowed).area <= 1e-6:
                    available.remove(index)
                    found[name] = round(error, 8)
                    break
            else:
                errors.append(f"{name}: no centered STEP contact overlaps and fits within its annular copper")
            continue
        if not candidates:
            errors.append(f"{name}: no matching STEP contact near ({x:.6g}, {y:.6g}) mm")
            continue
        error, index, center = min(candidates)
        available.remove(index)
        projection = project(contacts[index])
        pad_clearance = min((pad.distance(Point(center)) for pad in named_pads), default=float("inf"))
        if projection.is_empty or pad_clearance > limit+EPS or not any(
            projection.intersection(pad.buffer(limit)).area > 0 for pad in named_pads
        ):
            errors.append(f"{name}: STEP contact does not overlap matched copper")
        found[name] = round(max(error, pad_clearance), 8)
    return errors, found


def terminal_projection(ctx):
    errors = []
    distances = {}
    for key, measured in zip(("archive", "embedded"), ctx.measurements):
        failed, distances[key] = terminal_errors(ctx, measured)
        errors.extend(f"{key}: {error}" for error in failed)
    return check(not errors, f"terminal XY deviations {distances} mm; {errors}")


def direction(ctx):
    package = ctx.spec.package
    required = package.polarity_mark_required
    if required is None:
        required = package.family in {"sot23", "soic", "qfp", "qfn", "dfn"} or package.pin1_reference is not None
    if not required:
        return na("package has no declared model polarity mark or physical key")
    box = ctx.expected_fp.body_bounds
    cx, cy = (box.xmin+box.xmax)/2, (box.ymin+box.ymax)/2
    tol = ctx.standards.pcb.model_3d.max_bbox_error_mm
    quadrant = package.pin1_quadrant
    model = package.model3d
    band = model.polarity_band or next((part for part in model.custom_primitives if part.polarity_band), None)
    if band is not None:
        x, y, z = band.origin_mm
        width, length, depth = band.size_mm
        top = package.dimensions.body_height.nom
        band_side = "right" if quadrant == "right" else "left"
        pins = ctx.spec.symbol.pins
        if ctx.spec.metadata.designator_prefix == "D" and len(pins) == 2:
            cathodes = [pin for pin in pins if pin.name.strip().upper() in {"K", "C", "CATHODE"}]
            if len(cathodes) == 1:
                pad_x = [pad.x_mm for pad in ctx.expected_fp.pads if pad.designator == cathodes[0].designator]
                if pad_x and min(pad_x) > cx:
                    band_side = "right"
                elif pad_x and max(pad_x) < cx:
                    band_side = "left"
        orientation = f"Pin 1 {quadrant}; cathode band side {band_side}"
        correct_side = x >= cx if band_side == "right" else x + width <= cx
        in_body = box.xmin < x and x + width < box.xmax and box.ymin <= y and y + length <= box.ymax
        if not (correct_side and in_body and length > width and abs(y + length / 2 - cy) <= tol
                and z > package.dimensions.standoff.nom and abs(z + depth - top) <= EPS):
            return check(False, f"{orientation}; declared polarity band geometry is misplaced")
        declared = dict(xmin=x, xmax=x + width, ymin=y, ymax=y + length, zmin=z, zmax=z + depth)
        volume = width * length * depth
        volume_tolerance = EPS * (width * length + width * depth + length * depth)
        counts = [
            sum(all(abs(solid["bbox_mm"][axis] - value) <= EPS for axis, value in declared.items())
                and abs(solid["volume_mm3"] - volume) <= volume_tolerance for solid in measured["solids"])
            for measured in ctx.measurements
        ]
        return check(all(count == 1 for count in counts),
                     f"{orientation}; STEP solids matching the declared cathode band: {counts}")
    positions = []
    for measured in ctx.measurements:
        matching = []
        for face in measured["cylindrical_faces"]:
            x, y, _ = face["center_mm"]
            side_ok = x > cx if quadrant.endswith("right") else x < cx
            row_ok = (abs(y-cy) <= tol if quadrant in {"left", "right"} else
                      y < cy if quadrant.startswith("bottom") else y > cy)
            if (side_ok and row_ok and box.xmin < x < box.xmax and box.ymin < y < box.ymax
                    and abs(face["axis"][2]) >= 0.999
                    and abs(face["bbox_mm"]["zmax"]-package.dimensions.body_height.nom) <= tol):
                matching.append([round(x, 6), round(y, 6)])
        positions.append(matching)
    return check(all(positions), f"Pin 1 {package.pin1_quadrant}; archive/embedded body markers at {positions} mm")


def step_preflight_context(spec, footprint, standards, measurement):
    """Run R4 geometry against resolved lands before an AD23 library is available."""
    arcs = [dict(layer=arc.layer, cx_mm=arc.center_mm[0], cy_mm=arc.center_mm[1],
                 radius_mm=arc.radius_mm, start_deg=arc.start_deg, end_deg=arc.end_deg, width_mm=arc.width_mm)
            for arc in footprint.pad_arcs]
    regions = [dict(layer=region.layer, points_mm=region.points_mm, kind=0) for region in footprint.regions]
    layout = dict(pads=[pad.model_dump() | {"rotation_deg": 0.0} for pad in footprint.pads],
                  arcs=arcs, tracks=[], fills=[], other=[], regions=regions)
    # R4 checks both archive and embedded geometry in production. An offline preflight has one STEP.
    return SimpleNamespace(spec=spec, expected_fp=footprint, standards=standards,
                           footprint=layout, measurements=(measurement,))


def footprint_links(symbol, footprints, pcb_filename, aliases=(), *, allow_legacy_parameter=False):
    report = []
    allowed_files = {PureWindowsPath(value) for value in (pcb_filename, *aliases)}
    links = [m for m in symbol["implementations"] if m["model_type"].upper() == "PCBLIB"]
    for link in links:
        name = link["model_name"]
        files = link["data_file_links"]
        if (name not in footprints or len(files) != 1 or any(
            PureWindowsPath(f["file"]) not in allowed_files
            or f["entity"] != name or f["kind"].upper() != "PCBLIB" for f in files
        )):
            report.append(f"unresolved PCBLIB implementation {name!r}: {files}")
    curr = [m["model_name"] for m in links if m["is_current"]]
    parameters = symbol["parameters"]
    parameter = parameters.get("封装")
    if allow_legacy_parameter and "封装" not in parameters:
        parameter = parameters.get("Footprint")
    if len(curr) != 1 or curr[0] != parameter:
        report.append(f"current PCBLIB implementations {curr}; 封装 parameter {parameter!r}")
    return report


def linked_target(ctx):
    errors = footprint_links(ctx.symbol, ctx.pcb_lib["footprints"], ctx.pcb_filename, ctx.pcb_aliases)
    target = ctx.spec.package.footprint_name
    if ctx.symbol["parameters"].get("封装") != target:
        errors.append(f"expected target footprint {target}")
    return check(not errors, "; ".join(errors) or f"PCBLIB link resolves to {ctx.pcb_filename}/{target}")


def electrical_mapping(ctx):
    pins = [pin["designator"] for pin in ctx.symbol["pins"]]
    pads = [pad["designator"] for pad in ctx.footprint["pads"]]
    errors = mapped_pads(ctx.spec, pins, pads)
    return check(not errors, "; ".join(errors) or f"{len(pins)} symbol pins resolve to {len(pads)} physical pads")


def embedded_contents(ctx):
    body = model_body(ctx.footprint)
    model = body["model"]
    actual = model["step_bytes"] if body["embed"] and model and model["embed"] else None
    expected = ctx.archive_bytes
    names_match = model and model["name"] == body["model_name"] == ctx.archive_path.name
    checksum_match = model and model["checksum"] & 0xffffffff == body["checksum"] & 0xffffffff
    return check(actual == expected and bool(actual) and names_match and checksum_match,
                 f"archive SHA256 {digest(expected)}; embedded SHA256 {digest(actual) if actual else 'missing'}; "
                 f"model names match {bool(names_match)}, table/body checksums match {bool(checksum_match)}")


def registration(ctx):
    actual_rotation, actual_offset = placement(model_body(ctx.footprint))
    rotation, offset = ctx.expected_placement
    angles_ok = all(abs((a-b+180) % 360-180) <= 0.001 for a, b in zip(actual_rotation, rotation))
    offsets_ok = all(abs(a-b) <= EPS for a, b in zip(actual_offset, offset))
    archive, embedded = ctx.measurements
    delta = max(abs(archive["bbox_mm"][k]-embedded["bbox_mm"][k]) for k in BBOX_KEYS)
    limit = ctx.standards.pcb.model_3d.max_bbox_error_mm
    body = model_body(ctx.footprint)
    model = body["model"]
    table_compatible = (all(abs((model[k]-body[k]+180) % 360-180) <= 0.001
                            for k in ("rot_x", "rot_y", "rot_z"))
                        and abs(model["dz_mm"]-actual_offset[2]) <= EPS)
    placement_ok = (table_compatible and angles_ok and offsets_ok and delta <= limit+EPS
                    and abs(body["overall_height_mm"] - embedded["bbox_mm"]["zmax"]) <= limit+EPS
                    and abs(body["standoff_mm"] - embedded["bbox_mm"]["zmin"]) <= limit+EPS
                    and body["overall_height_mm"] > body["standoff_mm"])
    geometry_ok = all(rule(ctx).status != "FAIL" for rule in (envelope, seating, terminal_projection, direction))
    return check(placement_ok and geometry_ok,
                 f"saved rotation {actual_rotation} deg, translation {actual_offset} mm; expected {rotation}/{offset}; "
                 f"archive to embedded BRep envelope delta {delta:.6g} mm; geometry valid {geometry_ok}")


def overlay(ctx):
    from .overlay import render_overlay

    path = ctx.report.output_dir / "overlay.png"
    render_overlay(ctx.footprint, ctx.embedded_metrics, path)
    ctx.report.evidence["overlay"] = path.name
    return check(True, path.name)


MODEL_AND_XREF_CHECKS = {
    "R4-3D-001": valid_step, "R4-3D-002": envelope, "R4-3D-003": seating, "R4-3D-004": terminal_projection,
    "R4-3D-005": direction, "R5-XREF-001": linked_target, "R5-XREF-002": electrical_mapping,
    "R5-XREF-003": embedded_contents, "R5-XREF-004": registration, "R5-XREF-005": overlay,
}
