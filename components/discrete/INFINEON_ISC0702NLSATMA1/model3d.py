"""PG-TDSON-8-46 body and plated leadframe, including the side tie bars."""

import cadquery as cq


def rectangle(x, y, width, length, thickness, z=0):
    return cq.Workplane("XY").workplane(offset=z).center(x, y).rect(width, length).extrude(thickness)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    h, t = dims.body_height.nom, dims.lead_thickness.nom
    length, width = dims.body_length.nom, dims.body_width.nom
    toe = footprint.component_bounds.ymax
    front = toe - 4.155
    heel = toe - 0.55
    core_width = 4.30
    drain = rectangle(0, (front+heel)/2, core_width, heel-front, t)
    lead_centers = (-1.905, -0.635, 0.635, 1.905)
    for x in lead_centers:
        # Slightly wider shank leads into the narrower singulated terminal tip.
        profile = [(x-0.31, heel-0.20), (x+0.31, heel-0.20), (x+0.31, heel-0.02),
                   (x+0.22, heel+0.15), (x+0.20, toe), (x-0.20, toe),
                   (x-0.22, heel+0.15), (x-0.31, heel-0.02)]
        drain = drain.union(cq.Workplane("XY").polyline(profile).close().extrude(t))
    edge = footprint.component_bounds.xmax
    for sign in (-1, 1):
        outline = [(sign*x, y) for x, y in [(2.11, front), (edge, front),
                                            (edge, front+0.25), (2.37, front+0.25),
                                            (2.20, front+0.34), (2.11, front+0.34)]]
        drain = drain.union(cq.Workplane("XY").polyline(outline).close().extrude(t))
    drain = drain.union(rectangle(0, 0.65, 3.77, 3.16, 0.14, t-0.02))

    mold = (cq.Workplane("XY").rect(length, width)
            .workplane(offset=t).rect(length, width)
            .workplane(offset=h-t).rect(length-0.26, width-0.26).loft(ruled=True))
    dimple = (cq.Workplane("XY").workplane(offset=h-0.046)
              .center(-1.82, -2.13).circle(0.16).extrude(0.10))
    body = mold.cut(drain).cut(dimple)
    for pad, name in zip(footprint.pads[:4], ("Source_1", "Source_2", "Source_3", "Gate_4"), strict=True):
        x, w = pad.x_mm, dims.lead_width.nom
        profile = [(x-w/2, -toe), (x+w/2, -toe), (x+w/2, -toe+0.20),
                   (x+0.28, -toe+0.30), (x+0.28, -toe+dims.lead_length.nom),
                   (x-0.28, -toe+dims.lead_length.nom), (x-0.28, -toe+0.30),
                   (x-w/2, -toe+0.20)]
        lead = cq.Workplane("XY").polyline(profile).close().extrude(t)
        model.add(lead, name=name, designator=pad.designator)
        body = body.cut(lead)
    model.add(drain, name="Exposed_drain_paddle_and_fingers_5_through_8", designator="5")
    model.add(body, name="Drafted_epoxy_mold")
