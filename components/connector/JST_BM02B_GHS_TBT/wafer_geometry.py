"""Shared geometry for the Wave 3 SMT wafer models.

All dimensions are in mm. Mechanical drawings control the outline and the
visible features. Unspecified wall sections, bend radii and recess depths are
nominal modeling estimates. Pin and tab seating centers come from resolved
PCB pads.
"""

from dataclasses import dataclass
from typing import Literal

import cadquery as cq


IVORY = (0.93, 0.88, 0.75)
BLACK = (0.12, 0.12, 0.13)
TIN_CONTACT = (0.72, 0.72, 0.66)
GOLD_CONTACT = (0.77, 0.61, 0.28)
TIN_TAB = (0.70, 0.74, 0.77)
CUT = 0.02  # Extend through-cut tools past the surface.


@dataclass(frozen=True)
class WaferProfile:
    entry: Literal["top", "side"]
    key: Literal["gh", "hctl", "sh", "sr", "sur", "pico"]
    molded_depth: float
    standoff: float
    end_wall: float
    front_wall: float
    rear_wall: float
    contact_width: float
    foot_length: float
    foot_thickness: float
    tab_width: float
    tab_length: float
    tab_thickness: float


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, (x0, y0, z0))


def _profile(x, width, points, bends=(), radius=0):
    """Extrude a stamped YZ profile. Round only the bends above the flat foot."""
    wire = cq.Workplane("YZ", origin=(x - width / 2, 0, 0)).polyline(points).close().val()
    if bends:
        bend_points = {points[index] for index in bends}
        vertices = [vertex for vertex in wire.Vertices()
                    if any(abs(vertex.Y - y) < 1e-7 and abs(vertex.Z - z) < 1e-7
                           for y, z in bend_points)]
        wire = wire.fillet2D(radius, vertices)
    return cq.Solid.extrudeLinear(wire, [], (width, 0, 0))


def _vertical_contact(x, y, profile, pin_y, floor, top):
    width, thickness = profile.contact_width, profile.foot_thickness
    heel, toe = y - profile.foot_length / 2, y + profile.foot_length / 2
    left, right = pin_y - width / 2, pin_y + width / 2
    neck = floor - 0.16
    tip = top - 0.36
    bevel = width * 0.17
    points = (
        (heel, 0), (toe, 0), (toe, thickness), (heel + width * 0.28, thickness),
        (right, neck), (right, tip - bevel), (right - bevel, tip),
        (left + bevel, tip), (left, tip - bevel), (left, neck - width * 0.45),
        (heel - width * 0.34, thickness * 0.28), (heel, thickness * 0.13),
    )
    return _profile(x, width, points, bends=(3, 4, 9, 10), radius=width * 0.12)


def _horizontal_contact(x, y, profile, tip, axis_z):
    width, thickness = profile.contact_width, profile.foot_thickness
    heel, toe = y - profile.foot_length / 2, y + profile.foot_length / 2
    root = min(profile.molded_depth + width * 0.55, heel - width * 0.65)
    low, high = axis_z - width / 2, axis_z + width / 2
    bevel = width * 0.18
    points = (
        (heel, 0), (toe, 0), (toe, thickness), (heel + width * 0.30, thickness),
        (root + width * 0.54, low - width * 0.58), (root + width * 0.54, high),
        (tip + bevel, high), (tip, high - bevel), (tip, low + bevel),
        (tip + bevel, low), (root - width * 0.46, low),
        (root - width * 0.46, thickness * 0.89), (heel - width * 0.30, thickness * 0.28),
        (heel, thickness * 0.13),
    )
    return _profile(x, width, points, bends=(3, 4, 5, 10, 11, 12), radius=width * 0.11)


def _tab(pad, y, width, rise, profile):
    """Tin-plated hold-down with a flat foot and an upturned retention lance."""
    thickness = profile.tab_thickness
    toe, heel = y - profile.tab_length / 2, y + profile.tab_length / 2
    bend = min(0.34, profile.tab_length * 0.25)
    shoulder = heel - bend
    points = (
        (toe, 0), (heel, 0), (heel, thickness * 0.45),
        (heel + thickness * 0.28, thickness + bend), (heel + thickness * 0.28, rise),
        (shoulder, rise), (shoulder, thickness + bend),
        (shoulder - bend, thickness), (toe, thickness),
    )
    tab = _profile(pad.x_mm, width, points, bends=(3, 6, 7), radius=thickness * 0.25)
    # Taper the exposed edges at the top of the insertion lance.
    return cq.Workplane(obj=tab).edges(">Z").chamfer(min(width, bend) * 0.10).val()


