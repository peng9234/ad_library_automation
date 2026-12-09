"""Build the option-2 QFN24 with rounded terminal heels and a keyed exposed pad."""

import cadquery as cq


def build_model(spec, footprint, model):
    dimensions = spec.package.dimensions
    half_body = dimensions.body_length.nom / 2
    height = dimensions.body_height.nom
    standoff = dimensions.standoff.nom
    thickness = dimensions.lead_thickness.nom
    heel = half_body - dimensions.lead_length.nom
    radius = dimensions.lead_width.nom / 2

    body = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        2 * half_body, dimensions.body_width.nom, height - standoff, centered=(True, True, False)
    )
    dot = cq.Workplane("XY", origin=(-1.35, 1.35, height - 0.05)).circle(0.14).extrude(0.1)
    body = body.cut(dot)

    terminal = (
        cq.Workplane("XY")
        .moveTo(half_body, -radius)
        .lineTo(heel + radius, -radius)
        .threePointArc((heel, 0), (heel + radius, radius))
        .lineTo(half_body, radius)
        .close()
        .extrude(thickness)
    )
    perimeter = [pad for pad in footprint.pads if pad.designator != dimensions.thermal_pad.designator]
    for pad in perimeter:
        if abs(pad.x_mm) > abs(pad.y_mm):
            rotation = 0 if pad.x_mm > 0 else 180
            centerline = (0, pad.y_mm, 0)
        else:
            rotation = 90 if pad.y_mm > 0 else -90
            centerline = (pad.x_mm, 0, 0)
        lead = terminal.rotate((0, 0, 0), (0, 0, 1), rotation).translate(centerline)
        body = body.cut(lead)
        model.add(lead, name=f"terminal_{pad.designator}", designator=pad.designator)

    ep = dimensions.thermal_pad
    x, y = ep.length.nom / 2, ep.width.nom / 2
    # Detail A depicts several key profiles without dimensions. Use its chamfered profile.
    key = 0.25
    exposed = (
        cq.Workplane("XY")
        .polyline([(-x, -y), (x, -y), (x, y), (-x + key, y), (-x, y - key)])
        .close()
        .extrude(thickness)
    )
    model.add(exposed, name="exposed_pad", designator=ep.designator)
    model.add(body.cut(exposed), name="molded_body")

