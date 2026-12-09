"""JKSEMI 1032 rectangular ceramic fuse with hollow plated brass end caps."""

import cadquery as cq


def _box(length, width, height, x, z):
    return cq.Workplane("XY").box(length, width, height).translate((x, 0, z))


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    cap_wall = 0.16
    joint_depth = 0.68
    tube_top = height - cap_wall
    tube_span = length - 2 * (dims.lead_length.nom - joint_depth)
    tube_width = width - 2 * cap_wall
    tube_height = height - 2 * cap_wall
    bore_radius = 0.88

    tube = _box(tube_span, tube_width, tube_height, 0, height / 2).edges("|X").fillet(0.13)
    bore = cq.Solid.makeCylinder(
        bore_radius, tube_span + 0.2, cq.Vector(-tube_span / 2 - 0.1, 0, height / 2), cq.Vector(1, 0, 0)
    )
    marking = (
        cq.Workplane("XY").workplane(offset=tube_top - 0.008)
        .text("30A", 0.83, 0.013, font="Arial", kind="bold", combine=False)
    )
    model.add(tube.val().cut(bore, *marking.vals()), name="Insulating ceramic tube")
    model.add(marking, name="30 A rating print", color=(0.20, 0.18, 0.15))

    for number, terminal in dims.physical_terminals.items():
        sign = 1 if terminal.x_mm > 0 else -1
        cap_length, cap_width = terminal.width_mm, terminal.height_mm
        pocket_length = cap_length - cap_wall + 0.12
        pocket_x = terminal.x_mm - sign * (cap_wall + 0.12) / 2
        cup = _box(cap_length, cap_width, height, terminal.x_mm, height / 2).edges("|Z").fillet(0.12)
        pocket = _box(pocket_length, tube_width, tube_height, pocket_x, height / 2).edges("|X").fillet(0.13)
        model.add(cup.val().cut(pocket.val()), name=f"Gold-plated brass cap {number}", designator=number)

    wire_length = length - 2 * cap_wall
    wire = cq.Solid.makeCylinder(
        0.10, wire_length, cq.Vector(-wire_length / 2, 0, height / 2), cq.Vector(1, 0, 0)
    )
    model.add(wire, name="Silver alloy fuse element", color=(0.76, 0.79, 0.82))
