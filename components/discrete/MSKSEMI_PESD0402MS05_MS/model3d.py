"""MSKSEMI PESD0402MS05-MS, PDF pp. 2 and 5."""

import cadquery as cq


def _terminal(x, length, width, thickness, chamfer, upper_corner):
    """Extrude the bottom metallization, including the clipped Pin 1 corner."""
    left, right = x - length / 2, x + length / 2
    lower, upper = -width / 2, width / 2
    if upper_corner:
        points = [(left, lower), (right, lower), (right, upper),
                  (left + chamfer, upper), (left, upper - chamfer)]
    else:
        points = [(left + chamfer, lower), (right, lower), (right, upper),
                  (left, upper), (left, lower + chamfer)]
    return cq.Workplane("XY").polyline(points).close().extrude(thickness).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    base = dims.standoff.nom
    lead_length, lead_width = dims.lead_length.nom, width
    pitch, thickness = length - lead_length, .06
    body = cq.Workplane("XY", origin=(0, 0, base)).box(
        length, width, height - base, centered=(True, True, False)
    ).val()
    for number, direction in (("1", -1), ("2", 1)):
        x = direction * pitch / 2
        clipped = number == "1"
        if clipped:
            terminal = _terminal(x, lead_length, lead_width, thickness, 0.055, True)
        else:
            terminal = cq.Workplane("XY", origin=(x, 0, 0)).box(
                lead_length, lead_width, thickness, centered=(True, True, False)
            ).val()
        # The package view shows metal visible on the end and on both sidewalls.
        for y in (-width / 2, 0):
            exposure = cq.Solid.makeBox(lead_length * 0.55, width / 2, thickness / 2,
                                        cq.Vector(x - lead_length * 0.275, y, thickness * 0.70))
            terminal = terminal.fuse(exposure).clean()
        body = body.cut(terminal)
        model.add(terminal, name=f"leadframe contact {number}", designator=number)

    model.add(body, name="molded case")
