"""Manufacturing geometry in millimetres, built from saved PCB primitives."""

from collections import defaultdict
from itertools import combinations
from math import ceil, cos, hypot, pi, radians, sin

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize_full, unary_union
from shapely.strtree import STRtree

from .pcblib_parser import COORD_MM

# Circles and arcs are linearized in GEOS. Allow for the estimated sagitta and
# the PCB integer-coordinate quantization at a threshold.
QUAD_SEGS = 256
EPS = COORD_MM * 2
COPPER_LAYERS = {"TopLayer", "BottomLayer", "MultiLayer"} | {f"Layer{i}" for i in range(2, 32)}


def _pad_core(pad):
    x, y, w, h = (pad[k] for k in ("x_mm", "y_mm", "width_mm", "height_mm"))
    shape = pad["shape"]
    if shape in {"round", "oval"}:
        radius = min(w, h) / 2
    elif shape == "rounded_rect":
        radius = min(w, h) * pad["corner_radius_pct"] / 200
    elif shape == "rect":
        radius = 0
    else:
        raise ValueError(f"unsupported copper shape {shape!r} on pad {pad['designator']}")
    dx, dy = w / 2 - radius, h / 2 - radius
    if dx == dy == 0:
        core = Point(x, y)
    elif dx == 0 or dy == 0:
        core = LineString(((x-dx, y-dy), (x+dx, y+dy)))
    else:
        core = box(x-dx, y-dy, x+dx, y+dy)
    return rotate(core, pad["rotation_deg"], origin=(x, y)), radius


def pad_shape(pad, margin=0):
    core, radius = _pad_core(pad)
    polygon = core.buffer(radius, quad_segs=QUAD_SEGS) if radius else core
    if margin:
        polygon = polygon.buffer(margin, quad_segs=QUAD_SEGS, join_style="mitre")
    return polygon


def hole_axis(pad):
    dx, dy = pad["hole_offset_mm"]
    x, y = pad["x_mm"] - dx, pad["y_mm"] - dy
    if pad["hole_shape"] != 2:
        return Point(x, y)
    half_axis = (pad["slot_length_mm"] - pad["hole_mm"]) / 2
    if half_axis <= 0:
        raise ValueError(f"slot length must exceed hole diameter on {pad['designator']}")
    angle = radians(pad["rotation_deg"] + pad["slot_rotation_deg"])
    dx, dy = half_axis * cos(angle), half_axis * sin(angle)
    return LineString(((x - dx, y - dy), (x + dx, y + dy)))


def hole_shape(pad):
    return hole_axis(pad).buffer(pad["hole_mm"] / 2, quad_segs=QUAD_SEGS)


def track_axis(track):
    return LineString(((track["x1_mm"], track["y1_mm"]), (track["x2_mm"], track["y2_mm"])))


def arc_axis(arc):
    a, b = arc["start_deg"], arc["end_deg"]
    delta = b - a
    sweep = 360 if abs(delta) >= 360 else delta % 360
    if sweep == 0:
        raise ValueError("zero sweep PCB arc")
    x, y, r = (arc[k] for k in ("cx_mm", "cy_mm", "radius_mm"))
    if r <= 0:
        raise ValueError("nonpositive PCB arc radius")
    # Chord error <= half a PCB coordinate quantum for every arc radius.
    segments = max(2, ceil(radians(sweep) * max(QUAD_SEGS / (pi / 2), (r / (4 * COORD_MM)) ** 0.5)))
    points = [(x + r*cos(radians(a + sweep*i/segments)), y + r*sin(radians(a + sweep*i/segments)))
              for i in range(segments + 1)]
    if sweep == 360:
        points[-1] = points[0]
    return LineString(points)


def fill_shape(fill):
    x1, y1, x2, y2 = (fill[key] for key in ("x1_mm", "y1_mm", "x2_mm", "y2_mm"))
    shape = box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    return rotate(shape, fill["rotation_deg"], origin="center")


def arc_shape(arc):
    return arc_axis(arc).buffer(arc["width_mm"] / 2, quad_segs=QUAD_SEGS)


def region_shape(region) -> Polygon:
    return Polygon(region["points_mm"])


def _regions(fp, layer):
    for region in fp.get("regions", ()):
        if region["layer"] != layer:
            continue
        shape = region_shape(region)
        if region["kind"] != 0 or not shape.is_valid or not shape.area:
            raise ValueError(f"unsupported or invalid PCB region on {layer}")
        yield region, shape


