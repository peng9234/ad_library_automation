"""SMF200CA SOD-123FL model, Jingdao 2020.10, PDF page 4."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    height = dims.body_height.nom
    body = (
        cq.Workplane("XY").rect(length, width).extrude(height, taper=7)
        .edges(">Z").chamfer(0.025).val()
    )
    tip = dims.lead_span_x.nom / 2
    foot_length, lead_width = dims.lead_length.nom, dims.lead_width.nom
    # The vendor outline shows planar leads flush with the mold underside.
    terminal = cq.Solid.makeBox(foot_length, lead_width, dims.lead_thickness.nom,
                                 cq.Vector(tip - foot_length, -lead_width / 2, 0))
    for pad in footprint.pads:
        lead = terminal.mirror("YZ") if pad.x_mm < 0 else terminal
        lead = lead.translate((0, pad.y_mm, 0))
        body = body.cut(lead)
        model.add(lead, name=f"Metal flat terminal {pad.designator}", designator=pad.designator)
    model.add(body, name="Drafted epoxy mold", color=(0.11, 0.11, 0.13))
