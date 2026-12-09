"""Closed-position FPC geometry shared by the Wave 2 component scripts.

The resolved footprint supplies the PCB datum, pad centers and nominal envelope.
Component scripts specify the features visible in their mechanical drawings.
Undimensioned spring bends, molding reliefs and the library dimple are modeled
to scale. The resulting geometry is intended for assembled-board clearance.
"""

from dataclasses import dataclass
from math import copysign, cos, pi, sin
from typing import Literal

import cadquery as cq


IVORY = (0.92, 0.88, 0.75)
CHARCOAL = (0.15, 0.15, 0.17)
BROWN = (0.24, 0.15, 0.12)
GOLD = (0.79, 0.59, 0.26)
TIN = (0.69, 0.72, 0.74)


@dataclass(frozen=True)
class RightAngle:
    # Cable-entry side in the PCB coordinate system.
    entry_y: Literal[-1, 1]
    latch: Literal["front", "back"]
    contact: Literal["upper", "lower", "dual"]
    slot_depth: float
    slot_floor: float
    contact_width: float
    latch_depth: float
    slot_height: float = 0.40
    cable_margin: float = 0.50
    housing_end_inset: float = 0.0
    latch_color: tuple[float, float, float] = CHARCOAL
    contact_color: tuple[float, float, float] = GOLD


@dataclass(frozen=True)
class Vertical:
    slot_depth: float
    contact_width: float
    # A zero collar height models a spring-retained, non-ZIF connector.
    collar_height: float = 0.0
    collar_width: float = 2.0
    housing_end_inset: float = 0.0
    contact_color: tuple[float, float, float] = TIN


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def _profile(x0, x1, yz):
    """Extrude a closed YZ cross-section along the row of contacts."""
    return cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(yz).close().extrude(x1 - x0).val()


def _foot_half_width(center, pad_size, lo, hi, fraction):
    # Keep the solderable surface centered even where the land extends beyond
    # the nominal component envelope.
    return min(pad_size * fraction / 2, center - lo, hi - center)


def _stamped_tab(pad, bounds, height):
    hx = _foot_half_width(pad.x_mm, pad.width_mm, bounds.xmin, bounds.xmax, 0.74)
    hy = _foot_half_width(pad.y_mm, pad.height_mm, bounds.ymin, bounds.ymax, 0.72)
    thick = min(0.17, 0.11 * height, hx * 0.75)
    rise = min(1.25, 0.72 * height)
    # The bend climbs at the outboard edge of the seating foot.
    side = copysign(1, pad.x_mm - (bounds.xmin + bounds.xmax) / 2)
    section = [
        (-hx, 0), (hx, 0),
        (hx, rise - thick / 2), (hx - thick, rise),
        (hx - thick, 1.45 * thick), (hx - 1.45 * thick, thick), (-hx, thick),
    ]
    wire = cq.Wire.makePolygon([cq.Vector(pad.x_mm + side * x, pad.y_mm - hy, z)
                                for x, z in section], close=True)
    return cq.Solid.extrudeLinear(wire, [], cq.Vector(0, 2 * hy, 0))


def _horizontal_contact(pad, bounds, height, drawing, mouth_y):
    side = drawing.entry_y
    pad_depth = side * (mouth_y - pad.y_mm)
    half_foot = _foot_half_width(pad.y_mm, pad.height_mm, bounds.ymin, bounds.ymax, 0.58)
    width = min(drawing.contact_width, 0.8 * pad.width_mm)
    thick = min(0.12, 0.105 * height)
    floor, roof = drawing.slot_floor, drawing.slot_floor + drawing.slot_height
    anchor = drawing.slot_depth + 0.18
    toward_anchor = copysign(1, anchor - pad_depth)
    # Re-form the strip above the seating face before routing it under the slot.
    # The complete flat underside is centered on the copper land.
    heel = min(half_foot * 0.74, abs(anchor - pad_depth) * 0.32)
    turn = pad_depth + toward_anchor * heel
    route_top = floor - 0.03
    foot = [
        (pad_depth - half_foot, 0), (pad_depth + half_foot, 0),
        (pad_depth + half_foot, thick), (turn + heel * 0.34, thick),
        (turn + heel * 0.34, route_top), (turn - heel * 0.34, route_top),
        (turn - heel * 0.34, thick), (pad_depth - half_foot, thick),
    ]
    x0, x1 = -width / 2, width / 2

    def strip(points):
        return _profile(x0, x1, [(mouth_y - side * depth, z) for depth, z in points])

    rail_start = min(turn, anchor - 0.08)
    rail_end = max(turn, anchor + 0.08)
    body = strip(foot).fuse(strip([
        (rail_start, route_top - thick), (rail_end, route_top - thick),
        (rail_end, route_top), (rail_start, route_top),
    ]))
    # The resilient contact nose enters the slot from the specified face.
    tip = drawing.slot_depth * 0.42
    if drawing.contact in {"lower", "dual"}:
        body = body.fuse(strip([
            (tip, floor - 0.025), (tip + 0.13, floor + 0.022), (tip + 0.28, floor - 0.02),
            (anchor + 0.08, floor - 0.015), (anchor + 0.08, route_top - 0.05),
            (tip + 0.16, route_top - 0.055),
        ]))
    if drawing.contact in {"upper", "dual"}:
        body = body.fuse(strip([
            (anchor, route_top - 0.05), (anchor + 0.08, route_top - 0.05),
            (anchor + 0.08, roof + 0.075), (tip + 0.14, roof + 0.075),
            (tip, roof + 0.015), (tip + 0.13, roof - 0.024),
            (tip + 0.29, roof + 0.012), (anchor, roof + 0.012),
        ]))
    return body.clean()