def artwork(fp, layer):
    if any(item["layer"] == layer for item in fp["other"]):
        raise ValueError(f"unsupported PCB primitive on {layer}")
    return [
        (item, track_axis(item).buffer(item["width_mm"]/2, quad_segs=QUAD_SEGS))
        for item in fp["tracks"] if item["layer"] == layer
    ] + [(item, arc_shape(item)) for item in fp["arcs"] if item["layer"] == layer
         ] + [(item, fill_shape(item)) for item in fp["fills"] if item["layer"] == layer
              ] + list(_regions(fp, layer))


def opening(pad, kind, bottom=False):
    if kind == "solder":
        if pad["tenting_bottom" if bottom else "tenting_top"]:
            return None
        mode = pad["mask_mode"]
    else:
        if not pad["paste_enabled_bottom" if bottom else "paste_enabled"]:
            return None
        mode = pad["paste_mode"]
    if mode != 2:
        raise ValueError(f"pad {pad['designator']} has {kind} mask mode {mode}; expansion needs a saved manual value")
    polygon = pad_shape(pad, pad[f"{kind}_mask_exp_mm"])
    if polygon.is_empty:
        raise ValueError(f"pad {pad['designator']} has an empty enabled {kind} aperture")
    return polygon


def layer_pads(fp, layer):
    return [pad for pad in fp["pads"] if pad["layer"] in (layer, "MultiLayer")]


def _anchor_outlines(pads, layer):
    return [(p["designator"], pad_shape(p)) for p in pads if p["layer"] == layer and not p["hole_mm"]]


def _region_owner(shape, anchors):
    # AD23 saves standalone regions. A fully covered SMD anchor identifies the electrical pin.
    covered = shape.buffer(EPS)
    names = {name for name, anchor in anchors if covered.covers(anchor)}
    return next(iter(names)) if len(names) == 1 else None


def named_copper_regions(fp, layer="TopLayer"):
    regions = list(_regions(fp, layer))
    if not regions:
        return []
    anchors = _anchor_outlines(layer_pads(fp, layer), layer)
    return [(_region_owner(shape, anchors), shape) for _, shape in regions]


def mask_windows(fp, bottom=False):
    pad_layer, mask_layer = ("BottomLayer", "BottomSolder") if bottom else ("TopLayer", "TopSolder")
    pad_openings = [(pad, shape) for pad in layer_pads(fp, pad_layer)
                    if (shape := opening(pad, "solder", bottom)) is not None]
    result = [(pad["designator"], shape) for pad, shape in pad_openings]
    regions = named_copper_regions(fp, pad_layer)
    for item, shape in artwork(fp, mask_layer):
        name = None
        if "points_mm" in item:
            expanded = shape.buffer(EPS)
            owners = {owner for owner, copper in regions if owner is not None
                      and (expanded.covers(copper) or copper.buffer(EPS).covers(shape))}
            if len(owners) == 1:
                name = owners.pop()
            else:
                name = _region_owner(shape, _anchor_outlines(layer_pads(fp, pad_layer), pad_layer))
        elif pad_openings:
            buffered = shape.buffer(EPS)
            touched = [(pad, outline) for pad, outline in pad_openings if buffered.intersects(outline)]
            names = {pad["designator"] for pad, _ in touched}
            if len(names) == 1 and any(pad["layer"] == pad_layer and pad["hole_mm"] == 0
                                       and buffered.covers(outline) for pad, outline in touched):
                name = names.pop()
        result.append((name, shape))
    return result


def group_features(features):
    by_pad = defaultdict(list)
    for i, (name, shape) in enumerate(features):
        by_pad[(name, None) if name is not None else (None, i)].append(shape)
    return [(name if name is not None else f"artwork {i}", unary_union(geometries))
            for (name, i), geometries in by_pad.items()]


def nearest(features):
    groups = [(name, shape, shape.bounds) for name, shape in group_features(features)]
    best = None
    for (na, a, (ax0, ay0, ax1, ay1)), (nb, b, (bx0, by0, bx1, by1)) in combinations(groups, 2):
        # Bounding boxes can reject distant pairs before comparing their contours.
        lower_bound = max(bx0 - ax1, ax0 - bx1, by0 - ay1, ay0 - by1, 0)
        if best is not None and lower_bound > best[0] + EPS:
            continue
        candidate = (a.distance(b), na, nb)
        if best is None or candidate < best:
            best = candidate
    return best


