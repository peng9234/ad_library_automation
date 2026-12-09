"""ElecSuper SOD-323, Rev-1.5, PDF p. 5. Lead bend radii and mold draft are cosmetic."""

import cadquery as cq


def _formed_terminal(body_edge, tip, foot_length, thickness, root_z, width):
    """Extrude an XZ lead section with a curved transition and flat seating foot."""
    heel = tip - foot_length
    knee = min(body_edge - 0.045, heel - 0.055)
    root = knee - 0.07
    tangent = (heel - knee) / 3
    return (
        cq.Workplane("XZ").moveTo(root, root_z).lineTo(knee, root_z)
        .bezier([(knee + tangent, root_z), (heel - tangent, 0), (heel, 0)], includeCurrent=True)
        .lineTo(tip, 0).lineTo(tip, thickness).lineTo(heel, thickness)
        .bezier([(heel - tangent, thickness), (knee + tangent, root_z + thickness),
                 (knee, root_z + thickness)], includeCurrent=True)
        .lineTo(root, root_z + thickness).close().extrude(width / 2, both=True).val()
    )


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    base = dims.standoff.nom
    seam = (top - base) * 0.45
    draft = min(0.065, seam * 0.16)
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length - draft, width - draft)
        .workplane(offset=seam).rect(length, width)
        .workplane(offset=top - base - seam).rect(length - 2 * draft, width - 2 * draft)
        .loft(ruled=True).val()
    )
    terminal = _formed_terminal(length / 2, dims.lead_span_x.nom / 2, dims.lead_length.nom,
                                dims.lead_thickness.nom, base + seam * 0.72, dims.lead_width.nom)
    for number, contact in (("1", terminal.mirror("YZ")), ("2", terminal)):
        body = body.cut(contact)
        model.add(contact, name=f"formed terminal {number}", designator=number)
    model.add(body, name="drafted molded case")
