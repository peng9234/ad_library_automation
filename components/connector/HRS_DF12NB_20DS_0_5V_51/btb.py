"""Molded mating shells, formed terminals and solder fittings for Wave 4 BTB."""

from dataclasses import dataclass
from math import copysign

import cadquery as cq

from .mechanics import BLACK, GOLD, TIN, add_contacts, block, clipped_box, cylinder, gullwing, profile


@dataclass(frozen=True)
class MatingGeometry:
    """Local mechanical details for each connector drawing."""

    socket: bool
    wall: float
    sill: float
    island_width: float
    floor: float
    contact_width: float
    contact_thickness: float
    underside: float
    fitting_width: float
    fitting_foot: float
    corner: float
    end_rail_rise: float = 0


def signal_contact(pad, toe, wall_inner, floor, rim, dimensions):
    """The solder tail turns under the rail and rises into the mating pocket."""
    heel = 2 * abs(pad.y_mm) - toe
    t = dimensions.contact_thickness
    bend_top = min(rim - 0.08, floor + 0.79 * (rim - floor))
    spring_top = bend_top - min(0.04, t * 0.4)
    section = [
        (toe, 0), (toe, t), (heel, t),
        (wall_inner + t * 0.35, floor - t * 0.20),
        (wall_inner + t * 0.35, bend_top - 0.07),
        (wall_inner - 0.06, bend_top),
        (wall_inner - 0.11, spring_top),
        (wall_inner - t * 0.65, bend_top - 0.12),
        (wall_inner - t * 0.65, floor - t * 0.55),
        (heel, 0.02), (heel, 0),
    ]
    return profile(section, dimensions.contact_width, pad.x_mm, copysign(1, pad.y_mm), "Y")


def end_fittings(pads, bounds, body, top, dimensions):
    """Build end tabs or two stamped end shields with two solder feet each."""
    thickness = 0.10
    if len(pads) == 2:
        stamped = []
        for pad in pads:
            toe = bounds.xmax
            heel = 2 * abs(pad.x_mm) - toe
            shoulder = body.xmax - 0.04
            section = gullwing(toe, heel, shoulder, shoulder - 0.36, 0.27, thickness)
            clip = profile(section, dimensions.fitting_width, pad.y_mm, copysign(1, pad.x_mm), "X")
            stamped.append((clip, pad.designator))
        return stamped, []

    shields = []
    rail_top = top - 0.09
    for x in sorted({pad.x_mm for pad in pads}):
        feet = []
        for pad in (pad for pad in pads if pad.x_mm == x):
            radius = abs(pad.y_mm)
            half_foot = min(dimensions.fitting_foot / 2, bounds.ymax - radius)
            toe, heel = radius + half_foot, radius - half_foot
            shoulder = min(heel - 0.09, body.ymax - 0.18)
            section = gullwing(toe, heel, shoulder, 0.05, rail_top - thickness, thickness)
            feet.append(profile(section, dimensions.fitting_width, x, copysign(1, pad.y_mm), "Y"))
        join = block(x, 0, dimensions.fitting_width, 0.22, rail_top - thickness, rail_top)
        shields.append(join.fuse(*feet).clean())
    return [], shields


def build_btb(spec, footprint, model, dimensions):
    package = spec.package
    body, bounds = footprint.body_bounds, footprint.component_bounds
    length, width = body.xmax - body.xmin, body.ymax - body.ymin
    top = package.dimensions.body_height.nom
    base = package.dimensions.standoff.nom or dimensions.underside
    rim = top - dimensions.end_rail_rise
    wall_inner = body.ymax - dimensions.wall
    housing = clipped_box(0, 0, length, width, base, top, dimensions.corner)

    # Leave end stops and long rails around the well. The socket's raised island
    # and pocket floor are integral with the rails.
    cavity_length = length - 2 * dimensions.sill
    cavity = clipped_box(0, 0, cavity_length, 2 * wall_inner, dimensions.floor,
                         top + 0.04, dimensions.corner * 0.72)
    housing = housing.cut(cavity)
    if dimensions.socket:
        island = clipped_box(0, 0, cavity_length - 2 * dimensions.wall, dimensions.island_width,
                             dimensions.floor - 0.025, rim - 0.035, dimensions.corner * 0.65)
        housing = housing.fuse(island)
    if dimensions.end_rail_rise:
        relief = block(0, 0, cavity_length, width + 0.10, rim, top + 0.04)
        housing = housing.cut(relief)

    pin1 = next(pad for pad in footprint.pads if pad.designator == "1")
    sign_x, sign_y = copysign(1, pin1.x_mm), copysign(1, pin1.y_mm)
    mark_x = sign_x * (body.xmax - dimensions.sill / 2)
    mark_y = sign_y * (wall_inner + dimensions.wall / 2)
    radius = min(0.13, dimensions.wall * 0.31, dimensions.sill * 0.23)
    housing = housing.cut(cylinder(mark_x, mark_y, radius, top - 0.07, top + 0.025))

    fitting_ids = {pad for entry in package.land_pattern.pin_mapping_exceptions
                   if entry.kind == "mechanical" for pad in entry.pad_designators}
    signals = [(signal_contact(pad, bounds.ymax, wall_inner, dimensions.floor, rim, dimensions),
                pad.designator) for pad in footprint.pads if pad.designator not in fitting_ids]
    tabs, shields = end_fittings([p for p in footprint.pads if p.designator in fitting_ids],
                                 bounds, body, top, dimensions)
    slots = cq.Compound.makeCompound([shape for shape, _ in signals + tabs] + shields)
    model.add(housing.cut(slots).clean(), name="Molded LCP housing", color=BLACK)
    add_contacts(model, signals, "Gold plated signal contacts", GOLD)
    if tabs:
        add_contacts(model, tabs, "Tin plated solder tabs", TIN)
    for index, shield in enumerate(shields, 1):
        model.add(shield, name=f"One-piece solder shield {index}", color=TIN)