def _vertical_housing(housing, x0, x1, floor, top, profile):
    depth, wall = profile.molded_depth, profile.front_wall
    back = depth - profile.rear_wall
    key_side = min(0.32, (x1 - x0) * 0.11)
    # The front shoulders key the plug. The narrower strip at rear guides the
    # contact side of the mating plug while leaving the pin tips in free space.
    outline = [
        (x0 + key_side, wall), (x1 - key_side, wall),
        (x1 - key_side, wall + key_side), (x1, wall + key_side),
        (x1, back - key_side), (x1 - key_side, back),
        (x0 + key_side, back), (x0, back - key_side),
        (x0, wall + key_side), (x0 + key_side, wall + key_side),
    ]
    cavity = cq.Workplane("XY", origin=(0, 0, floor)).polyline(outline).close().extrude(top - floor + CUT)
    housing = housing.cut(cavity.val())
    if profile.key in {"gh", "hctl"}:
        # The front wall retains a bridge above the through latch opening.
        half = (x1 - x0) * (0.33 if profile.key == "gh" else 0.21)
        center = (x0 + x1) / 2
        housing = housing.cut(_box(center - half, center + half, -CUT, wall + CUT, top - 1.53, top - 0.42))
    return housing


def _horizontal_housing(housing, x0, x1, floor, ceiling, top, profile, circuits):
    depth = profile.molded_depth
    key = profile.key
    step = min(0.40, (x1 - x0) * 0.13)
    shoulder = min(0.46, (ceiling - floor) * 0.30)
    outline = [
        (x0 + step, floor), (x1 - step, floor),
        (x1, floor + shoulder), (x1, ceiling - shoulder),
        (x1 - step, ceiling), (x0 + step, ceiling),
        (x0, ceiling - shoulder), (x0, floor + shoulder),
    ]
    cavity = (cq.Workplane("XZ", origin=(0, -CUT, 0)).polyline(outline).close()
              .extrude(-(depth - profile.rear_wall + CUT)))
    housing = housing.cut(cavity.val())
    center = (x0 + x1) / 2
    if key == "gh":
        # Central header latch mouth and two narrower polarizing reliefs.
        half = (x1 - x0) * 0.30
        housing = housing.cut(
            _box(center - half, center + half, -CUT, 1.24, ceiling - 0.24, top + CUT),
            _box(x0 + step, x0 + step + 0.27, -CUT, 0.71, ceiling - 0.45, ceiling + 0.15),
            _box(x1 - step - 0.27, x1 - step, -CUT, 0.71, ceiling - 0.45, ceiling + 0.15),
        )
    elif key == "hctl":
        # The HCTL drawing shows a centered key on the two-circuit body.
        offsets = (0,) if circuits == 2 else (-0.23 * (x1 - x0), 0.23 * (x1 - x0))
        housing = housing.cut(*[
            _box(center + offset - 0.27, center + offset + 0.27, -CUT, 1.14, ceiling - 0.17, top + CUT)
            for offset in offsets
        ])
    elif key == "pico":
        # 504050 drawing: two roof windows and elongated keyways at the ends.
        housing = housing.cut(
            *[_box(center + offset - 0.27, center + offset + 0.27, 2.53, 3.40, ceiling - 0.12, top + CUT)
              for offset in (-1.58, 1.58)],
            _box(x0 - 0.28, x0 + 0.16, -CUT, 2.15, ceiling - 0.24, top + CUT),
            _box(x1 - 0.16, x1 + 0.28, -CUT, 2.15, ceiling - 0.24, top + CUT),
        )
    return housing


