"""TI RRW0024A molded package with 7/5/7/5 contacts and keyed EP."""
import cadquery as cq


def build_model(spec, footprint, model):
    package = spec.package
    dims = package.dimensions
    half_x, half_y = dims.body_length.nom / 2, dims.body_width.nom / 2
    top, standoff = dims.body_height.nom, dims.standoff.nom
    length, width = dims.lead_length.nom, dims.lead_width.nom
    thickness = dims.lead_thickness.nom
    body = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        2 * half_x, 2 * half_y, top - standoff, centered=(True, True, False)
    )
    body = body.faces(">Z").edges().chamfer(0.04)
    mark = cq.Workplane("XY", origin=(-1.02, 1.02, top - 0.025)).circle(0.14).extrude(0.025)
    body = body.cut(mark)

    contacts = {pad.designator: pad for pad in footprint.pads}
    for n in range(1, dims.pin_count + 1):
        pad = contacts[str(n)]
        if n <= dims.rows or dims.rows + dims.cols < n <= 2 * dims.rows + dims.cols:
            x = (half_x - length / 2) * (-1 if pad.x_mm < 0 else 1)
            y, size_x, size_y = pad.y_mm, length, width
        else:
            y = (half_y - length / 2) * (-1 if pad.y_mm < 0 else 1)
            x, size_x, size_y = pad.x_mm, width, length
        lead = cq.Workplane("XY", origin=(x, y, 0)).box(
            size_x, size_y, thickness, centered=(True, True, False)
        )
        body = body.cut(lead)
        model.add(lead, name=f"terminal_{n}", color=package.model3d.lead_color, designator=str(n))

    ep = dims.thermal_pad
    x, y = ep.length.nom / 2, ep.width.nom / 2
    # The optional index bevel is not dimensioned; the outline shows ~0.30 mm.
    bevel = 0.30
    corners = [(-x, -y), (x, -y), (x, y), (-x + bevel, y), (-x, y - bevel)]
    slug = cq.Workplane("XY").polyline(corners).close().extrude(thickness)
    model.add(slug, name="exposed_thermal_pad", color=package.model3d.lead_color, designator=ep.designator)
    model.add(body.cut(slug), name="molded_body", color=package.model3d.body_color)
    model.add(mark, name="pin_1_mark", color=(0.73, 0.75, 0.78))