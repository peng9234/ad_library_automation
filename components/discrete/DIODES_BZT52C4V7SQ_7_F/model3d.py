"""Diodes BZT52C4V7SQ-7-F, DS30093 Rev. 20 - 2, PDF page 4."""

import cadquery as cq


def _gull_wing(body_edge, tip, foot_length, thickness, root_z, width):
    """Extrude the formed lead from its XZ section, keeping the flat at Z=0."""
    heel = tip - foot_length
    knee = body_edge - 0.065
    root = knee - 0.08
    tangent = (heel - knee) / 3
    profile = (
        cq.Workplane("XZ")
        .moveTo(root, root_z).lineTo(knee, root_z)
        .bezier([(knee + tangent, root_z), (heel - tangent, 0), (heel, 0)], includeCurrent=True)
        .lineTo(tip, 0).lineTo(tip, thickness).lineTo(heel, thickness)
        .bezier([(heel - tangent, thickness), (knee + tangent, root_z + thickness),
                 (knee, root_z + thickness)], includeCurrent=True)
        .lineTo(root, root_z + thickness).close()
    )
    return profile.extrude(width / 2, both=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    mold_height = top - base
    # The package side view shows draft above and below the mold parting line.
    # This small bevel and the unstated bend and root details are CAD appearance choices.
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
    for pad in footprint.pads:
        outward = -1 if pad.x_mm < 0 else 1
        tip = abs(pad.x_mm) + dims.lead_length.nom / 2
        lead = _gull_wing(length / 2, tip, dims.lead_length.nom, dims.lead_thickness.nom,
                          base + seam - dims.lead_thickness.nom / 2, dims.lead_width.nom)
        if outward < 0:
            lead = lead.mirror("YZ")
        lead = lead.translate((0, pad.y_mm, 0))
        body = body.cut(lead)
        model.add(lead, name=f"formed terminal {pad.designator}", designator=pad.designator)

    band_geometry = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_geometry.size_mm, cq.Vector(*band_geometry.origin_mm))
    model.add(body.cut(band), name="drafted epoxy mold", color=(0.13, 0.13, 0.15))
    model.add(band, name="flush cathode band", color=(0.91, 0.91, 0.93))
