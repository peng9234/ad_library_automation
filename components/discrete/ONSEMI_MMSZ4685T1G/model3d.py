"""SOD-123 mold and formed leads, onsemi case 425-04 issue G."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    thickness, lead_width = dims.lead_thickness.nom, dims.lead_width.nom
    toe = dims.lead_span_x.nom / 2
    heel = toe - dims.lead_length.nom
    z0 = dims.standoff.nom
    bevel = 0.07
    body = (cq.Workplane("XY").workplane(offset=z0)
            .box(length, width, height-z0, centered=(True, True, False))
            .edges(">Z").chamfer(bevel))

    # Side section of the formed lead. The cubic bend is tangent to the flat foot.
    root, shoulder, rise = length/2 - 0.22, length/2 - 0.09, 0.31
    right = (cq.Workplane("XZ", origin=(0, lead_width / 2, 0))
             .moveTo(root, rise).lineTo(shoulder, rise)
             .bezier([(shoulder+0.18, rise), (heel-0.12, 0), (heel, 0)], includeCurrent=True)
             .lineTo(toe, 0).lineTo(toe, thickness).lineTo(heel, thickness)
             .bezier([(heel-0.12, thickness), (shoulder+0.18, rise+thickness),
                      (shoulder, rise+thickness)], includeCurrent=True)
             .lineTo(root, rise+thickness).close().extrude(lead_width))
    left = right.mirror("YZ")

    band_x, inlay_depth = -0.34 * length, 0.02
    band = (cq.Workplane("XY").workplane(offset=height - inlay_depth)
            .center(band_x, 0).rect(0.09 * length, width - 4 * bevel).extrude(inlay_depth))
    laser = (cq.Workplane("XY").workplane(offset=height - inlay_depth / 2)
             .center(band_x, 0).circle(0.025 * length).extrude(inlay_depth))
    model.add(body.cut(left).cut(right).cut(band), name="Chamfered_epoxy_mold")
    model.add(left, name="Formed_cathode_lead", designator="1")
    model.add(right, name="Formed_anode_lead", designator="2")
    model.add(band.cut(laser), name="Cathode_band", color=(0.82, 0.82, 0.84))
