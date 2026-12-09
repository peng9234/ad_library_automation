"""SG Micro TX00013.002 SOIC-8 with plated gull-wing leads and a ground paddle."""

import cadquery as cq


def _lead(terminal, thickness, root_distance, root_height):
    sign = -1 if terminal.side == "left" else 1
    toe = abs(terminal.x_mm) + terminal.length_mm / 2
    heel = toe - terminal.length_mm
    y = terminal.y_mm - terminal.width_mm / 2
    run = heel - root_distance

    def at(x, z):
        return cq.Vector(sign*x, y, z)

    def bend(z):
        return [at(root_distance, root_height+z), at(root_distance+run*0.44, root_height+z),
                at(heel-run*0.26, z), at(heel, z)]

    lower, upper = bend(0), bend(thickness)
    toe_bottom, toe_top = at(toe, 0), at(toe, thickness)
    wire = cq.Wire.assembleEdges([
        cq.Edge.makeBezier(lower),
        cq.Edge.makeLine(lower[-1], toe_bottom),
        cq.Edge.makeLine(toe_bottom, toe_top),
        cq.Edge.makeLine(toe_top, upper[-1]),
        cq.Edge.makeBezier(list(reversed(upper))),
        cq.Edge.makeLine(upper[0], lower[0]),
    ])
    return cq.Solid.extrudeLinear(wire, [], cq.Vector(0, terminal.width_mm, 0))


def build_model(spec, footprint, model):
    dim = spec.package.dimensions
    body_x, body_y = dim.body_length.nom, dim.body_width.nom
    base, top = dim.standoff.nom, dim.body_height.nom
    thickness = dim.lead_thickness.nom

    mold = (
        cq.Workplane("XY").workplane(offset=base).rect(body_x - 0.17, body_y - 0.17)
        .workplane(offset=0.56 - base).rect(body_x, body_y)
        .workplane(offset=0.23).rect(body_x, body_y)
        .workplane(offset=top - 0.79).rect(body_x - 0.22, body_y - 0.17)
        .loft(ruled=True).val()
    )
    pin1 = (
        cq.Workplane("XY").workplane(offset=top - 0.065)
        .center(-1.31, 1.70).circle(0.16).extrude(0.09).val()
    )
    exposed = dim.thermal_pad
    paddle = (
        cq.Workplane("XY")
        .box(exposed.length.nom, exposed.width.nom, thickness, centered=(True, True, False)).val()
    )
    leads = [(t.designator, _lead(t, thickness, body_x / 2 - 0.23, 0.53))
             for t in footprint.terminals]
    mold = mold.cut(pin1).cut(paddle).cut(*(shape for _, shape in leads))
    model.add(mold, name="SOIC mold with Pin 1 recess")
    model.add(paddle, name="Ground paddle", designator=exposed.designator,
              color=(0.71, 0.67, 0.55))
    for number, shape in leads:
        model.add(shape, name=f"Gull-wing lead {number}", designator=number)
