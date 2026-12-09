"""DS12712 Rev 5, Figure 55 and Table 106 (B068)."""

from math import asin, degrees

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    box = footprint.body_bounds
    underside = dims.standoff.nom
    top = dims.body_height.nom
    coating_bottom = top - 0.025  # A3 is included in the A2 silicon stack.

    def layer(z_min, z_max):
        return cq.Solid.makeBox(
            box.xmax - box.xmin, box.ymax - box.ymin, z_max - z_min,
            cq.Vector(box.xmin, box.ymin, z_min),
        )

    model.add(layer(underside, coating_bottom), name="silicon", color=(0.25, 0.27, 0.30))
    pin_a1 = next(pad for pad in footprint.pads if pad.designator == "A1")
    # The flush index dot is inset into the backside coating at the A1 corner.
    dot_depth = 0.0125
    dot = cq.Solid.makeCylinder(
        0.14, dot_depth, cq.Vector(pin_a1.x_mm, pin_a1.y_mm, top - dot_depth)
    )
    model.add(layer(coating_bottom, top).cut(dot), name="backside_coating")
    model.add(dot, name="A1_index", color=(0.72, 0.72, 0.74))

    radius = dims.lead_width.nom / 2
    attach_angle = degrees(asin((underside - radius) / radius))
    ball = cq.Solid.makeSphere(
        radius, cq.Vector(0, 0, radius), angleDegrees1=-90, angleDegrees2=attach_angle
    )
    for pad in footprint.pads:
        model.add(ball.translate(cq.Vector(pad.x_mm, pad.y_mm, 0)),
                  name=f"ball_{pad.designator}", designator=pad.designator)
