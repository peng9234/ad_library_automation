"""TPESD7538P DFN3810-9 model, Tech Public package outline, PDF page 4."""

from math import copysign

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    x_size, y_size = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(x_size, y_size)
        .extrude(top - base).edges(">Z").chamfer(0.020).val()
    )

    width, depth, thickness = dims.lead_width.nom, dims.lead_length.nom, dims.lead_thickness.nom
    # A composite PCB land still represents one physical package terminal.
    terminal_pads = {pad.designator: pad for pad in footprint.pads}
    for pad in terminal_pads.values():
        center_y = copysign((y_size - depth) / 2, pad.y_mm)
        corner = cq.Vector(pad.x_mm - width / 2, center_y - depth / 2, 0)
        terminal = cq.Solid.makeBox(width, depth, thickness, corner)
        body = body.cut(terminal)
        model.add(terminal, name=f"NiPdAu edge terminal {pad.designator}", designator=pad.designator,
                  color=(0.81, 0.77, 0.64))

    # The top-view laser dot is just inboard of terminal 1.
    pin_one = terminal_pads["1"]
    dot_depth = 0.012
    dot_position = cq.Vector(pin_one.x_mm, copysign(y_size / 2 - 0.15, pin_one.y_mm), top - dot_depth)
    dot = cq.Solid.makeCylinder(0.055, dot_depth, dot_position)
    model.add(body.cut(dot), name="Epoxy mold", color=(0.11, 0.11, 0.13))
    model.add(dot, name="Flush laser Pin 1 dot", color=(0.42, 0.42, 0.44))
