"""SMAJ5.0A J-lead model, 11/20/15, PDF page 5."""

from math import sqrt

import cadquery as cq


# The side view shows rounded bends. The radii are not dimensioned.
INSIDE_BEND_RADIUS_MM = 0.06


def _j_lead(tip, foot_length, thickness, entry, top, width):
    """Extrude a constant-thickness strip with tangent quarter-circle bends."""
    inner = INSIDE_BEND_RADIUS_MM
    outer = inner + thickness
    tangent_x = tip - outer
    top_center_z = top - outer
    heel = tip - foot_length
    diagonal = sqrt(0.5)
    profile = (
        cq.Workplane("XZ").moveTo(heel, 0)
        .lineTo(tangent_x, 0)
        .threePointArc((tangent_x + outer * diagonal, outer * (1 - diagonal)), (tip, outer))
        .lineTo(tip, top_center_z)
        .threePointArc((tangent_x + outer * diagonal, top_center_z + outer * diagonal), (tangent_x, top))
        .lineTo(entry, top)
        .lineTo(entry, top - thickness)
        .lineTo(tangent_x, top - thickness)
        .threePointArc((tangent_x + inner * diagonal, top_center_z + inner * diagonal),
                       (tangent_x + inner, top_center_z))
        .lineTo(tangent_x + inner, outer)
        .threePointArc((tangent_x + inner * diagonal, outer - inner * diagonal), (tangent_x, thickness))
        .lineTo(heel, thickness)
        .close()
    )
    return profile.extrude(width / 2, both=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, height = dims.standoff.nom, dims.body_height.nom
    thickness = dims.lead_thickness.nom

    # The maximum mold envelope is at the parting line near the lead entry.
    seam = 0.52 * height
    rib_height = 0.035
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length - 0.34, width - 0.26)
        .workplane(offset=seam - base - rib_height).rect(length, width)
        .workplane(offset=rib_height).rect(length, width)
        .workplane(offset=height - seam).rect(length - 0.32, width - 0.28)
        .loft(ruled=True).val()
    )
    tip = dims.lead_span_x.nom / 2
    foot_length = dims.lead_length.nom
    lead = _j_lead(tip, foot_length, thickness, length / 2 - 0.18,
                   seam + thickness / 2, dims.lead_width.nom)
    # A molded underside rebate clears the flat return at each end.
    relief_height = max(base + 0.10, thickness + 0.03)
    relief = cq.Solid.makeBox(foot_length + 0.08, width + 0.02, relief_height,
                              cq.Vector(tip - foot_length - 0.04, -width / 2 - 0.01, 0))
    for pad in footprint.pads:
        terminal, pocket = (lead.mirror("YZ"), relief.mirror("YZ")) if pad.x_mm < 0 else (lead, relief)
        terminal = terminal.translate((0, pad.y_mm, 0))
        body = body.cut(pocket, terminal)
        model.add(terminal, name=f"Tin-plated J terminal {pad.designator}", designator=pad.designator)

    band_geometry = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_geometry.size_mm, cq.Vector(*band_geometry.origin_mm))
    model.add(body.cut(band), name="Drafted epoxy mold", color=(0.11, 0.11, 0.13))
    model.add(band, name="Flush silver cathode band", color=(0.86, 0.87, 0.89))
