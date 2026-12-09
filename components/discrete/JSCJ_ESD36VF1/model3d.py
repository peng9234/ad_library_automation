"""WBFBP-02C with the asymmetric underside leadframe shown on PDF pages 1 and 5."""

import cadquery as cq


def contact(x_center, length, width, bottom, height, edge_radius):
    return (
        cq.Workplane("XY", origin=(x_center, 0, bottom))
        .rect(length, width)
        .extrude(height)
        .edges("|Z").fillet(edge_radius)
        .val()
    )


def build_model(spec, footprint, model):
    dimensions = spec.package.dimensions
    x = dimensions.body_length.nom
    y = dimensions.body_width.nom
    top = dimensions.body_height.nom
    base = dimensions.standoff.nom
    body = cq.Solid.makeBox(x, y, top - base, cq.Vector(-x / 2, -y / 2, base))

    # L and L2 include the L1 and L3 edge setbacks in the bottom-view drawing.
    k_setback, a_setback = 0.030, 0.040
    k_extent, a_extent = dimensions.lead_length.nom, 0.420
    cathode = contact(-x / 2 + (k_extent + k_setback) / 2,
                      k_extent - k_setback, dimensions.lead_width.nom, 0, base, 0.040)
    anode = contact(x / 2 - (a_extent + a_setback) / 2,
                    a_extent - a_setback, 0.320, 0, base, 0.045)
    # The anode's D1/E1 shoulder surrounds its smaller board-contact area.
    shoulder_length, shoulder_width = 0.470, 0.420
    shoulder = contact((x - shoulder_length) / 2, shoulder_length,
                       shoulder_width, base, base / 2, 0.060)
    anode = anode.fuse(shoulder)

    marker = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*marker.size_mm, cq.Vector(*marker.origin_mm))
    model.add(body.cut(shoulder, band), name="molded_body")
    model.add(cathode, name="cathode", designator="1")
    model.add(anode, name="anode", designator="2")
    model.add(band, name="cathode_mark", color=(0.83, 0.83, 0.80))
