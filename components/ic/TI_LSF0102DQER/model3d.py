"""DQE0008A X2SON with the manufacturer's longer, keyed Pin 1 contact."""
import cadquery as cq


def build_model(spec, footprint, model):
    package = spec.package
    dims = package.dimensions
    x_size, y_size = dims.body_length.nom, dims.body_width.nom
    top, standoff = dims.body_height.nom, dims.standoff.nom
    body = cq.Workplane("XY").workplane(offset=standoff).box(
        x_size, y_size, top - standoff, centered=(True, True, False)
    )
    body = body.faces(">Z").edges().chamfer(0.02)
    body = body.faces(">Z").workplane().center(-0.30, 0.48).hole(0.14, 0.035)

    half_width = dims.lead_width.nom / 2
    outer = x_size / 2
    for terminal in footprint.terminals:
        pin = terminal.designator
        side = -1 if terminal.side == "left" else 1
        y = terminal.y_mm
        # The stock audit reference is 0.35 mm. The drawing has two physical lengths.
        length_difference = 0.05 if pin == "1" else -0.05
        inner = outer - dims.lead_length.nom - length_difference
        key = 0.055 if pin == "1" else 0
        points = [(side * outer, y - half_width), (side * inner, y - half_width)]
        if key:
            points.append((side * inner, y + half_width - key))
        points.extend([(side * (inner + key), y + half_width), (side * outer, y + half_width)])
        lead = cq.Workplane("XY").polyline(points).close().extrude(dims.lead_thickness.nom)
        body = body.cut(lead)
        model.add(lead, name=f"terminal_{pin}", color=package.model3d.lead_color, designator=pin)
    model.add(body, name="molded_body", color=package.model3d.body_color)