def copper_clearance(fp):
    # A round-ended pad is a convex line or rectangle dilated by its corner
    # radius. Subtracting those radii gives exact distances between pad edges.
    results = []
    layers = {obj["layer"] for kind in ("pads", "tracks", "arcs", "fills", "regions", "other")
              for obj in fp.get(kind, ())}
    if "MultiLayer" in layers:
        layers.update(("TopLayer", "BottomLayer"))
    for layer in sorted((layers & COPPER_LAYERS) - {"MultiLayer"}):
        pads = [p for p in layer_pads(fp, layer) if p["plated"] or p["hole_mm"] == 0]
        features = [(p["designator"], *_pad_core(p)) for p in pads]
        copper_artwork = artwork(fp, layer)
        pad_outlines = [(p, pad_shape(p)) for p in pads] if copper_artwork and layer in {
            "TopLayer", "BottomLayer"} else []
        for i, (item, shape) in enumerate(copper_artwork):
            name = f"artwork {i}"
            if "points_mm" in item:
                anchors = [(p["designator"], outline) for p, outline in pad_outlines
                           if p["layer"] == layer and not p["hole_mm"]]
                name = _region_owner(shape, anchors) or name
            elif pad_outlines:
                buffered = shape.buffer(EPS)
                touched = [(p, outline) for p, outline in pad_outlines if buffered.intersects(outline)]
                names = {p["designator"] for p, _ in touched}
                if len(names) == 1 and any(p["layer"] == layer and p["hole_mm"] == 0
                                           and buffered.covers(outline) for p, outline in touched):
                    name = names.pop()
            features.append((name, shape, 0))
        distances = [(max(0, a.distance(b)-ra-rb), na, nb, layer)
                     for (na, a, ra), (nb, b, rb) in combinations(features, 2) if na != nb]
        if distances:
            results.append(min(distances))
    return min(results, default=None)


def mask_clearance(fp):
    results = [(*found, "BottomSolder" if bottom else "TopSolder") for bottom in (False, True)
               if (found := nearest(mask_windows(fp, bottom)))]
    return min(results, default=None)


def silk_clearance(fp):
    results = []
    for bottom in (False, True):
        layer, copper = ("BottomOverlay", "BottomLayer") if bottom else ("TopOverlay", "TopLayer")
        obstacles = [(p["designator"], pad_shape(p)) for p in layer_pads(fp, copper)]
        obstacles.extend(mask_windows(fp, bottom))
        obstacles.extend((None, s) for _, s in artwork(fp, copper))
        marks = artwork(fp, layer)
        if not obstacles or not marks:
            continue
        tree = STRtree([shape for _, shape in obstacles])
        for _, shape in marks:
            indices, distances = tree.query_nearest(shape, return_distance=True)
            results.extend((float(distance), obstacles[index][0] or "artwork", layer)
                           for index, distance in zip(indices, distances, strict=True))
    return min(results, default=None)


def thermal_paste(fp, designator):
    top = layer_pads(fp, "TopLayer")
    copper = unary_union([pad_shape(pad) for pad in top if pad["designator"] == designator]
                        + [shape for owner, shape in named_copper_regions(fp) if owner == designator])
    if copper.is_empty or not copper.area:
        raise ValueError(f"thermal pad {designator!r} has no top copper")
    apertures = [shape for pad in top if (shape := opening(pad, "paste")) is not None]
    apertures.extend(shape for _, shape in artwork(fp, "TopPaste"))
    return 100 * unary_union(apertures).intersection(copper).area / copper.area


def courtyard(fp, layer):
    if any(item["layer"] == layer for kind in ("other", "fills", "regions") for item in fp.get(kind, ())):
        raise ValueError(f"unsupported courtyard primitive on {layer}")
    boundary = [track_axis(t) for t in fp["tracks"] if t["layer"] == layer]
    boundary.extend(arc_axis(a) for a in fp["arcs"] if a["layer"] == layer)
    if not boundary:
        raise ValueError("missing courtyard outline")
    # Join only endpoints within one saved coordinate quantum, including arc-to-track joints.
    endpoints = []
    cleaned = []
    for stroke in boundary:
        xy = list(stroke.coords)
        for index in (0, -1):
            point = xy[index]
            xy[index] = next((p for p in endpoints if hypot(p[0]-point[0], p[1]-point[1]) <= EPS), point)
            endpoints.append(xy[index])
        cleaned.append(LineString(xy))
    polygons, cuts, dangles, invalid = polygonize_full(cleaned)
    if polygons.is_empty or not all(g.is_empty for g in (cuts, dangles, invalid)):
        raise ValueError("courtyard contains an open, duplicated or invalid boundary")
    return unary_union(polygons)
