"""Build the DIO5010 keyed DFN-6 from the nominal package dimensions."""

import cadquery as cq


def build_model(spec, footprint, model):
    dimensions = spec.package.dimensions
    half_x = dimensions.body_length.nom / 2
    half_y = dimensions.body_width.nom / 2
    height = dimensions.body_height.nom
    standoff = dimensions.standoff.nom
    thickness = dimensions.lead_thickness.nom
    half_lead_width = dimensions.lead_width.nom / 2

    body = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        2 * half_x, 2 * half_y, height - standoff, centered=(True, True, False)
    )
    dot = cq.Workplane("XY", origin=(-half_x + 0.18, half_y - 0.18, height - 0.03)).circle(0.06).extrude(0.06)
    body = body.cut(dot)

    for pad in footprint.pads:
        pin_one = pad.designator == "1"
        sign = -1 if pad.x_mm < 0 else 1
        length = 0.425 if pin_one else dimensions.lead_length.nom
        inner = half_x - length
        # Mold-outline drawings show relieved outer corners and the dimensioned Pin 1 key.
        tip_relief = 0.015
        key = 0.10 if pin_one else 0
        lower = pad.y_mm - half_lead_width
        upper = pad.y_mm + half_lead_width
        outline = [
            (inner, lower),
            (half_x - tip_relief, lower),
            (half_x, lower + tip_relief),
            (half_x, upper - tip_relief),
            (half_x - tip_relief, upper),
            (inner + key, upper),
        ]
        if pin_one:
            outline.append((inner, upper - key))
        contact = cq.Workplane("XY").polyline([(sign * x, y) for x, y in outline]).close().extrude(thickness)
        body = body.cut(contact)
        model.add(contact, name=f"terminal_{pad.designator}", designator=pad.designator)

    # The end view shows two flush leadframe features. Their size and depth are approximated.
    for end, direction in (("north", 1), ("south", -1)):
        for i, x in enumerate((-0.20, 0.20), 1):
            y = direction * (half_y - 0.035)
            tie = cq.Workplane("XY", origin=(x, y, thickness / 2)).box(0.10, 0.07, thickness / 3)
            body = body.cut(tie)
            model.add(tie, name=f"{end}_leadframe_{i}", color=spec.package.model3d.lead_color)

    model.add(body, name="molded_body")

