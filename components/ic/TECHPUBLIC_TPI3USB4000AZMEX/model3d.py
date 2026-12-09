"""QFN1418-10L with two terminals on X edges and three on Y edges."""
import cadquery as cq


def build_model(spec, footprint, model):
    package = spec.package
    dims = package.dimensions
    half_x, half_y = dims.body_length.nom / 2, dims.body_width.nom / 2
    top, standoff = dims.body_height.nom, dims.standoff.nom
    body = cq.Workplane("XY").workplane(offset=standoff).box(
        2 * half_x, 2 * half_y, top - standoff, centered=(True, True, False)
    )
    body = body.faces(">Z").edges().chamfer(0.025)
    body = body.faces(">Z").workplane().center(-0.38, 0.53).hole(0.16, 0.045)

    half_width = dims.lead_width.nom / 2
    for pad in footprint.pads:
        pin = pad.designator
        along_x = pad.width_mm > pad.height_mm
        outer = half_x if along_x else half_y
        radial = pad.x_mm if along_x else pad.y_mm
        tangent = pad.y_mm if along_x else pad.x_mm
        side = -1 if radial < 0 else 1

        def xy(edge_distance, tangent_offset):
            a, b = side * edge_distance, tangent + tangent_offset
            return (a, b) if along_x else (b, a)

        inner = outer - dims.lead_length.nom
        path = (cq.Workplane("XY").moveTo(*xy(outer, -half_width))
                .lineTo(*xy(outer, half_width)))
        if pin == "1":
            # L1 is 0.10 mm longer than L. The diagonal keys the inside corner.
            inner -= 0.10
            path = (path.lineTo(*xy(inner + 0.025, half_width))
                    .lineTo(*xy(inner, 0.055))
                    .lineTo(*xy(inner + 0.14, -half_width)))
        else:
            shoulder = inner + half_width
            path = (path.lineTo(*xy(shoulder, half_width))
                    .threePointArc(xy(inner, 0), xy(shoulder, -half_width)))
        terminal = path.close().extrude(dims.lead_thickness.nom)
        body = body.cut(terminal)
        model.add(terminal, name=f"terminal_{pin}", color=package.model3d.lead_color, designator=pin)
    model.add(body, name="molded_body", color=package.model3d.body_color)
