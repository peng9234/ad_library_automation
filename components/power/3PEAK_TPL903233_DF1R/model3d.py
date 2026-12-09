"""3PEAK DF1 leadframe, based on DA20240101A3 PDF page 17."""

from math import sqrt

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    edge = dims.body_length.nom / 2
    top = dims.body_height.nom
    base = dims.standoff.nom
    thickness = dims.lead_thickness.nom
    half_width = dims.lead_width.nom / 2
    body = cq.Solid.makeBox(2 * edge, 2 * edge, top - base, cq.Vector(-edge, -edge, base))

    marker = cq.Solid.makeCylinder(0.037, 0.025, cq.Vector(-0.31, 0.34, top - 0.012))
    body = body.cut(marker)

    leads = {}
    for number, sx, sy in (("1", -1, 1), ("2", -1, -1), ("3", 1, -1), ("4", 1, 1)):
        middle = dims.pitch.nom / 2
        outer, inner = middle + half_width, middle - half_width
        length = 0.320 if number == "1" else dims.lead_length.nom
        # b locates the tangential edges. The inside edge is clipped toward the EP.
        points = [(edge, inner + 0.035), (edge, outer - 0.035),
                  (edge - 0.050, outer), (edge - length, outer),
                  (edge - length, outer - 0.080), (edge - 0.075, inner),
                  (edge - 0.050, inner)]
        leads[number] = (
            cq.Workplane("XY").polyline([(sx * x, sy * y) for x, y in points])
            .close().extrude(thickness).val()
        )

    ep_side = dims.thermal_pad.length.nom / sqrt(2)
    paddle = cq.Workplane("XY").rect(ep_side, ep_side).extrude(thickness).rotate(
        (0, 0, 0), (0, 0, 1), 45
    ).val()
    # One of the pin-1 identifiers allowed by the drawing is a semicircular notch.
    notch = cq.Solid.makeCylinder(0.040, thickness + 0.02, cq.Vector(-0.17, 0.17, -0.01))
    paddle = paddle.cut(notch)
    model.add(body.cut(*leads.values(), paddle), name="molded_body")
    for number, lead in leads.items():
        model.add(lead, name=f"contact_{number}", designator=number)
    model.add(paddle, name="ground_paddle", designator="5", color=(0.65, 0.66, 0.69))