def _vertical_contact(pad, bounds, height, drawing):
    cy = (bounds.ymin + bounds.ymax) / 2
    side = copysign(1, pad.y_mm - cy)
    row = abs(pad.y_mm - cy)
    hy = _foot_half_width(pad.y_mm, pad.height_mm, bounds.ymin, bounds.ymax, 0.56)
    width = min(drawing.contact_width, 0.8 * pad.width_mm)
    upper = height - 0.58
    # Formed SMT foot, rising stem and return spring all share one sheet profile.
    section = [
        (row - hy, 0), (row + hy, 0), (row + hy, 0.13),
        (row - 0.17, 0.13), (0.68, 0.25),
        (0.43, upper - 0.18), (0.32, upper), (0.20, upper + 0.03),
        (0.151, upper - 0.10), (0.25, upper - 0.29),
        (0.51, 0.18), (row - hy, 0.11),
    ]
    return _profile(-width / 2, width / 2, [(cy + side * y, z) for y, z in section])


def _with_dimple(housing, latch, bounds, height, pin1, quadrant):
    """Mold a round, blind Pin 1 recess in the flat upper surface."""
    xmin, xmax, ymin, ymax = bounds.xmin, bounds.xmax, bounds.ymin, bounds.ymax
    cy = (ymin + ymax) / 2
    side = -1 if quadrant.startswith("bottom") else 1
    radius = min(0.16, 0.12 * height)
    depth = min(0.11, 0.08 * height)
    x = min(max(pin1.x_mm, xmin + 2 * radius), xmax - 2 * radius)
    for fraction in (0.54, 0.66, 0.40, 0.75, 0.32):
        y = cy + side * fraction * (ymax - ymin) / 2
        ring = [(x + (radius + 0.015) * cos(i * pi / 4),
                 y + (radius + 0.015) * sin(i * pi / 4)) for i in range(8)]
        for index, solid in enumerate((housing, latch)):
            if solid is None:
                continue
            if all(solid.isInside(cq.Vector(a, b, z))
                   for a, b in [(x, y), *ring] for z in (height - 0.001, height - depth)):
                cutter = cq.Solid.makeCylinder(radius, depth + 0.02, cq.Vector(x, y, height - depth))
                return (housing.cut(cutter), latch) if index == 0 else (housing, latch.cut(cutter))
    raise ValueError(f"no flat upper face for the {quadrant} Pin 1 dimple")


def _add_assembly(spec, footprint, model, housing, latch, contacts, pads, tabs, latch_color, contact_color):
    bounds = footprint.body_bounds
    height = spec.package.dimensions.body_height.nom
    pin1 = next(pad for pad in pads if pad.designator == "1")
    signal_group = cq.Compound.makeCompound(contacts)
    # Subtract the separate stamped parts so the seating feet and spring arms
    # occupy real openings in the molding and the closed lock.
    # Leave a narrow pocket that opens onto each molded end, exposing the
    # upright section of the fitting nail. Retain the web above the nail.
    for pad, tab in tabs:
        metal = tab.BoundingBox()
        left = pad.x_mm < (bounds.xmin + bounds.xmax) / 2
        x0 = bounds.xmin - 0.025 if left else metal.xmax - 0.035
        x1 = metal.xmin + 0.035 if left else bounds.xmax + 0.025
        housing = housing.cut(_box(x0, x1, metal.ymin - 0.045, metal.ymax + 0.045,
                                   0.02, metal.zmax + 0.045))
    cutters = [*contacts, *(tab for _, tab in tabs)]
    if latch is not None:
        latch = latch.cut(*cutters)
        housing = housing.cut(latch, *cutters)
    else:
        housing = housing.cut(*cutters)
    housing, latch = _with_dimple(housing, latch, bounds, height, pin1, spec.package.pin1_quadrant)
    if len(housing.Solids()) != 1 or (latch is not None and len(latch.Solids()) != 1):
        raise ValueError("contact openings disconnected a molded part")
    if latch is not None:
        model.add(latch, name="LCP actuator", color=latch_color)
    model.add(housing, name="LCP housing", color=IVORY)
    model.add(signal_group, name="Signal contacts", color=contact_color,
              designators=tuple(pad.designator for pad in pads))
    for pad, tab in tabs:
        model.add(tab, name=f"Tin retention {pad.designator}", color=TIN, designator=pad.designator)


