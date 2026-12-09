"""TI RWB0012A body, two terminal lengths and the keyed Pin 1 lead."""
import cadquery as cq


def build_model(spec, footprint, model):
    package = spec.package
    dims = package.dimensions
    half_x, half_y = dims.body_length.nom / 2, dims.body_width.nom / 2
    top, standoff = dims.body_height.nom, dims.standoff.nom
    thickness, half_width = dims.lead_thickness.nom, dims.lead_width.nom / 2
    body = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        2 * half_x, 2 * half_y, top - standoff, centered=(True, True, False)
    )
    body = body.faces(">Z").edges().chamfer(0.025)
    mark = cq.Workplane("XY", origin=(-0.48, 0.48, top - 0.02)).circle(0.09).extrude(0.02)
    body = body.cut(mark)

    lands = {pad.designator: pad for pad in footprint.pads}
    for n in range(1, dims.pin_count + 1):
        pad = lands[str(n)]
        if n in (1, 2, 7, 8):
            edge = -half_x if n <= 2 else half_x
            length = 0.50  # 4 longer contacts, drawing range 0.40–0.60 mm.
            center_x, center_y = edge + (length / 2 if edge < 0 else -length / 2), pad.y_mm
            if n == 1:
                inner, y = edge + length, center_y
                profile = [
                    (edge, y - half_width), (inner - 0.15, y - half_width),
                    (inner, y - 0.005), (inner, y + half_width), (edge, y + half_width),
                ]
            else:
                profile = [
                    (center_x + dx, center_y + dy)
                    for dx, dy in [(-length / 2, -half_width), (length / 2, -half_width),
                                   (length / 2, half_width), (-length / 2, half_width)]
                ]
            lead = cq.Workplane("XY").polyline(profile).close().extrude(thickness)
        else:
            length = dims.lead_length.nom
            y = (half_y - length / 2) * (-1 if n <= 6 else 1)
            lead = cq.Workplane("XY", origin=(pad.x_mm, y, 0)).box(
                2 * half_width, length, thickness, centered=(True, True, False)
            )
        body = body.cut(lead)
        model.add(lead, name=f"terminal_{n}", color=package.model3d.lead_color, designator=str(n))

    model.add(body, name="molded_body", color=package.model3d.body_color)
    model.add(mark, name="pin_1_mark", color=(0.73, 0.75, 0.78))