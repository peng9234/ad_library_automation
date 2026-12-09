"""XINGLIGHT XL-5050RGBC-WS2812B outline, PDF page 11."""

from math import copysign

import cadquery as cq

GOLD = (0.84, 0.65, 0.29)
EMITTERS = (
    ("green", (0.15, 0.71, 0.22)),
    ("red", (0.88, 0.13, 0.14)),
    ("blue", (0.13, 0.32, 0.89)),
)


def _box(sx, sy, height, x, y, z):
    return cq.Solid.makeBox(sx, sy, height, cq.Vector(x - sx / 2, y - sy / 2, z))


def _rim(length, width, zmin, zmax, mark_sign):
    """Extrude the molded perimeter with a clipped index corner."""
    x, y = length / 2, width / 2
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    clips = {mark_sign: 0.15}
    # The documented larger lower-right bevel is the ground-side key.
    clips[(1, -1)] = 0.40
    outline = []
    for index, corner in enumerate(corners):
        signs = tuple(copysign(1, axis) for axis in corner)
        if distance := clips.get(signs):
            for adjacent in (corners[index - 1], corners[(index + 1) % 4]):
                outline.append(tuple(
                    a + copysign(distance, b - a) if a != b else a for a, b in zip(corner, adjacent)
                ))
        else:
            outline.append(corner)
    return (cq.Workplane("XY", origin=(0, 0, zmin)).polyline(outline)
            .close().extrude(zmax - zmin).val())


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    collar_z, seat_z, cup_floor = 0.38, 0.08, 0.43
    carrier = _box(length, width, collar_z - seat_z, 0, 0, seat_z)
    contacts = []
    for pad in footprint.pads:
        # The plated flank continues up from the flat seating contact.
        x_sign = copysign(1, pad.x_mm)
        flank = _box(0.15, 0.82, 0.31 - seat_z,
                     x_sign * (length / 2 - 0.055), pad.y_mm, seat_z)
        foot = _box(dims.lead_length.nom, dims.lead_width.nom, 0.12, pad.x_mm, pad.y_mm, 0)
        contact = foot.fuse(flank).clean()
        contacts.append(contact)
        model.add(contact, name=f"gold wraparound contact {pad.designator}",
                  color=GOLD, designator=pad.designator)
    model.add(carrier.cut(*contacts), name="LED carrier substrate", color=(0.80, 0.81, 0.77))

    first = next(pad for pad in footprint.pads if pad.designator == "1")
    sign = (copysign(1, first.x_mm), copysign(1, first.y_mm))
    rim = _rim(length, width, collar_z, top, sign)
    radius, floor_radius = 2.04, 1.43
    cup = cq.Solid.makeCone(floor_radius, radius, top - cup_floor, cq.Vector(0, 0, cup_floor))
    mark_x, mark_y = sign[0] * 2.14, sign[1] * 2.14
    mark_radius, mark_depth = 0.11, 0.04
    dimple = cq.Solid.makeCylinder(mark_radius, mark_depth, cq.Vector(mark_x, mark_y, top - mark_depth))
    dot = cq.Solid.makeCylinder(0.88 * mark_radius, mark_depth / 4,
                               cq.Vector(mark_x, mark_y, top - mark_depth))
    model.add(rim.cut(cup, dimple, *contacts), name="white molded reflector with tapered optical cup",
              color=(0.92, 0.92, 0.885))
    model.add(dot, name="pin 1 index dot at dimple floor", color=(0.20, 0.21, 0.20))

    # The drawing gives the outside package. Die and bond pad sizes are
    # scaled to the modeled reflector floor.
    attach = cq.Solid.makeCylinder(floor_radius * 0.90, floor_radius * 0.045,
                                  cq.Vector(0, 0, cup_floor))
    die_z = cup_floor + floor_radius * 0.045
    driver = _box(floor_radius * 0.92, floor_radius * 0.47, floor_radius * 0.15,
                  0, floor_radius * 0.39, die_z)
    model.add(attach, name="reflector floor leadframe", color=GOLD)
    model.add(driver, name="LED driver die", color=(0.17, 0.19, 0.22))
    emitters = []
    for index, (name, color) in enumerate(EMITTERS):
        die = _box(floor_radius * 0.26, floor_radius * 0.25, floor_radius * 0.12,
                   floor_radius * 0.43 * (index - 1), -floor_radius * 0.40, die_z)
        emitters.append(die)
        model.add(die, name=f"{name} emitter die", color=color)

    name, tint = "flush clear silicone encapsulant", (0.83, 0.92, 0.96)
    model.add(cup.cut(attach, driver, *emitters), name=name, color=tint)
    # Preserve preview RGB and set the AP214 transparency on the assembly node.
    model.assembly.objects[name].color = cq.Color(*tint, 0.26)
