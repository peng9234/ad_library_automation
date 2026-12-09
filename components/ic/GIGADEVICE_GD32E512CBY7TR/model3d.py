"""GigaDevice FCCSP49, Revision 1.3, Figure 5-15 and Table 5-8."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    bounds = footprint.body_bounds
    board_plane = spec.package.mounting_plane_z_mm
    substrate_bottom = board_plane + dims.standoff.nom
    # The package drawing calls the substrate thickness c.
    substrate_thickness = dims.lead_thickness.nom
    mold_bottom = substrate_bottom + substrate_thickness
    top = board_plane + dims.body_height.nom
    length = dims.body_length.nom
    width = dims.body_width.nom

    substrate = cq.Solid.makeBox(length, width, substrate_thickness,
                                 cq.Vector(bounds.xmin, bounds.ymin, substrate_bottom))
    model.add(substrate, name="substrate", color=(0.15, 0.30, 0.19))

    a1 = next(pad for pad in footprint.pads if pad.designator == "A1")
    index_depth = 0.012
    index = cq.Solid.makeCylinder(0.10, index_depth, cq.Vector(a1.x_mm, a1.y_mm, top - index_depth))
    mold = cq.Solid.makeBox(length, width, top - mold_bottom,
                            cq.Vector(bounds.xmin, bounds.ymin, mold_bottom))
    model.add(mold.cut(index), name="mold_compound")
    model.add(index, name="A1_index", color=(0.78, 0.78, 0.72))

    radius = dims.lead_width.nom / 2
    # Clip the sphere to the substrate interface and make a 5 um seating flat.
    # The flat represents the collapsed solder contact on the board plane.
    sphere = cq.Solid.makeSphere(radius, cq.Vector(0, 0, radius - 0.005),
                                angleDegrees1=-90, angleDegrees2=90)
    clip = cq.Solid.makeBox(4 * radius, 4 * radius, dims.standoff.nom,
                            cq.Vector(-2 * radius, -2 * radius, 0))
    ball = sphere.intersect(clip)
    for pad in footprint.pads:
        contact = ball.translate(cq.Vector(pad.x_mm, pad.y_mm, board_plane))
        model.add(contact, name=f"ball_{pad.designator}", designator=pad.designator)
