"""KUU PESD5V0S1BB, flat-lead SOD-523, PDF p. 5."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    base = dims.standoff.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length, width)
        .workplane(offset=height - base).rect(length - 0.12, width - 0.12).loft(ruled=True)
        .edges(">Z").fillet(0.035).val()
    )
    tip = dims.lead_span_x.nom / 2
    lead_width = dims.lead_width.nom
    terminal = cq.Solid.makeBox(dims.lead_length.nom, lead_width, dims.lead_thickness.nom,
                                cq.Vector(tip - dims.lead_length.nom, -lead_width / 2, 0))
    for number, contact in (("1", terminal.mirror("YZ")), ("2", terminal)):
        body = body.cut(contact)
        model.add(contact, name=f"flat terminal {number}", designator=number)
    model.add(body, name="tapered molded case")
