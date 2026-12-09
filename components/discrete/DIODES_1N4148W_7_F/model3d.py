"""SOD-123, Diodes DS30086 Rev. 31-2, PDF pages 1 and 4."""

import cadquery as cq


def _formed_lead(edge, tip, length, width, thickness, root_z):
    """Extrude a ribbon with tangent bends and a flat seating foot."""
    heel = tip - length
    knee = edge + 0.01
    tangent = (heel - knee) / 3
    section = (
        cq.Workplane("XZ")
        .moveTo(edge - 0.10, root_z).lineTo(knee, root_z)
        .bezier([(knee + tangent, root_z), (heel - tangent, 0), (heel, 0)],
                includeCurrent=True)
        .lineTo(tip, 0).lineTo(tip, thickness).lineTo(heel, thickness)
        .bezier([(heel - tangent, thickness), (knee + tangent, root_z + thickness),
                 (knee, root_z + thickness)], includeCurrent=True)
        .lineTo(edge - 0.10, root_z + thickness).close()
    )
    return section.extrude(width / 2, both=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base))
        .box(length, width, top - base, centered=(True, True, False))
        .faces(">Z").edges().chamfer(0.09)
        .faces("<Z").edges().chamfer(0.05).val()
    )

    terminal = _formed_lead(
        length / 2, dims.lead_span_x.nom / 2, dims.lead_length.high,
        dims.lead_width.nom, dims.lead_thickness.nom, 0.49,
    )
    for pad in footprint.pads:
        lead = terminal.mirror("YZ") if pad.x_mm < 0 else terminal
        body = body.cut(lead)
        model.add(lead, name=f"tin plated terminal {pad.designator}", designator=pad.designator)

    band_spec = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_spec.size_mm, cq.Vector(*band_spec.origin_mm))
    model.add(body.cut(band), name="beveled charcoal epoxy", color=(0.12, 0.12, 0.13))
    model.add(band, name="flush silver cathode band", color=(0.90, 0.90, 0.92))
