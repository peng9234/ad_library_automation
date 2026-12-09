"""Vishay SOD-123 from document 86342, Rev. 1.1, pages 1 and 5."""

import cadquery as cq


def _gull_wing(edge, tip, foot_length, thickness, root_z, width):
    """Extrude a formed lead with a flat seating foot and tangent bends."""
    heel = tip - foot_length
    knee = edge - 0.04
    root = knee - 0.08
    tangent = (heel - knee) / 3
    section = (
        cq.Workplane("XZ")
        .moveTo(root, root_z).lineTo(knee, root_z)
        .bezier([(knee + tangent, root_z), (heel - tangent, 0), (heel, 0)], includeCurrent=True)
        .lineTo(tip, 0).lineTo(tip, thickness).lineTo(heel, thickness)
        .bezier([(heel - tangent, thickness), (knee + tangent, root_z + thickness),
                 (knee, root_z + thickness)], includeCurrent=True)
        .lineTo(root, root_z + thickness).close()
    )
    return section.extrude(width / 2, both=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    height = top - base
    # The side view shows the mold parting line above mid-height and a draft below it.
    seam = height * 0.65
    bottom_draft, top_bevel = 0.06, 0.08
    body = (
        cq.Workplane("XY", origin=(0, 0, base))
        .rect(length - 2 * bottom_draft, width - 2 * bottom_draft)
        .workplane(offset=seam).rect(length, width)
        .workplane(offset=height - seam).rect(length - 2 * top_bevel, width - 2 * top_bevel)
        .loft(ruled=True).val()
    )

    tip = dims.lead_span_x.nom / 2
    thickness = dims.lead_thickness.nom
    lead = _gull_wing(length / 2, tip, dims.lead_length.nom, thickness,
                      base + seam - thickness, dims.lead_width.nom)
    for pad in footprint.pads:
        terminal = lead.mirror("YZ") if pad.x_mm < 0 else lead
        terminal = terminal.translate((0, pad.y_mm, 0))
        body = body.cut(terminal)
        model.add(terminal, name=f"formed terminal {pad.designator}", designator=pad.designator)

    band_geometry = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_geometry.size_mm, cq.Vector(*band_geometry.origin_mm))
    model.add(body.cut(band), name="beveled epoxy mold")
    model.add(band, name="flush pin 2 cathode band", color=(0.90, 0.90, 0.92))
