"""FCQFN-22L, Awinic AW88166 V1.3, PDF page 45."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    top = dims.body_height.nom
    base = dims.standoff.high  # The package drawing gives 0.05 mm maximum.
    body = (
        cq.Workplane("XY", origin=(0, 0, base))
        .box(dims.body_length.nom, dims.body_width.nom, top - base,
             centered=(True, True, False))
        .faces(">Z").edges().chamfer(0.055).val()
    )
    marker = cq.Solid.makeCylinder(0.055, 0.025, cq.Vector(-0.70, 0.95, top - 0.025))
    model.add(body.cut(marker), name="beveled epoxy with A1 dimple", color=(0.115, 0.12, 0.13))
    marker_floor = cq.Solid.makeCylinder(0.049, 0.005, cq.Vector(-0.70, 0.95, top - 0.025))
    model.add(marker_floor, name="laser mark at dimple floor", color=(0.30, 0.31, 0.32))

    for pad in footprint.pads:
        contact = cq.Solid.makeCylinder(dims.lead_width.nom / 2, base,
                                       cq.Vector(pad.x_mm, pad.y_mm, 0))
        model.add(contact, name=f"tin plated FCQFN contact {pad.designator}", designator=pad.designator)