def _split_pads(spec, footprint):
    tab_names = {name for mapping in spec.package.land_pattern.pin_mapping_exceptions
                 if mapping.kind == "mechanical" for name in mapping.pad_designators}
    pads = [pad for pad in footprint.pads if pad.designator not in tab_names]
    tabs = [(pad, _stamped_tab(pad, footprint.component_bounds, spec.package.dimensions.body_height.nom))
            for pad in footprint.pads if pad.designator in tab_names]
    return pads, tabs


def build_right_angle(spec, footprint, model, drawing):
    bounds = footprint.body_bounds
    height = spec.package.dimensions.body_height.nom
    pads, tabs = _split_pads(spec, footprint)
    entry = drawing.entry_y
    mouth = bounds.ymin if entry < 0 else bounds.ymax
    depth = bounds.ymax - bounds.ymin
    xmin, xmax = bounds.xmin, bounds.xmax
    slot0 = min(pad.x_mm for pad in pads) - drawing.cable_margin
    slot1 = max(pad.x_mm for pad in pads) + drawing.cable_margin
    slot_floor, slot_roof = drawing.slot_floor, drawing.slot_floor + drawing.slot_height

    def section(x0, x1, points):
        return _profile(x0, x1, [(mouth - entry * u, z) for u, z in points])

    bevel = min(0.14, height * 0.11)
    base = min(0.15, height * 0.10)
    inset = drawing.housing_end_inset
    housing = section(xmin + inset, xmax - inset, [
        (0, base + bevel), (bevel, base), (depth - bevel, base), (depth, base + bevel),
        (depth, height - bevel), (depth - bevel, height), (bevel, height), (0, height - bevel),
    ])
    # The taper is in the actual void, so both lips guide an inserted stiffener.
    channel = section(slot0, slot1, [
        (-0.05, slot_floor - bevel * 0.65), (0, slot_floor - bevel * 0.65),
        (bevel * 1.6, slot_floor), (drawing.slot_depth, slot_floor),
        (drawing.slot_depth, slot_roof), (bevel * 1.6, slot_roof),
        (0, slot_roof + bevel * 0.65), (-0.05, slot_roof + bevel * 0.65),
    ])
    # Recess the underside under the contact rows, leaving the end cheeks intact.
    rear_row = []
    for at_mouth in (True, False):
        row_depths = [entry * (mouth - pad.y_mm) for pad in pads
                      if (entry * (mouth - pad.y_mm) < depth / 2) == at_mouth]
        if not at_mouth:
            rear_row = row_depths
        if row_depths:
            start = -0.03 if at_mouth else min(row_depths) - 0.13
            end = max(row_depths) + 0.13 if at_mouth else depth + 0.03
            housing = housing.cut(section(slot0 + 0.1, slot1 - 0.1, [
                (start, 0), (end, 0), (end, slot_floor - 0.09), (start, slot_floor - 0.09),
            ]))
    housing = housing.cut(channel)

    reach = drawing.latch_depth
    flip_is_front = drawing.latch == "front"
    flap_base = height - max(0.23, 0.27 * height)

    def latch_section(x0, x1, points):
        return section(x0, x1, [(u if flip_is_front else depth-u, z) for u, z in points])

    latch_end_gap = 0.0 if inset else min(0.23, (slot0 - xmin) * 0.24)
    latch = latch_section(xmin + latch_end_gap, xmax - latch_end_gap, [
        (0, flap_base + bevel * 0.48), (bevel, flap_base),
        (reach * 0.69, flap_base), (reach * 0.79, flap_base - 0.065),
        (reach, flap_base + 0.015), (reach, height - bevel * 0.80),
        (reach - bevel, height), (bevel, height), (0, height - bevel),
    ])
    # Molded hinge knuckles at the latch ends.
    knuckle = min(0.31, (slot0 - xmin) * 0.42)
    for x0, x1 in ((xmin + latch_end_gap, xmin + latch_end_gap + knuckle),
                   (xmax - latch_end_gap - knuckle, xmax - latch_end_gap)):
        latch = latch.fuse(latch_section(x0, x1, [
            (reach * 0.52, flap_base + 0.045), (reach * 0.52, flap_base - 0.11),
            (reach * 0.72, flap_base - 0.16), (reach * 0.93, flap_base - 0.115),
            (reach, flap_base + 0.045),
        ]))
    # A tool-release channel along the hinge side breaks the top molding at
    # the parting line. End posts still retain the molded knuckles.
    housing = housing.cut(latch_section(slot0, slot1, [
        (reach - bevel, height + 0.02), (reach + 0.075, height + 0.02),
        (reach + 0.04, height - 0.085), (reach - bevel / 2, height - 0.085),
    ]))
    if rear_row:
        # The inner rear wall is set back from the side cheeks to show the
        # gull-wing feet within the Spec's closed envelope.
        setback = min(0.55, depth - min(rear_row) + 0.045)
        if not flip_is_front:
            setback = min(setback, reach * 0.47)
        tail_relief = section(slot0 + 0.12, slot1 - 0.12, [
            (depth - setback, 0), (depth + 0.02, 0), (depth + 0.02, height + 0.02),
            (depth - setback * 0.78, height + 0.02),
        ])
        housing = housing.cut(tail_relief)
        latch = latch.cut(tail_relief)
    latch = latch.cut(channel).clean()
    profiles = {}
    contacts = []
    for pad in pads:
        row = (pad.y_mm, pad.width_mm, pad.height_mm)
        if row not in profiles:
            profiles[row] = _horizontal_contact(pad, bounds, height, drawing, mouth)
        contacts.append(profiles[row].translate(cq.Vector(pad.x_mm, 0, 0)))
    _add_assembly(spec, footprint, model, housing, latch, contacts, pads, tabs,
                  drawing.latch_color, drawing.contact_color)


