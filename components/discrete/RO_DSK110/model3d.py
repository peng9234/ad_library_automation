"""Tapered mold, flat plated contacts, and flush cathode band."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    thickness, toe = dims.lead_thickness.nom, dims.lead_span_x.nom / 2
    corner_bevel = min(width, thickness) / 5
    body = (cq.Workplane("XY").box(length, width, height, centered=(True, True, False))
            .edges(">Z").chamfer(corner_bevel))
    right = (cq.Workplane("XY")
             .box(dims.lead_length.nom, dims.lead_width.nom, thickness, centered=(True, True, False))
             .edges("|Z").fillet(corner_bevel / 2)
             .translate((toe - dims.lead_length.nom / 2, 0, 0)))
    left = right.mirror("YZ")

    band_x, inlay_depth = -0.36 * length, 0.02
    band = (cq.Workplane("XY").workplane(offset=height - inlay_depth)
            .center(band_x, 0).rect(0.08 * length, width - 4 * corner_bevel).extrude(inlay_depth))
    # A shallow circular laser relief centered in the inlay preserves the flat band around it.
    laser = (cq.Workplane("XY").workplane(offset=height - inlay_depth / 2)
             .center(band_x, 0).circle(0.025 * length).extrude(inlay_depth))
    model.add(body.cut(left).cut(right).cut(band), name="Chamfered_epoxy_mold")
    model.add(left, name="Plated_cathode", designator="1")
    model.add(right, name="Plated_anode", designator="2")
    model.add(band.cut(laser), name="Cathode_band", color=(0.82, 0.82, 0.84))
