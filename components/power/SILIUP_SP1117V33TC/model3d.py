"""Siliup SOT-223 outline, with three gull-wing leads and the opposing VOUT tab."""

import cadquery as cq


def _gull_wing(sign, lateral_center, width, toe, seating_length, root, root_height, thickness):
    y = lateral_center - width / 2
    heel = toe - seating_length

    def at(distance, z):
        return cq.Vector(sign * distance, y, z)

    def bend(z_offset):
        run = heel - root
        return [
            at(root, root_height + z_offset),
            at(root + run * 0.59, root_height + z_offset),
            at(heel - run * 0.35, z_offset),
            at(heel, z_offset),
        ]

    lower, upper = bend(0), bend(thickness)
    toe_bottom, toe_top = at(toe, 0), at(toe, thickness)
    profile = cq.Wire.assembleEdges([
        cq.Edge.makeBezier(lower),
        cq.Edge.makeLine(lower[-1], toe_bottom),
        cq.Edge.makeLine(toe_bottom, toe_top),
        cq.Edge.makeLine(toe_top, upper[-1]),
        cq.Edge.makeBezier(list(reversed(upper))),
        cq.Edge.makeLine(upper[0], lower[0]),
    ])
    return cq.Solid.extrudeLinear(profile, [], cq.Vector(0, width, 0))


def build_model(spec, footprint, model):
    dimensions = spec.package.dimensions
    body_x, body_y = dimensions.body_length.nom, dimensions.body_width.nom
    base, top = dimensions.standoff.nom, dimensions.body_height.nom
    toe = dimensions.lead_span_x.nom / 2
    root = body_x / 2 - 0.28
    root_height = 0.46
    thickness = dimensions.lead_thickness.nom
    seating_length = dimensions.lead_length.nom
    lead_width = dimensions.lead_width.nom

    # The four plated contacts enter a tapered mold with a defined parting band.
    mold = (
        cq.Workplane("XY").workplane(offset=base).rect(body_x - 0.21, body_y - 0.18)
        .workplane(offset=0.54 - base).rect(body_x, body_y)
        .workplane(offset=0.23).rect(body_x, body_y)
        .workplane(offset=top - 0.77).rect(body_x - 0.19, body_y - 0.15)
        .loft(ruled=True).val()
    )
    # Small model orientation mark over terminal 1, flush with the package top.
    marker = (
        cq.Workplane("XY").workplane(offset=top - 0.045)
        .center(-1.14, 2.23).circle(0.17).extrude(0.07).val()
    )
    # D1 = 3.00 mm nominal on the page 7 drawing.
    tab = _gull_wing(1, 0, 3.00, toe, seating_length, root, root_height, thickness)
    leads = [
        (p.designator, _gull_wing(-1, p.y_mm, lead_width, toe, seating_length,
                                 root, root_height, thickness))
        for p in footprint.pads if p.x_mm < 0
    ]
    mold = mold.cut(marker).cut(tab).cut(*(shape for _, shape in leads))
    model.add(mold, name="Tapered SOT223 mold")
    model.add(tab, name="Exposed VOUT tab", designator="2", color=(0.71, 0.67, 0.55))
    for number, shape in leads:
        model.add(shape, name=f"Gull wing terminal {number}", designator=number)
