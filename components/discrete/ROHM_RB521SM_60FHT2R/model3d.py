"""ROHM EMD2, 2015.11 Rev.A, PDF page 1."""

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
    draft = (top - seam) * tan(radians(7))
    # Lower parting shoulder and tapered upper epoxy body.
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length - 0.036, width - 0.036)
        .workplane(offset=seam - base).rect(length, width)
        .workplane(offset=top - seam).rect(length - 2 * draft, width - 2 * draft)
        .loft(ruled=True).val()
    )
    for designator, side in (("1", -1), ("2", 1)):
        lead = _terminal(dims.lead_span_x.nom / 2, dims.lead_length.nom,
                         dims.lead_thickness.nom, base, dims.lead_width.nom)
        if side < 0:
            lead = lead.mirror("YZ")
        body = body.cut(lead)
        model.add(lead, name=f"flat formed terminal {designator}", designator=designator)

    band = spec.package.model3d.polarity_band
    stripe = cq.Solid.makeBox(*band.size_mm, cq.Vector(*band.origin_mm))
    # The marking drawing shows two parallel cathode lines.
    x, y, z = band.origin_mm
    second = cq.Solid.makeBox(*band.size_mm, cq.Vector(x + 0.095, y, z))
    model.add(body.cut(stripe, second), name="drafted epoxy mold", color=(0.12, 0.12, 0.14))
    model.add(stripe, name="flush cathode band", color=(0.91, 0.91, 0.93))
    model.add(second, name="second cathode marking line", color=(0.91, 0.91, 0.93))
