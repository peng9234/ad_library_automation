"""Build the UFQFPN28 outlined in DS12992 Figure 44."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    top = dims.body_height.nom
    thickness = dims.lead_thickness.nom
    body = cq.Workplane("XY").rect(dims.body_length.nom, dims.body_width.nom).extrude(top)
    # The laser-marking area is specified. The recess size is a visual approximation.
    body = body.faces(">Z").workplane().center(-1.55, 1.55).hole(0.28, 0.025)

    for terminal in footprint.terminals:
        length, width = terminal.length_mm, terminal.width_mm
        radius = width / 2
        outer_x, outer_y = {
            "left": (-dims.body_length.nom / 2, terminal.y_mm),
            "right": (dims.body_length.nom / 2, terminal.y_mm),
            "bottom": (terminal.x_mm, -dims.body_width.nom / 2),
            "top": (terminal.x_mm, dims.body_width.nom / 2),
        }[terminal.side]
        if terminal.designator == "1":
            length = round(length - 0.05, 3)  # Table 75, L1 = 0.35 mm
            bevel = 0.130
            lead = cq.Workplane("XY").polyline([
                (0, -radius), (length, -radius), (length, radius - bevel),
                (length - bevel, radius), (0, radius),
            ]).close().extrude(thickness)
        else:
            # Local +X points from the body edge toward the terminal's inner end.
            shank = cq.Workplane("XY").center((length - radius) / 2, 0).rect(length - radius, width)
            tip = cq.Workplane("XY").center(length - radius, 0).circle(radius)
            lead = shank.extrude(thickness).union(tip.extrude(thickness))
        angle = {"left": 0, "right": 180, "bottom": 90, "top": -90}[terminal.side]
        lead = lead.rotate((0, 0, 0), (0, 0, 1), angle).translate((outer_x, outer_y, 0))
        model.add(lead, name=f"Terminal_{terminal.designator}", designator=terminal.designator)
        body = body.cut(lead)

    model.add(body, name="Molded_body")
