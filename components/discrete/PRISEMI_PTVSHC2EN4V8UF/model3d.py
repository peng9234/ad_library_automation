"""Prisemi PTVSHC2EN4V8UF, DFN1610-2L, PDF pp. 1 and 5."""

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
    lead_length, lead_width = dims.lead_length.nom, dims.lead_width.nom
    pitch, thickness = dims.pitch.nom, dims.lead_thickness.nom
    body = cq.Workplane("XY", origin=(0, 0, base)).box(
        length, width, height - base, centered=(True, True, False)
    ).val()
    for number, direction in (("1", -1), ("2", 1)):
        x = direction * pitch / 2
        clipped = number == "1"
        if clipped:
            terminal = _terminal(x, lead_length, lead_width, thickness, 0.2, False)
        else:
            terminal = cq.Workplane("XY", origin=(x, 0, 0)).box(
                lead_length, lead_width, thickness, centered=(True, True, False)
            ).val()
        # Local leadframe exposure at the end wall as shown in the case outline.
        end_x = min(x, direction * length / 2)
        side_exposure = cq.Solid.makeBox(abs(direction * length / 2 - x), lead_width * 0.34,
                                         thickness * 0.58, cq.Vector(end_x, -lead_width * 0.17, thickness * 0.28))
        terminal = terminal.fuse(side_exposure).clean()
        body = body.cut(terminal)
        model.add(terminal, name=f"leadframe contact {number}", designator=number)
    marking = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*marking.size_mm, cq.Vector(*marking.origin_mm))
    body = body.cut(band)
    model.add(band, name="flush cathode band", color=(0.88, 0.89, 0.9))
    model.add(body, name="molded case")