def build_vertical(spec, footprint, model, drawing):
    bounds = footprint.body_bounds
    height = spec.package.dimensions.body_height.nom
    pads, tabs = _split_pads(spec, footprint)
    xmin, xmax = bounds.xmin, bounds.xmax
    ymin, ymax = bounds.ymin, bounds.ymax
    cy = (ymin + ymax) / 2
    collar_z = height - drawing.collar_height
    inset = drawing.housing_end_inset
    housing = _profile(xmin + inset, xmax - inset, [
        (ymin + 0.14, 0.15), (ymax - 0.14, 0.15), (ymax, 0.33), (ymax, 0.55),
        (ymax - 0.34, 0.70), (ymax - 0.34, height - 0.49),
        (ymax, height - 0.33), (ymax, height - 0.10), (ymax - 0.10, height),
        (ymin + 0.10, height), (ymin, height - 0.10), (ymin, height - 0.33),
        (ymin + 0.34, height - 0.49), (ymin + 0.34, 0.70), (ymin, 0.55), (ymin, 0.33),
    ])
    half = 0.215
    slot = _profile(min(pad.x_mm for pad in pads) - 0.50, max(pad.x_mm for pad in pads) + 0.50, [
        (cy - half - 0.15, height + 0.05), (cy + half + 0.15, height + 0.05),
        (cy + half + 0.15, height), (cy + half, height - 0.22),
        (cy + half, height - drawing.slot_depth), (cy - half, height - drawing.slot_depth),
        (cy - half, height - 0.22), (cy - half - 0.15, height),
    ])
    housing = housing.cut(slot)
    collar = None
    if drawing.collar_height:
        # Guide walls on both sides of the slot and broader shoulders at the ends.
        w = drawing.collar_width / 2
        collar = _profile(xmin, xmax, [
            (cy - w, collar_z + 0.19), (cy - w + 0.16, collar_z),
            (cy + w - 0.16, collar_z), (cy + w, collar_z + 0.19),
            (cy + w, height - 0.15), (cy + w - 0.12, height),
            (cy - w + 0.12, height), (cy - w, height - 0.15),
        ]).cut(slot)
        # The two upper guides are a closed collar, with connecting webs at both ends.
        top_clearance = _box(xmin + inset - 0.015, xmax - inset + 0.015, cy-w-0.025, cy+w+0.025,
                             collar_z - 0.04, height + 0.02)
        housing = housing.cut(top_clearance)
        for x0, x1 in ((xmin + 0.10, xmin + 0.40), (xmax - 0.40, xmax - 0.10)):
            relief = _box(x0, x1, cy - w - 0.02, cy - w + 0.07, collar_z + 0.34, height - 0.26)
            collar = collar.cut(relief)
    profiles = {}
    contacts = []
    for pad in pads:
        row = (pad.y_mm, pad.width_mm, pad.height_mm)
        if row not in profiles:
            profiles[row] = _vertical_contact(pad, bounds, height, drawing)
        contacts.append(profiles[row].translate(cq.Vector(pad.x_mm, 0, 0)))
    _add_assembly(spec, footprint, model, housing, collar, contacts, pads, tabs,
                  CHARCOAL, drawing.contact_color)
