"""Formed SOD123 leads and marked mold from DS18004 Rev. 38 - 2, page 4."""

import cadquery as cq


def _gull_wing(dims, shoulder_z):
    """Keep the nominal terminal flat at Z=0 and form the rise into the mold."""
    tip = dims.lead_span_x.nom / 2
    heel = tip - dims.lead_length.nom
    thickness = dims.lead_thickness.nom
    knee = dims.body_length.nom / 2 - 0.065
    root = knee - 0.08
    tangent = (heel - knee) / 3
    profile = (
        cq.Workplane("XZ")
        .moveTo(root, shoulder_z).lineTo(knee, shoulder_z)
        .bezier([(knee + tangent, shoulder_z), (heel - tangent, 0), (heel, 0)], includeCurrent=True)
        .lineTo(tip, 0).lineTo(tip, thickness).lineTo(heel, thickness)
        .bezier([(heel - tangent, thickness), (knee + tangent, shoulder_z + thickness),
                 (knee, shoulder_z + thickness)], includeCurrent=True)
        .lineTo(root, shoulder_z + thickness).close()
    )
    return profile.extrude(dims.lead_width.nom / 2, both=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    mold_height = top - base
    seam = mold_height * 0.43
    bottom_draft = min(0.065, seam * 0.12)
    top_draft = min(0.105, (mold_height - seam) * 0.12)
    body = (
        cq.Workplane("XY", origin=(0, 0, base))
        .rect(length - 2 * bottom_draft, width - 2 * bottom_draft)
        .workplane(offset=seam).rect(length, width)
        .workplane(offset=mold_height - seam).rect(length - 2 * top_draft, width - 2 * top_draft)
        .loft(ruled=True).val()
    )

    positive_lead = _gull_wing(dims, base + seam - dims.lead_thickness.nom / 2)
    for terminal in footprint.terminals:
        lead = positive_lead.mirror("YZ") if terminal.x_mm < 0 else positive_lead
        lead = lead.translate((0, terminal.y_mm, 0))
        body = body.cut(lead)
        model.add(lead, name=f"formed terminal {terminal.designator}", designator=terminal.designator)

    band_spec = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_spec.size_mm, cq.Vector(*band_spec.origin_mm))
    model.add(body.cut(band), name="drafted epoxy mold", color=(0.13, 0.13, 0.15))
    model.add(band, name="flush cathode band", color=(0.91, 0.91, 0.93))
