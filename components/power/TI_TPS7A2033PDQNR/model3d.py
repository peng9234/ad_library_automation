"""TI DQN0004A, based on package drawing 4215302/E."""

from math import sqrt

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    edge = dims.body_length.nom / 2
    top = dims.body_height.nom
    base = dims.standoff.nom
    thickness = dims.lead_thickness.nom
    half_width = dims.lead_width.nom / 2
    middle = dims.pitch.nom / 2
    body = cq.Solid.makeBox(2 * edge, 2 * edge, top - base, cq.Vector(-edge, -edge, base))
    marker = cq.Solid.makeCylinder(0.040, 0.025, cq.Vector(-0.29, 0.31, top - 0.012))
    body = body.cut(marker)

    contacts = {}
    for number, sx, sy in (("1", -1, 1), ("2", -1, -1), ("3", 1, -1), ("4", 1, 1)):
        length = 0.250 if number == "1" else dims.lead_length.nom
        outer, inner = middle + half_width, middle - half_width
        points = [(edge, inner), (edge, outer), (edge - length, outer),
                  (edge - 0.07, inner)] if number == "1" else [
                      (edge, inner), (edge, outer), (edge - length, outer),
                      (edge - length, outer - 0.05), (edge - 0.07, inner)]
        contacts[number] = (
            cq.Workplane("XY").polyline([(sx*x, sy*y) for x, y in points])
            .close().extrude(thickness).val()
        )

    ep_side = dims.thermal_pad.length.nom / sqrt(2)
    paddle = cq.Workplane("XY").rect(ep_side, ep_side).extrude(thickness).rotate(
        (0, 0, 0), (0, 0, 1), 45
    ).val()
    notch = cq.Solid.makeCylinder(0.04, thickness + 0.02, cq.Vector(-0.17, 0.17, -0.01))
    paddle = paddle.cut(notch)

    model.add(body.cut(*contacts.values(), paddle), name="molded_body")
    for number, contact in contacts.items():
        model.add(contact, name=f"contact_{number}", designator=number)
    model.add(paddle, name="ground_paddle", designator="5", color=(0.65, 0.66, 0.69))