def build_wafer(spec, footprint, model, profile):
    """Model the wafer with local Y positive from the mating face toward the tails."""
    top = spec.package.dimensions.body_height.nom
    pads = {pad.designator: pad for pad in footprint.pads}
    signals = [pads[pin.designator] for pin in spec.symbol.pins]
    mounts = [pads["MP1"], pads["MP2"]]
    pin1 = pads["1"]
    outline = footprint.component_bounds
    rear_sign = 1 if pin1.y_mm > mounts[0].y_mm else -1
    front_y = outline.ymin if rear_sign > 0 else outline.ymax
    depth = profile.molded_depth

    def place(shape):
        if rear_sign < 0:
            shape = shape.mirror("XZ")
        return shape.translate((0, front_y, 0))

    left, right = footprint.body_bounds.xmin, footprint.body_bounds.xmax
    x0, x1 = left + profile.end_wall, right - profile.end_wall
    standoff = profile.standoff
    housing = (cq.Workplane(obj=_box(left, right, 0, depth, standoff, top))
               .edges("|Z").chamfer(0.08).val())
    if profile.entry == "top":
        floor = standoff + 0.91
        pin_axis = depth - profile.rear_wall - 0.48
        housing = _vertical_housing(housing, x0, x1, floor, top, profile)
    else:
        floor = standoff + max(0.20, top * 0.14)
        ceiling = top - max(0.24, top * 0.17)
        pin_axis = floor + (ceiling - floor) * (0.63 if profile.key == "pico" else 0.51)
        housing = _horizontal_housing(housing, x0, x1, floor, ceiling, top, profile, len(signals))

    contacts, guides = [], []
    for pad in signals:
        y = rear_sign * (pad.y_mm - front_y)
        guide_half = profile.contact_width / 2 + 0.07
        if profile.entry == "top":
            contact = _vertical_contact(pad.x_mm, y, profile, pin_axis, floor, top)
            if profile.key in {"sh", "sr"}:
                guides.append(_box(pad.x_mm - guide_half, pad.x_mm + guide_half,
                                   pin_axis - 0.34, pin_axis + 0.21, floor - 0.12, floor + CUT))
        else:
            tip = max(0.32, depth * 0.19)
            contact = _horizontal_contact(pad.x_mm, y, profile, tip, pin_axis)
            if profile.key in {"sh", "sr", "sur", "pico"}:
                guides.append(_box(pad.x_mm - guide_half, pad.x_mm + guide_half,
                                   profile.front_wall, depth - profile.rear_wall - 0.25,
                                   floor - 0.10, floor + CUT))
        contacts.append(contact)

    tabs, fitting_pockets = [], []
    rise = min(top * 0.58, 1.60)
    for pad in mounts:
        y = rear_sign * (pad.y_mm - front_y)
        room = min(outline.xmax - pad.x_mm, pad.x_mm - outline.xmin) * 2
        width = min(profile.tab_width, room)
        tab = _tab(pad, y, width, rise, profile)
        tabs.append(tab)
        # Open the outside of the pocket while keeping the lance engaged
        # along its inner edge.
        inner = width * 0.20
        pocket_x = (left - CUT, pad.x_mm + inner) if pad.x_mm < 0 else (pad.x_mm - inner, right + CUT)
        fitting_pockets.append(_box(*pocket_x, y - profile.tab_length / 2 - 0.07,
                                    y + profile.tab_length / 2 + 0.15,
                                    standoff - CUT, rise + 0.09))
        model.add(place(tab), name=f"Stamped solder fitting {pad.designator}",
                  color=TIN_TAB, designator=pad.designator)

    # Relieve the lower rear wall between the leads and clear all embedded
    # contacts and hold-downs from the molded housing.
    relief_top = standoff + min(0.30, top * 0.13)
    relief_half = max(abs(pad.x_mm) for pad in signals) + profile.contact_width * 1.10
    housing = housing.cut(
        _box(-relief_half, relief_half, depth - profile.rear_wall * 0.47, depth + CUT,
             standoff - CUT, relief_top),
        *guides,
        *fitting_pockets,
        cq.Compound.makeCompound(contacts + tabs),
    )
    marker_y = depth - profile.rear_wall * 0.51
    marker_radius = min(0.16, profile.rear_wall * 0.32)
    housing = housing.cut(cq.Solid.makeCylinder(marker_radius, 0.09 + CUT,
                                               (pin1.x_mm, marker_y, top - 0.09)))
    model.add(place(housing), name="Keyed shroud", color=BLACK if profile.key == "pico" else IVORY)
    contact_name = "Mating contacts with bent SMT feet"
    model.add(cq.Compound.makeCompound([place(contact) for contact in contacts]),
              name=contact_name, color=TIN_CONTACT,
              designators=tuple(pad.designator for pad in signals))
    if profile.key == "pico":
        # Gold at the mating interface, tin at the SMT feet. Apply the finish
        # to faces of the compound and keep each stamped contact one solid.
        contact_node = model.assembly[contact_name]
        gold = cq.Color(*GOLD_CONTACT)
        mating_base = pin_axis - profile.contact_width / 2
        for face in contact_node.shapes[0].Faces():
            local_y = rear_sign * (face.Center().y - front_y)
            if face.BoundingBox().zmin >= mating_base - 1e-6 and local_y < depth - profile.rear_wall:
                contact_node.addSubshape(face, color=gold)
