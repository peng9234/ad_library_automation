"""Shikues MSK4005 SOD-523, REV.08, PDF pages 1 and 3."""

from math import radians, tan

import cadquery as cq


def _terminal(toe, seat, gauge, standoff, width):
    # The side elevation shows flat soldering tabs with an inboard bevel.
    heel = toe - seat
    ramp = min(0.045, seat / 4)
    embed = min(0.095, seat * 0.42)
    return (
        cq.Workplane("XZ").polyline([
            (toe, 0), (heel, 0), (heel - ramp, standoff),
            (heel - embed, standoff), (heel - embed, gauge), (toe, gauge),
        ]).close().extrude(width / 2, both=True).val()
    )


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    seam = dims.lead_thickness.nom
    # The page 3 drawing shows draft without an angular callout.
    draft = (top - seam) * tan(radians(6))
    # Lower parting shoulder and tapered upper epoxy body.
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length - 0.036, width - 0.036)
        .workplane(offset=seam - base).rect(length, width)
        .workplane(offset=top - seam).rect(length - 2 * draft, width - 2 * draft)
        .loft(ruled=True).val()
    )
    for pad in footprint.pads:
        lead = _terminal(dims.lead_span_x.nom / 2, dims.lead_length.nom,
                         dims.lead_thickness.nom, base, dims.lead_width.nom)
        if pad.x_mm < 0:
            lead = lead.mirror("YZ")
        body = body.cut(lead)
        model.add(lead, name=f"flat formed terminal {pad.designator}", designator=pad.designator)

    band = spec.package.model3d.polarity_band
    stripe = cq.Solid.makeBox(*band.size_mm, cq.Vector(*band.origin_mm))
    model.add(body.cut(stripe), name="drafted epoxy mold", color=(0.12, 0.12, 0.14))
    model.add(stripe, name="flush cathode band", color=(0.91, 0.91, 0.93))
