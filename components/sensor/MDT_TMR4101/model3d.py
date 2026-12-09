"""Model the inset DFN4L terminals and sensing package in AN-040001 Figure 8."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    base, top = dims.standoff.nom, dims.body_height.nom
    thickness = base + 0.025
    body = cq.Workplane("XY", origin=(0, 0, base)).rect(
        dims.body_length.nom, dims.body_width.nom
    ).extrude(top - base)
    body = body.faces(">Z").workplane().center(-0.42, -0.14).hole(0.11, 0.015)

    for terminal in footprint.terminals:
        x, y = terminal.x_mm, terminal.y_mm
        width, height = terminal.length_mm, terminal.width_mm
        if terminal.designator == "1":
            left, right = x - width / 2, x + width / 2
            bottom, top_edge = y - height / 2, y + height / 2
            lead = cq.Workplane("XY").polyline([
                (left, bottom), (right, bottom), (right, top_edge - 0.07),
                (right - 0.07, top_edge), (left, top_edge),
            ]).close().extrude(thickness)
        else:
            lead = cq.Workplane("XY").center(x, y).rect(width, height).extrude(thickness)
        model.add(lead, name=f"Terminal_{terminal.designator}", designator=terminal.designator)
        body = body.cut(lead)

    ep = dims.thermal_pad
    exposed = cq.Workplane("XY").rect(ep.length.nom, ep.width.nom).extrude(thickness)
    model.add(exposed, name="Exposed_pad", designator=ep.designator, color=(0.75, 0.68, 0.49))
    model.add(body.cut(exposed), name="Molded_body")
