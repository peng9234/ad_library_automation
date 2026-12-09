"""X2QFN-14, TI RUC0014A package outline 4220584/A (PDF page 96)."""

from math import copysign

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    x, y = dims.body_length.nom / 2, dims.body_width.nom / 2
    base, top = dims.standoff.nom, dims.body_height.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base))
        .polyline([(-x, -y), (x, -y), (x, y), (-x + 0.10, y), (-x, y - 0.10)])
        .close().extrude(top - base)
        .faces(">Z").edges().chamfer(0.04).val()
    )
    marker = cq.Solid.makeCylinder(0.055, 0.024, cq.Vector(-0.65, 0.65, top - 0.024))
    body = body.cut(marker)
    marker_floor = cq.Solid.makeCylinder(0.049, 0.004, cq.Vector(-0.65, 0.65, top - 0.024))
    model.add(marker_floor, name="laser mark at dimple floor", color=(0.30, 0.31, 0.32))

    # Mechanical leads are shorter than the recommended copper lands and
    # are flush with the mold edge in both rows.
    length, width = dims.lead_length.low, dims.lead_width.nom
    for pad in footprint.pads:
        on_x_edge = pad.width_mm > pad.height_mm
        if on_x_edge:
            px, py = copysign(x - length / 2, pad.x_mm), pad.y_mm
            sx, sy = length, width
        else:
            px, py = pad.x_mm, copysign(y - length / 2, pad.y_mm)
            sx, sy = width, length
        terminal = cq.Solid.makeBox(sx, sy, dims.lead_thickness.nom,
                                    cq.Vector(px - sx / 2, py - sy / 2, 0))
        body = body.cut(terminal)
        model.add(terminal, name=f"tin plated X2QFN contact {pad.designator}", designator=pad.designator)
    model.add(body, name="beveled epoxy with pin 1 dimple", color=(0.115, 0.12, 0.13))
