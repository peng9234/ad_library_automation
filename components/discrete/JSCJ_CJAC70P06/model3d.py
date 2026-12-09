"""JSCJ PDFNWB5x6-8L with molded draft and exposed stamped drain leadframe."""

import cadquery as cq


def rectangle(x, y, width, length, height, z=0):
    return cq.Workplane("XY").workplane(offset=z).center(x, y).rect(width, length).extrude(height)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    h = dims.body_height.nom
    t = dims.lead_thickness.nom
    length, width = dims.body_length.nom, dims.body_width.nom
    toe_y, toe_x = footprint.component_bounds.ymax, footprint.component_bounds.xmax
    # E1 and k establish the length and lower edge of the exposed drain paddle.
    front = -toe_y+dims.lead_length.nom+1.29
    back = front+3.475
    drain = rectangle(0, (front+back)/2, 4.01, back-front, t)
    for x in (-1.905, -0.635, 0.635, 1.905):
        shoulder_y = 2.525  # L1 = 0.500
        outline = [(x-0.31, back-0.05), (x+0.31, back-0.05), (x+0.31, shoulder_y),
                   (x+0.20, shoulder_y+0.19), (x+0.20, toe_y), (x-0.20, toe_y),
                   (x-0.20, shoulder_y+0.19), (x-0.31, shoulder_y)]
        drain = drain.union(cq.Workplane("XY").polyline(outline).close().extrude(t))
    for sign in (-1, 1):
        # Edge tie bars are narrower than their shoulders on the exposed paddle.
        wing = [(sign*x, y) for x, y in [(1.95, -0.33), (2.20, -0.33), (2.27, -0.13),
                                        (toe_x, -0.09), (toe_x, 0.14), (2.28, 0.18),
                                        (2.20, 0.34), (1.95, 0.34)]]
        drain = drain.union(cq.Workplane("XY").polyline(wing).close().extrude(t))
    drain = drain.union(rectangle(0, (front+back)/2, 3.74, back-front-0.18, 0.13, t-0.02))

    mold = (cq.Workplane("XY").rect(length, width)
            .workplane(offset=t).rect(length, width)
            .workplane(offset=h-t).rect(length-0.26, width-0.26).loft(ruled=True))
    index = (cq.Workplane("XY").workplane(offset=h-0.04)
             .center(-1.77, -2.10).circle(0.12).extrude(0.09))
    body = mold.cut(drain).cut(index)
    names = ("Source_1", "Source_2", "Source_3", "Gate_4")
    for pad, name in zip(footprint.pads[:4], names, strict=True):
        x = pad.x_mm
        lead_w = dims.lead_width.nom
        heel = -toe_y + dims.lead_length.nom
        outline = [(x-lead_w/2, -toe_y), (x+lead_w/2, -toe_y),
                   (x+lead_w/2, -toe_y+0.26), (x+0.28, -toe_y+0.36),
                   (x+0.28, heel), (x-0.28, heel), (x-0.28, -toe_y+0.36),
                   (x-lead_w/2, -toe_y+0.26)]
        lead = cq.Workplane("XY").polyline(outline).close().extrude(t)
        model.add(lead, name=name, designator=pad.designator)
        body = body.cut(lead)
    model.add(drain, name="Drain_paddle_and_fingers_5_through_8", designator="5")
    model.add(body, name="Drafted_epoxy_mold")
