"""Resolve symbol and PCB primitives in the workspace coordinate system."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import groupby
from math import asin, ceil, degrees, floor, hypot, pi, sqrt
from typing import Literal

from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient

from tools.config import (
    DesignStandards, FilletGoals, IpcNominal, LandPatternProfile, SchematicBodyStyle, SchematicStandards,
)

from .schema import ComponentSpec, DimRange, Package, PadDef, Side, Symbol, SymbolPin, _pad_polygon
from .symbol_graphics import (
    GRAPHIC_FILL_COLOR_BGR, GRAPHIC_LINE_COLOR_BGR, Point, SymbolArc, SymbolEllipse, SymbolGraphic,
    SymbolLine, SymbolPolygon, graphic_bounds, resolve_graphic_part, union_bounds,
)

XY = tuple[float, float]
GULL_WING = {"sot23", "soic", "qfp"}
NO_LEAD = {"qfn", "dfn"}


@dataclass(frozen=True)
class Bounds:
    xmin: float
    xmax: float
    ymin: float
    ymax: float

    def expand(self, margin: float) -> Bounds:
        return Bounds(self.xmin - margin, self.xmax + margin, self.ymin - margin, self.ymax + margin)

    def union(self, other: Bounds) -> Bounds:
        return Bounds(min(self.xmin, other.xmin), max(self.xmax, other.xmax),
                      min(self.ymin, other.ymin), max(self.ymax, other.ymax))


def centered_bounds(x: float, y: float, width: float, height: float) -> Bounds:
    return Bounds(x - width / 2, x + width / 2, y - height / 2, y + height / 2)


class ResolvedPad(PadDef):
    layer: Literal["TopLayer", "MultiLayer"]
    corner_radius_pct: float

    @property
    def bounds(self) -> Bounds:
        return centered_bounds(self.x_mm, self.y_mm, self.width_mm, self.height_mm)


@dataclass(frozen=True)
class Line:
    layer: str
    start_mm: XY
    end_mm: XY
    width_mm: float


@dataclass(frozen=True)
class Dot:
    layer: str
    center_mm: XY
    diameter_mm: float


@dataclass(frozen=True)
class Arc:
    layer: str
    center_mm: XY
    radius_mm: float
    start_deg: float
    end_deg: float
    width_mm: float
    pad_designator: str | None = None


@dataclass(frozen=True)
class AnnularRing:
    designator: str
    x_mm: float
    y_mm: float
    outer_diameter_mm: float
    inner_diameter_mm: float
    solder_mask_enabled: bool
    solder_mask_expansion_mm: float
    paste_mask_enabled: bool
    paste_mask_expansion_mm: float
    paste_ring_segments: int | None = None
    paste_ring_bridge_mm: float | None = None
    paste_ring_rotation_deg: float = 0.0

    @property
    def bounds(self) -> Bounds:
        return centered_bounds(self.x_mm, self.y_mm, self.outer_diameter_mm, self.outer_diameter_mm)


@dataclass(frozen=True)
class Fill:
    layer: str
    pad_designator: str
    bounds: Bounds


@dataclass(frozen=True)
class Region:
    layer: str
    points_mm: tuple[XY, ...]
    pad_designator: str | None = None

    @property
    def bounds(self) -> Bounds:
        x, y = zip(*self.points_mm)
        return Bounds(min(x), max(x), min(y), max(y))


@dataclass(frozen=True)
class Terminal:
    designator: str
    side: Side | None
    x_mm: float
    y_mm: float
    length_mm: float
    width_mm: float


@dataclass(frozen=True)
class IpcCalculation:
    axis: str
    profile: str
    table_ref: str
    density: str
    z_mm: float
    g_mm: float
    x_mm: float
    toe_mm: float
    heel_mm: float
    side_mm: float


@dataclass(frozen=True)
class ResolvedFootprint:
    name: str
    pads: list[ResolvedPad]
    body_bounds: Bounds
    component_bounds: Bounds
    courtyard_bounds: Bounds
    courtyard_excess_mm: float
    silkscreen: list[Line]
    pin1_marker: Dot | None
    assembly: list[Line]
    courtyard: list[Line]
    reference_outline: list[Line]
    paste_windows: list[Fill]
    terminals: list[Terminal]
    ipc_calculations: list[IpcCalculation]
    pad_arcs: list[Arc] = field(default_factory=list)
    annular_rings: list[AnnularRing] = field(default_factory=list)
    regions: list[Region] = field(default_factory=list)
    physical_component_bounds: Bounds | None = None

    @property
    def model_bounds(self) -> Bounds:
        return self.physical_component_bounds or self.component_bounds


def _dimension(value: DimRange | None, name: str) -> DimRange:
    if value is None:
        raise ValueError(f"package.dimensions.{name} is required")
    return value


def _locations(count: int, pitch: float) -> list[float]:
    return [(index - (count - 1) / 2) * pitch for index in range(count)]


def _span(package: Package, axis: str) -> DimRange:
    dims = package.dimensions
    value = getattr(dims, f"lead_span_{axis}")
    body = dims.body_length if axis == "x" else dims.body_width
    if package.family == "chip":
        if value is not None and abs(value.nom - body.nom) > 1e-9:
            raise ValueError("chip lead span must match its body envelope")
        return body
    if value is None and package.family in NO_LEAD:
        value = body
    return _dimension(value, f"lead_span_{axis}")


def _rows(package: Package) -> list[tuple[Side, float]]:
    dims = package.dimensions
    family = package.family
    if family == "chip":
        if dims.pin_count != 2:
            raise ValueError("chip requires two terminals")
        return [("left", 0.0), ("right", 0.0)]
    pitch = _dimension(dims.pitch, "pitch").nom
    if family in {"qfp", "qfn"}:
        rows, cols = dims.rows, dims.cols
        if rows is None and cols is None and dims.pin_count % 4 == 0:
            rows = cols = dims.pin_count // 4
        if not rows or not cols or 2 * (rows + cols) != dims.pin_count:
            raise ValueError("quad packages require pin_count = 2 * (rows + cols)")
        along_y = _locations(rows, pitch)
        along_x = _locations(cols, pitch)
        return ([("left", n) for n in reversed(along_y)] + [("bottom", n) for n in along_x]
                + [("right", n) for n in along_y] + [("top", n) for n in reversed(along_x)])
    if family == "sot23":
        if dims.pin_count not in {3, 5, 6}:
            raise ValueError("sot23 supports 3, 5 or 6 terminals")
        left = (dims.pin_count + 1) // 2
        right = dims.pin_count - left
        # On the five-lead variant the middle position on the opposite row is vacant.
        opposite = [-pitch, pitch] if dims.pin_count == 5 else _locations(right, pitch)
        return [("left", n) for n in reversed(_locations(left, pitch))] + [
            ("right", n) for n in opposite
        ]
    if dims.pin_count < 2 or dims.pin_count % 2:
        raise ValueError("dual-row packages require an even pin_count")
    offsets = _locations(dims.pin_count // 2, pitch)
    if dims.lead_span_y is not None and dims.lead_span_x is None:
        return [("bottom", n) for n in offsets] + [("top", n) for n in reversed(offsets)]
    return [("left", n) for n in reversed(offsets)] + [("right", n) for n in offsets]


def _orient(side: Side, along: float, package: Package) -> tuple[Side, float]:
    if package.pin1_quadrant.endswith("right"):
        if side in {"left", "right"}:
            side = "right" if side == "left" else "left"
        else:
            along = -along
    if package.pin1_quadrant.startswith("bottom"):
        if side in {"top", "bottom"}:
            return ("bottom" if side == "top" else "top"), along
        return side, -along
    return side, along


def _point(side: Side, along: float, distance: float) -> XY:
    if side == "left":
        return -distance, along
    if side == "right":
        return distance, along
    return along, distance if side == "top" else -distance


def _axis(side: Side) -> str:
    return "x" if side in {"left", "right"} else "y"


def _profile_name(package: Package, axis: str) -> str | None:
    dims = package.dimensions
    family = package.family
    if family == "chip":
        return "chip_1608_and_larger" if dims.body_length.nom >= 1.6 else "chip_smaller_than_1608"
    if family in GULL_WING:
        return "gull_wing_fine" if dims.pitch and dims.pitch.nom <= 0.625 else "gull_wing_coarse"
    if family in NO_LEAD:
        body = dims.body_length if axis == "x" else dims.body_width
        if _span(package, axis).nom < body.nom - 1e-9:
            return "pullback_no_lead"
        return "quad_flat_no_lead" if family == "qfn" else "small_outline_no_lead"
    return None


def _goals(ipc: IpcNominal, name: str, density: str) -> LandPatternProfile | FilletGoals:
    try:
        return ipc.profiles[name] if density == "B" else ipc.alternate_densities[density][name]
    except KeyError as error:
        raise ValueError(f"no IPC profile {name} is configured for density {density}") from error


def _ipc_axis(package: Package, axis: str, ipc: IpcNominal) -> IpcCalculation:
    dims = package.dimensions
    span = _span(package, axis)
    length = _dimension(dims.lead_length, "lead_length")
    width = dims.lead_width or (dims.body_width if package.family == "chip" else None)
    width = _dimension(width, "lead_width")
    profile = _profile_name(package, axis)
    density = package.land_pattern.ipc_density
    goals = _goals(ipc, profile, density)
    body = dims.body_length if axis == "x" else dims.body_width
    gap_min, gap_max = span.low - 2 * length.high, span.high - 2 * length.low
    heel = goals.heel_mm
    if package.family in GULL_WING and gap_min <= body.high and length.high <= 0.5:
        heel = ipc.short_gull_wing_heel_mm.get(density, goals.heel_mm)

    def rss(component_tolerance: float) -> float:
        return hypot(component_tolerance, ipc.fabrication_tolerance_mm, ipc.placement_tolerance_mm)

    z = span.low + 2 * goals.toe_mm + rss(span.high - span.low)
    base_gap = gap_max - rss(gap_max - gap_min)
    gap = base_gap - 2 * heel
    if package.family in NO_LEAD and dims.thermal_pad is not None:
        thermal_dimension = dims.thermal_pad.length if axis == "x" else dims.thermal_pad.width
        # Use the Table 3-15 exposed-pad clearance target for both QFN and DFN lands.
        gap = max(gap, thermal_dimension.nom + 2 * ipc.qfn_ep_min_clearance_mm)
        heel = (base_gap - gap) / 2
    land_width = width.low + 2 * goals.side_mm + rss(width.high - width.low)
    if not 0 <= gap < z or land_width <= 0:
        raise ValueError(f"IPC profile {profile} yields invalid {axis.upper()} land dimensions")
    return IpcCalculation(axis, profile, ipc.profiles[profile].table_ref,
                          density, z, gap, land_width, goals.toe_mm, heel, goals.side_mm)


def _stock_terminals(package: Package) -> list[Terminal]:
    dims = package.dimensions
    if package.family == "custom":
        return []
    if package.family == "pin_header":
        rows, cols = dims.rows or 1, dims.cols
        if cols is None:
            cols = dims.pin_count // rows
        if rows not in (1, 2) or rows * cols != dims.pin_count:
            raise ValueError("pin_header requires 1 or 2 rows and pin_count = rows * cols")
        pitch = _dimension(dims.pitch, "pitch").nom if dims.pin_count > 1 else 0.0
        diagonal = _dimension(dims.tht_lead_diameter, "tht_lead_diameter").nom
        width = diagonal / sqrt(2)
        y_positions = _locations(rows, pitch)
        if not package.pin1_quadrant.startswith("bottom"):
            y_positions.reverse()
        x_positions = _locations(cols, pitch)
        if package.pin1_quadrant.endswith("right"):
            x_positions.reverse()
        points = [(x, y) for x in x_positions for y in y_positions]
        return [Terminal(str(i), None, x, y, width, width)
                for i, (x, y) in enumerate(points, start=1)]
    length = _dimension(dims.lead_length, "lead_length").nom
    width = dims.lead_width or (dims.body_width if package.family == "chip" else None)
    width = _dimension(width, "lead_width").nom
    terminals = []
    for index, (side, along) in enumerate(_rows(package), start=1):
        side, along = _orient(side, along, package)
        span = _span(package, _axis(side)).nom
        if 2 * length >= span:
            raise ValueError("opposed package terminals leave no space between their heels")
        x, y = _point(side, along, (span - length) / 2)
        terminals.append(Terminal(str(index), side, x, y, length, width))
    return terminals


def _has_terminal_dimensions(package: Package) -> bool:
    dims = package.dimensions
    family = package.family
    if family == "custom":
        return False
    if family == "pin_header":
        return dims.tht_lead_diameter is not None and (dims.pin_count == 1 or dims.pitch is not None)
    if family == "chip":
        return dims.lead_length is not None
    if not all((dims.pitch, dims.lead_length, dims.lead_width)):
        return False
    if family == "qfp":
        return dims.lead_span_x is not None and dims.lead_span_y is not None
    return family in NO_LEAD or dims.lead_span_x is not None or dims.lead_span_y is not None


def _ipc_pads(
    package: Package, standards: DesignStandards, terminals: list[Terminal], shift: XY,
) -> tuple[list[PadDef], list[IpcCalculation]]:
    dims = package.dimensions
    if package.family == "pin_header":
        process = standards.pcb.process
        allowance = process.tht_drill_allowance_mm
        hole = dims.tht_lead_diameter.high + (allowance.min + allowance.max) / 2
        diameter = hole + 2 * process.min_tht_annular_ring_mm
        return [PadDef(designator=t.designator, x_mm=t.x_mm + shift[0], y_mm=t.y_mm + shift[1],
                       width_mm=diameter, height_mm=diameter, hole_mm=hole,
                       shape="rect" if t.designator == "1" else "round", paste_mask_enabled=False)
                for t in terminals], []
    calculations = {axis: _ipc_axis(package, axis, standards.pcb.land_pattern.ipc_nominal)
                    for axis in sorted({_axis(t.side) for t in terminals})}
    pads = []
    for t in terminals:
        axis = _axis(t.side)
        calc = calculations[axis]
        pad_length = (calc.z_mm - calc.g_mm) / 2
        x, y = _point(t.side, t.y_mm if axis == "x" else t.x_mm, (calc.z_mm + calc.g_mm) / 4)
        width, height = (pad_length, calc.x_mm) if axis == "x" else (calc.x_mm, pad_length)
        pads.append(PadDef(designator=t.designator, x_mm=x, y_mm=y,
                           width_mm=width, height_mm=height, shape="rounded_rect"))
    if dims.thermal_pad:
        ep = dims.thermal_pad
        pads.append(PadDef(designator=ep.designator, x_mm=shift[0], y_mm=shift[1],
                           width_mm=ep.length.nom, height_mm=ep.width.nom))
    return pads, list(calculations.values())


def _resolved_pad(pad: PadDef) -> ResolvedPad:
    corner = pad.corner_radius_pct
    if corner is None:
        corner = 25.0 if pad.shape == "rounded_rect" else 0.0
    return ResolvedPad(**(pad.model_dump() | {
        "layer": "TopLayer" if pad.hole_mm is None else "MultiLayer",
        "paste_mask_enabled": pad.paste_mask_enabled and pad.hole_mm is None and not pad.paste_windows,
        "corner_radius_pct": corner,
    }))


def _region_points(polygon: Polygon, layer: str) -> tuple[XY, ...]:
    if polygon.is_empty or polygon.interiors:
        raise ValueError(f"{layer} custom pad aperture must have a nonempty exterior without holes")
    # Work on the same 0.0001 mm grid as the AD23 job, with exact collinearity tests.
    grid = []
    for x, y in orient(polygon, sign=1).exterior.coords[:-1]:
        vertex = round(x * 10000), round(y * 10000)
        if not grid or vertex != grid[-1]:
            grid.append(vertex)
    if grid and grid[0] == grid[-1]:
        grid.pop()
    points = []
    for a, b, c in zip(grid[-1:] + grid[:-1], grid, grid[1:] + grid[:1]):
        if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
            points.append((b[0] / 10000, b[1] / 10000))
    _pad_polygon(points, f"{layer} custom pad outline on the job coordinate grid")
    return tuple(points)


def _custom_regions(pad: PadDef) -> list[Region]:
    copper = Polygon(pad.custom_outline_mm)
    regions = [Region("TopLayer", _region_points(copper, "TopLayer"), pad.designator)]
    for layer, enabled, expansion in (
        ("TopSolder", pad.solder_mask_enabled, pad.solder_mask_expansion_mm),
        ("TopPaste", pad.paste_mask_enabled, pad.paste_mask_expansion_mm),
    ):
        if not enabled:
            continue
        if layer == "TopPaste" and pad.paste_polygons_mm is not None:
            polygons = [Polygon(points) for points in pad.paste_polygons_mm]
        elif abs(expansion) <= 1e-9:
            regions.append(Region(layer, regions[0].points_mm, pad.designator))
            continue
        else:
            aperture = copper.buffer(expansion, join_style=2, mitre_limit=5.0)
            polygons = aperture.geoms if isinstance(aperture, MultiPolygon) else (aperture,)
        regions.extend(Region(layer, _region_points(polygon, layer), pad.designator) for polygon in polygons)
    return regions


def _resolve_ring(pad: PadDef, inner: float) -> tuple[ResolvedPad, AnnularRing, list[Arc]]:
    center = (pad.x_mm, pad.y_mm)
    radius = (pad.width_mm + inner) / 4
    width = (pad.width_mm - inner) / 2
    anchor_mask_exp = min(0.0, pad.solder_mask_expansion_mm) if pad.solder_mask_enabled else 0.0
    anchor = ResolvedPad(designator=pad.designator, x_mm=pad.x_mm, y_mm=pad.y_mm + radius,
                         width_mm=width, height_mm=width, shape="round", layer="TopLayer",
                         corner_radius_pct=0, solder_mask_enabled=pad.solder_mask_enabled,
                         solder_mask_expansion_mm=anchor_mask_exp, paste_mask_enabled=False)
    count, bridge, rotation = pad.paste_ring_segments, pad.paste_ring_bridge_mm, pad.paste_ring_rotation_deg
    ring = AnnularRing(pad.designator, *center, pad.width_mm, inner, pad.solder_mask_enabled,
                       pad.solder_mask_expansion_mm, pad.paste_mask_enabled, pad.paste_mask_expansion_mm,
                       count, bridge, rotation)
    arcs = [Arc("TopLayer", center, radius, 0, 360, width, pad.designator)]
    if pad.solder_mask_enabled:
        arcs.append(Arc("TopSolder", center, radius, 0, 360, width + 2 * pad.solder_mask_expansion_mm,
                        pad.designator))
    if pad.paste_mask_enabled:
        paste_width = width + 2 * pad.paste_mask_expansion_mm
        if count is None:
            arcs.append(Arc("TopPaste", center, radius, 0, 360, paste_width, pad.designator))
        else:
            # The chord between cap centers is the bridge plus both cap radii.
            half_gap = degrees(asin((paste_width + bridge) / (2 * radius)))
            step = 360 / count
            for k in range(count):
                start = (rotation % 360 + k * step + half_gap) % 360
                arcs.append(Arc("TopPaste", center, radius, start, start + step - 2 * half_gap,
                                paste_width, pad.designator))
    return anchor, ring, arcs


def _paste_fills(package: Package, pads: list[ResolvedPad], standards: DesignStandards) -> list[Fill]:
    ep = package.dimensions.thermal_pad
    if ep is not None and sum(pad.designator == ep.designator for pad in pads) != 1:
        raise ValueError("thermal pad designator must match exactly one copper pad")
    fills = []
    for pad in pads:
        if pad.custom_outline_mm is not None:
            continue
        windows = [centered_bounds(w.x_mm, w.y_mm, w.width_mm, w.height_mm)
                   for w in pad.paste_windows]
        if ep is not None and pad.designator == ep.designator:
            if pad.hole_mm is not None:
                raise ValueError("thermal pad must be a surface-mount pad")
            pad.paste_mask_enabled = False
            radius = pad.corner_radius_mm
            copper_area = pad.width_mm * pad.height_mm - (4 - pi) * radius**2
            if not windows:
                rows, cols = ep.paste_grid
                if rows * cols < 2:
                    raise ValueError("thermal pad requires multiple paste windows")
                cell_x, cell_y = pad.width_mm / cols, pad.height_mm / rows
                scale = sqrt(copper_area / (pad.width_mm * pad.height_mm) * ep.coverage_percent / 100)
                windows = [centered_bounds(pad.x_mm + x, pad.y_mm + y, cell_x * scale, cell_y * scale)
                           for y in _locations(rows, cell_y) for x in _locations(cols, cell_x)]
            for index, w in enumerate(windows):
                dx = max(abs(w.xmin - pad.x_mm), abs(w.xmax - pad.x_mm))
                dy = max(abs(w.ymin - pad.y_mm), abs(w.ymax - pad.y_mm))
                if hypot(max(0.0, dx - pad.width_mm / 2 + radius),
                         max(0.0, dy - pad.height_mm / 2 + radius)) > radius + 1e-9:
                    raise ValueError("thermal paste window extends outside its copper pad")
                if any(max(w.xmin, p.xmin) < min(w.xmax, p.xmax)
                       and max(w.ymin, p.ymin) < min(w.ymax, p.ymax) for p in windows[:index]):
                    raise ValueError("thermal paste windows overlap")
            coverage = 100 * sum((w.xmax - w.xmin) * (w.ymax - w.ymin) for w in windows) / copper_area
            limits = standards.pcb.process.thermal_pad_paste_coverage_percent
            if len(windows) < 2 or not limits.min - 1e-9 <= coverage <= limits.max + 1e-9:
                raise ValueError(f"thermal paste requires multiple windows with {limits.min:g}–{limits.max:g}% coverage")
        fills.extend(Fill("TopPaste", pad.designator, w) for w in windows)
    return fills


def _outline(bounds: Bounds, layer: str, width: float) -> list[Line]:
    corners = [(bounds.xmin, bounds.ymin), (bounds.xmax, bounds.ymin),
               (bounds.xmax, bounds.ymax), (bounds.xmin, bounds.ymax)]
    return [Line(layer, start, end, width) for start, end in zip(corners, corners[1:] + corners[:1])]


def _non_polarized_2pin_smd_silkscreen_style(
    spec: ComponentSpec,
) -> Literal["capacitor_brackets", "closed_box"] | None:
    package = spec.package
    if (package.mount_type == "smd" and package.dimensions.pin_count == 2
            and package.polarity_mark_required is False):
        return "capacitor_brackets" if spec.metadata.component_type == "C:贴片电容" else "closed_box"
    return None


def _capacitor_brackets(outer: Bounds, width: float) -> list[Line]:
    outer_len = outer.xmax - outer.xmin
    leg = round(min(0.28 * outer_len, max(width, (outer_len - 3 * width) / 2)), 4)
    tracks = []
    for edge, inner in ((outer.xmin, outer.xmin + leg), (outer.xmax, outer.xmax - leg)):
        bottom, top = (edge, outer.ymin), (edge, outer.ymax)
        tracks.extend((Line("TopOverlay", bottom, top, width),
                       Line("TopOverlay", top, (inner, outer.ymax), width),
                       Line("TopOverlay", bottom, (inner, outer.ymin), width)))
    return tracks


def _silk_segments(outline: list[Line], obstacles: list[Bounds]) -> list[Line]:
    segments = []
    for line in outline:
        horizontal = line.start_mm[1] == line.end_mm[1]
        axis, cross = (0, 1) if horizontal else (1, 0)
        start, end = sorted((line.start_mm[axis], line.end_mm[axis]))
        fixed = line.start_mm[cross]
        intervals = [(start, end)]
        for box in obstacles:
            lo, hi = (box.ymin, box.ymax) if horizontal else (box.xmin, box.xmax)
            if lo <= fixed <= hi:
                a, b = (box.xmin, box.xmax) if horizontal else (box.ymin, box.ymax)
                intervals = [(p, q) for i, j in intervals
                             for p, q in ((i, min(j, a)), (max(i, b), j)) if p < q]
        for a, b in intervals:
            if b - a >= line.width_mm:
                start_xy, end_xy = ((a, fixed), (b, fixed)) if horizontal else ((fixed, a), (fixed, b))
                segments.append(Line(line.layer, start_xy, end_xy, line.width_mm))
    return segments


def _check_pad_types(package: Package, pads: list[ResolvedPad]) -> None:
    drilled = [pad for pad in pads if pad.hole_mm is not None]
    mechanical = {name for exc in package.land_pattern.pin_mapping_exceptions if exc.kind == "mechanical"
                  for name in (exc.pad_designators or [exc.designator])}
    if package.mount_type == "smd" and any(p.designator not in mechanical for p in drilled):
        raise ValueError("drilled pads on an SMD package must be declared mechanical")
    if package.mount_type == "tht" and len(drilled) != len(pads):
        raise ValueError("through-hole package pads require hole_mm")
    if any(not pad.plated and pad.designator not in mechanical for pad in drilled):
        raise ValueError("unplated holes must be declared as mechanical")
    for pad in pads:
        if sum(other.designator == pad.designator for other in pads) > 1 and not any(
            exc.kind in {"multiple_pads", "shared"}
            and pad.designator in (exc.pad_designators or [exc.designator])
            for exc in package.land_pattern.pin_mapping_exceptions
        ):
            raise ValueError(f"repeated pad {pad.designator} requires a pin_mapping_exception")


def resolve_footprint(spec: ComponentSpec, standards: DesignStandards) -> ResolvedFootprint:
    """Resolve copper and manufacturing primitives without using CAD libraries."""
    package = spec.package
    dims = package.dimensions
    land = package.land_pattern
    pcb = standards.pcb
    terminals = _stock_terminals(package) if land.source == "ipc_nominal" or _has_terminal_dimensions(package) else []
    shift = package.body_center_mm or (0.0, 0.0)
    if package.origin_convention == "tht_pin_1":
        if terminals:
            shift = (-terminals[0].x_mm, -terminals[0].y_mm)
        elif package.family != "custom":
            span_x = ((dims.cols or dims.pin_count // (dims.rows or 1)) - 1) * (dims.pitch.nom if dims.pitch else 0)
            span_y = ((dims.rows or 1) - 1) * (dims.pitch.nom if dims.pitch else 0)
            shift = (-span_x / 2 if package.pin1_quadrant.endswith("right") else span_x / 2,
                     span_y / 2 if package.pin1_quadrant.startswith("bottom") else -span_y / 2)
        elif package.body_center_mm is None:
            raise ValueError("a custom package with tht_pin_1 requires body_center_mm")
        else:
            shift = package.body_center_mm
    calculated = []
    if land.pads:
        pad_defs = land.pads
    else:
        pad_defs, calculated = _ipc_pads(package, standards, terminals, shift)
    pads, pad_arcs, annular_rings, regions = [], [], [], []
    for pad in pad_defs:
        if pad.custom_outline_mm is not None:
            anchor = _resolved_pad(pad).model_copy(update={
                "solder_mask_enabled": False, "solder_mask_expansion_mm": 0.0,
                "paste_mask_enabled": False, "paste_mask_expansion_mm": 0.0,
            })
            pads.append(anchor)
            regions.extend(_custom_regions(pad))
        elif pad.annular_inner_diameter_mm is None:
            pads.append(_resolved_pad(pad))
        else:
            anchor, ring, arcs = _resolve_ring(pad, pad.annular_inner_diameter_mm)
            pads.append(anchor)
            annular_rings.append(ring)
            pad_arcs.extend(arcs)
    _check_pad_types(package, pads)
    first = spec.symbol.pins[0].designator
    keys = (package.pin1_designator,) if package.pin1_designator is not None else ("1", first)
    pin1 = next((pad for key in keys for pad in pads if pad.designator == key), pads[0])
    if package.origin_convention == "tht_pin_1" and (
        pin1.hole_mm is None or hypot(pin1.x_mm, pin1.y_mm) > 1e-9
    ):
        raise ValueError("tht_pin_1 requires a drilled pin 1 at (0, 0)")
    if package.family == "pin_header" and land.source == "datasheet_recommended" and terminals:
        by_designator = {pad.designator: pad for pad in pads}
        try:
            terminals = [Terminal(t.designator, t.side, by_designator[t.designator].x_mm - shift[0],
                                  by_designator[t.designator].y_mm - shift[1], t.length_mm, t.width_mm)
                         for t in terminals]
        except KeyError as error:
            raise ValueError(f"pin header is missing pad {error.args[0]}") from error

    body = centered_bounds(*shift, dims.body_length.nom, dims.body_width.nom)
    component = centered_bounds(*(package.component_center_mm or shift),
                                max(dims.body_length.nom, dims.lead_span_x.nom if dims.lead_span_x else 0),
                                max(dims.body_width.nom, dims.lead_span_y.nom if dims.lead_span_y else 0))
    rounded_envelope = component.expand(1e-9)
    if rounded_envelope.union(body) != rounded_envelope:
        raise ValueError("component envelope must enclose the body")
    copper_regions = [region for region in regions if region.layer == "TopLayer"]
    physical_component = component if copper_regions else None
    for region in copper_regions:
        component = component.union(region.bounds)
    envelope = component
    for pad in pads:
        envelope = envelope.union(pad.bounds)
    for ring in annular_rings:
        envelope = envelope.union(ring.bounds)
    ipc = pcb.land_pattern.ipc_nominal
    profile = _profile_name(package, "x")
    excess = (land.courtyard_excess_mm if land.courtyard_excess_mm is not None else
              _goals(ipc, profile, land.ipc_density).courtyard_excess_mm if profile else 0.25)
    courtyard = envelope.expand(excess)

    process = pcb.process
    line_width = process.min_silkscreen_line_width_mm
    clearance = max(0.20, process.min_silkscreen_clearance_mm)
    keepouts = [pad.bounds.expand(max(0.0, pad.solder_mask_expansion_mm) if pad.solder_mask_enabled else 0.0)
                for pad in pads]
    keepouts.extend(ring.bounds.expand(max(0.0, ring.solder_mask_expansion_mm) if ring.solder_mask_enabled else 0.0)
                    for ring in annular_rings)
    keepouts.extend(region.bounds for region in regions if region.layer in {"TopLayer", "TopSolder"})
    layers = pcb.mechanical_layers
    assembly_layer = f"Mechanical {layers.mechanical_assembly_3d}"
    assembly = _outline(body, assembly_layer, line_width)
    if (silk_style := _non_polarized_2pin_smd_silkscreen_style(spec)) is not None:
        protected = body
        for box in keepouts:
            protected = protected.union(box)
        outer = protected.expand(clearance + line_width / 2)
        silk = (_capacitor_brackets(outer, line_width) if silk_style == "capacitor_brackets"
                else _outline(outer, "TopOverlay", line_width))
        marker = None
    else:
        silk_bounds = body.expand(line_width / 2)
        silk = _silk_segments(_outline(silk_bounds, "TopOverlay", line_width),
                              [box.expand(clearance + line_width / 2) for box in keepouts])
        quadrant = package.pin1_quadrant
        right = quadrant.endswith("right")
        bottom = quadrant.startswith("bottom")
        edge_x = body.xmax if right else body.xmin
        corner_y = body.ymin if bottom else body.ymax
        radius = 0.15
        if right:
            marker_y = (body.ymin + body.ymax) / 2 if quadrant == "right" else corner_y
        else:
            marker_y = min(body.ymax, max(body.ymin, pin1.y_mm))
        outward = 1 if right else -1
        nearby_edges = [box.xmax if right else box.xmin for box in keepouts
                        if box.ymin - clearance - radius <= marker_y <= box.ymax + clearance + radius]
        marker_x = (max if right else min)([edge_x + outward * line_width * 1.5, *nearby_edges])
        marker_x += outward * (clearance + radius)
        marker = Dot("TopOverlay", (marker_x, marker_y), radius * 2)
        corner_size = min(dims.body_length.nom, dims.body_width.nom) / 4
        inner_x = edge_x - outward * corner_size
        if quadrant == "right":
            assembly.extend(Line(assembly_layer, (edge_x, marker_y + dy), (inner_x, marker_y), line_width)
                            for dy in (-corner_size / 2, corner_size / 2))
        else:
            inward_y = corner_size if bottom else -corner_size
            assembly.append(Line(assembly_layer, (edge_x, corner_y + inward_y), (inner_x, corner_y), line_width))
    reference_outline = []
    if land.include_reference_outline:
        reference_layer = f"Mechanical {layers.mechanical_outline}"
        if land.reference_outline_segments:
            reference_outline = [
                Line(reference_layer, segment.start_mm, segment.end_mm, segment.width_mm or line_width)
                for segment in land.reference_outline_segments
            ]
        else:
            reference_outline = _outline(body, reference_layer, line_width)
    terminals = [Terminal(t.designator, t.side, t.x_mm + shift[0], t.y_mm + shift[1],
                          t.length_mm, t.width_mm) for t in terminals]
    terminals.extend(Terminal(name, None, contact.x_mm, contact.y_mm, contact.width_mm, contact.height_mm)
                     for name, contact in dims.physical_terminals.items())
    return ResolvedFootprint(
        package.footprint_name, pads, body, component, courtyard, excess, silk, marker, assembly,
        _outline(courtyard, f"Mechanical {layers.mechanical_courtyard}", line_width),
        reference_outline,
        _paste_fills(package, pads, standards), terminals, calculated, pad_arcs, annular_rings,
        regions, physical_component,
    )


class ResolvedPin(SymbolPin):
    x_mil: float
    y_mil: float
    body_x_mil: float
    body_y_mil: float
    pin_length_mil: float


@dataclass(frozen=True)
class ResolvedSymbolPart:
    part_id: int
    name: str
    body_width_mil: float
    body_height_mil: float


@dataclass(frozen=True)
class ResolvedSymbol:
    name: str
    style: str
    body_width_mil: float
    body_height_mil: float
    pins: list[ResolvedPin]
    parameters: dict[str, str]
    parameter_locations_mil: dict[str, tuple[float, float]]
    body_style: SchematicBodyStyle
    part_count: int = 1
    parts: tuple[ResolvedSymbolPart, ...] = ()
    graphic_template: str | None = None
    show_pin_names: bool = True
    graphics: tuple[SymbolGraphic, ...] = ()


def _place_graphic_pins(anchors: list[tuple[SymbolPin, Point]], rules: SchematicStandards) -> list[ResolvedPin]:
    grid = rules.grid_mil
    directions = {"left": (-1, 0), "right": (1, 0), "top": (0, 1), "bottom": (0, -1)}
    pins = []
    bodies, connections = set(), set()
    for pin, (body_x, body_y) in anchors:
        length = pin.pin_length_mil or 100
        dx, dy = directions[pin.side]
        x, y = body_x + dx * length, body_y + dy * length
        if any(value % grid for value in (length, body_x, body_y, x, y)):
            raise ValueError(f"pin {pin.designator} length and graphic anchors must match the schematic grid")
        if not pin.hidden:
            body, connection = (body_x, body_y, pin.side), (x, y)
            if body in bodies or connection in connections:
                raise ValueError(f"pin {pin.designator} overlaps another visible pin in part {pin.part_id}")
            bodies.add(body)
            connections.add(connection)
        pins.append(ResolvedPin(**(pin.model_dump() | {"pin_length_mil": length}),
                                x_mil=x, y_mil=y, body_x_mil=body_x, body_y_mil=body_y))

    for side in directions:
        axis = "body_y_mil" if side in {"left", "right"} else "body_x_mil"
        ordered = sorted((pin for pin in pins if pin.side == side), key=lambda pin: getattr(pin, axis))
        groups = [group for group, _ in groupby(ordered, key=lambda pin: pin.group) if group]
        if len(groups) != len(set(groups)):
            raise ValueError(f"part {pins[0].part_id} {side} pin groups must be contiguous in template order")
    return pins


def _resolve_symbol_part(
    symbol: Symbol, part_id: int, part_pins: list[SymbolPin], rules: SchematicStandards,
) -> tuple[ResolvedSymbolPart, list[ResolvedPin]]:
    grid = rules.grid_mil
    sides: tuple[Side, ...] = ("left", "right", "top", "bottom")
    grouped: dict[Side, dict[str, list[SymbolPin]]] = {side: {} for side in sides}
    for pin in part_pins:
        grouped[pin.side].setdefault(pin.group, []).append(pin)
    font_height = rules.default_font.size_pt * 1000 / 72
    slot = max(1, ceil(font_height / grid))
    placed: dict[Side, list[tuple[SymbolPin, int]]] = {side: [] for side in sides}
    spans, label_depths = {}, {}
    for side in sides:
        index = 0
        for group in grouped[side].values():
            for pin in group:
                placed[side].append((pin, index))
                index += slot
            index += 1
        spans[side] = placed[side][-1][1] if placed[side] else 0
        label_depths[side] = max((len(pin.name) * font_height + grid
                                  for pin, _ in placed[side] if pin.name and not pin.hidden), default=0)

    def half_extent(across: tuple[Side, Side], inward: tuple[Side, Side], minimum: float) -> float:
        inward_space = sum(label_depths[side] for side in inward) + grid
        across_space = (max(spans[side] for side in across) + 2) * grid
        if any(placed[side] for side in across):
            across_space += 2 * max(label_depths[side] for side in inward)
        return ceil(max(minimum, inward_space, across_space) / (2 * grid)) * grid

    half_x = half_extent(("top", "bottom"), ("left", "right"), symbol.body_width_mil or 4 * grid)
    half_y = half_extent(("left", "right"), ("top", "bottom"), symbol.body_height_mil or 4 * grid)
    pins = []
    for side in sides:
        for pin, index in placed[side]:
            offset = (index - spans[side] // 2) * grid
            length = pin.pin_length_mil or rules.default_pin_length_mil
            if length % grid:
                raise ValueError(f"pin {pin.designator} length is not a multiple of the schematic grid")
            if side == "left":
                positions = (-half_x - length, -offset, -half_x, -offset)
            elif side == "right":
                positions = (half_x + length, -offset, half_x, -offset)
            elif side == "top":
                positions = (offset, half_y + length, offset, half_y)
            else:
                positions = (offset, -half_y - length, offset, -half_y)
            x, y, body_x, body_y = positions
            pins.append(ResolvedPin(**(pin.model_dump() | {"pin_length_mil": length}),
                                    x_mil=x, y_mil=y, body_x_mil=body_x, body_y_mil=body_y))
    name = symbol.part_names.get(part_id, f"Part {part_id}")
    return ResolvedSymbolPart(part_id, name, half_x * 2, half_y * 2), pins


def resolve_symbol(spec: ComponentSpec, standards: dict | DesignStandards) -> ResolvedSymbol:
    """Place each part's pins on the grid and position shared parameters."""
    if isinstance(standards, DesignStandards):
        rules = standards.schematic
    else:
        rules = SchematicStandards.model_validate(standards.get("schematic", standards))
    symbol = spec.symbol
    pins_by_part: dict[int, list[SymbolPin]] = {}
    for pin in symbol.pins:
        pins_by_part.setdefault(pin.part_id, []).append(pin)
    parts = []
    pins = []
    graphics = []
    for part_id in range(1, symbol.part_count + 1):
        part_pins = pins_by_part[part_id]
        if symbol.graphic_template is None:
            part, placed_pins = _resolve_symbol_part(symbol, part_id, part_pins, rules)
        else:
            artwork, anchors = resolve_graphic_part(symbol.graphic_template, part_id, part_pins)
            placed_pins = _place_graphic_pins(anchors, rules)
            left, bottom, right, top = union_bounds([graphic_bounds(item) for item in artwork])
            name = symbol.part_names.get(part_id, f"Part {part_id}")
            part = ResolvedSymbolPart(part_id, name, right - left, top - bottom)
            graphics.extend(artwork)
        parts.append(part)
        pins.extend(placed_pins)

    m = spec.metadata
    parameters = {
        "Designator": m.designator_prefix + "?",
        "Comment": m.comment,
        "Description": m.description,
        "类型": m.component_type,
        "物料编码": m.part_code,
        "参数": m.parameter_detail,
        "规格型号": m.mpn,
        "封装": spec.package.footprint_name,
        "厂家": m.manufacturer,
        "是否空贴": m.do_not_populate,
        "Datasheet": m.datasheet_file,
    }
    missing = set(rules.required_parameters) - parameters.keys()
    if missing:
        raise ValueError(f"unsupported required schematic parameters: {', '.join(sorted(missing))}")
    max_half_x = max(part.body_width_mil for part in parts) / 2
    max_half_y = max(part.body_height_mil for part in parts) / 2
    bottom_pin_ends = [pin.y_mil for pin in pins if pin.side == "bottom"]
    first = parts[0]
    body_width, body_height = first.body_width_mil, first.body_height_mil
    left, bottom, top = -max_half_x, -max_half_y, max_half_y
    designator_y, comment_y = top + 300, top + 160
    body_style = rules.body_style
    if graphics:
        left, bottom, right, top = union_bounds([graphic_bounds(item) for item in graphics])
        body_width, body_height = right - left, top - bottom
        body_style = SchematicBodyStyle(is_solid=True, fill_color_bgr=GRAPHIC_FILL_COLOR_BGR,
                                        fill_color_hex="#FFFFB0", line_color_bgr=GRAPHIC_LINE_COLOR_BGR,
                                        line_color_hex="#000080")
    mpn_y = (min(bottom_pin_ends) - rules.mpn_bottom_pin_gap_mil if bottom_pin_ends
             else bottom - rules.mpn_body_gap_mil)
    if graphics:
        top_ref = max([top, *(pin.y_mil for pin in pins if pin.side == "top")])
        font_height = rules.default_font.size_pt * 1000 / 72
        # Very short artwork (e.g. an inductor) can put the Comment and model label too close.
        comment_y = max(top_ref + 60, floor(mpn_y + 2 * font_height) + 1)
        designator_y = max(top_ref + 200, comment_y + 140)
    parameter_locations = {
        "Designator": (left, designator_y),
        "Comment": (left, comment_y),
        "规格型号": (left, mpn_y),
    }
    show_pin_names = symbol.show_pin_names if symbol.show_pin_names is not None else symbol.graphic_template is None
    return ResolvedSymbol(symbol.name, symbol.style, body_width, body_height,
                          pins, parameters, parameter_locations, body_style,
                          part_count=symbol.part_count, parts=tuple(parts),
                          graphic_template=symbol.graphic_template, show_pin_names=show_pin_names,
                          graphics=tuple(graphics))
