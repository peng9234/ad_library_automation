"""Diodes Incorporated SMA, DS18015 Rev. 19 - 2, PDF page 4."""

from math import sqrt

import cadquery as cq


# The side view shows inside and outside radii but does not dimension the bends.
INSIDE_BEND_RADIUS_MM = 0.06


def _j_lead(tip, foot_length, thickness, entry, shoulder, width):
    inner = INSIDE_BEND_RADIUS_MM
    outer = inner + thickness
    bend_x = tip - outer
    upper_axis_z = shoulder - outer
    heel = tip - foot_length
    diag = sqrt(0.5)
    section = (
        cq.Workplane("XZ").moveTo(heel, 0).lineTo(bend_x, 0)
        .threePointArc((bend_x + outer * diag, outer * (1 - diag)), (tip, outer))
        .lineTo(tip, upper_axis_z)
        .threePointArc((bend_x + outer * diag, upper_axis_z + outer * diag), (bend_x, shoulder))
        .lineTo(entry, shoulder).lineTo(entry, shoulder - thickness).lineTo(bend_x, shoulder - thickness)
        .threePointArc((bend_x + inner * diag, upper_axis_z + inner * diag), (bend_x + inner, upper_axis_z))
        .lineTo(bend_x + inner, outer)
        .threePointArc((bend_x + inner * diag, outer - inner * diag), (bend_x, thickness))
        .lineTo(heel, thickness).close()
    )
    return section.extrude(width / 2, both=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    # The mold drawing shows a relief at each underside corner and opposed
    # draft angles meeting at the lead exit. Unmarked depths and the narrow
    # parting rib are modeled as local appearance details.
    relief_top = max(base + 0.10, dims.lead_thickness.nom + 0.03)
    seam = 0.52 * top
    rib_height = 0.035
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length - 0.34, width - 0.26)
        .workplane(offset=seam - base - rib_height).rect(length, width)
        .workplane(offset=rib_height).rect(length, width)
        .workplane(offset=top - seam).rect(length - 0.32, width - 0.28).loft(ruled=True).val()
    )
    tip = dims.lead_span_x.nom / 2
    for pad in footprint.pads:
        heel = tip - dims.lead_length.nom
        lead = _j_lead(tip, dims.lead_length.nom, dims.lead_thickness.nom,
                       length / 2 - 0.18, seam + dims.lead_thickness.nom / 2, dims.lead_width.nom)
        # Underside shoulder shown immediately inboard of the J-bend.
        relief = cq.Solid.makeBox(tip - heel + 0.08, width + 0.02, relief_top,
                                  (heel - 0.04, -width / 2 - 0.01, 0))
        if pad.x_mm < 0:
            lead, relief = lead.mirror("YZ"), relief.mirror("YZ")
        lead = lead.translate((0, pad.y_mm, 0))
        body = body.cut(lead, relief)
        model.add(lead, name=f"J-bend terminal {pad.designator}", designator=pad.designator)

    band_geometry = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_geometry.size_mm, cq.Vector(*band_geometry.origin_mm))
    model.add(body.cut(band), name="drafted mold with parting rib", color=(0.11, 0.11, 0.13))
    model.add(band, name="flush cathode band", color=(0.91, 0.91, 0.93))
