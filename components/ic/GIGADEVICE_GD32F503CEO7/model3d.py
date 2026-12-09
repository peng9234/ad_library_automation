"""Model the 10/14/10/14 QFN48 leadframe in GD32F503xx Figure 5-11."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    thickness = dims.lead_thickness.nom
    standoff = dims.standoff.nom
    top = dims.body_height.nom
    body = cq.Workplane("XY", origin=(0, 0, standoff)).rect(
        dims.body_length.nom, dims.body_width.nom
    ).extrude(top - standoff)
    # The laser mark has no specified diameter or depth.
    body = body.faces(">Z").workplane().center(-1.87, 1.87).hole(0.40, 0.025)

    for terminal in footprint.terminals:
        x, y = terminal.x_mm, terminal.y_mm
        width, height = terminal.length_mm, terminal.width_mm
        horizontal = width > height
        radius = min(width, height) / 2
        outward = 1 if (x if horizontal else y) > 0 else -1
        dx, dy = (outward * radius / 2, 0) if horizontal else (0, outward * radius / 2)
        sx, sy = (radius, 0) if horizontal else (0, radius)
        shank = cq.Workplane("XY").center(x + dx, y + dy).rect(width - sx, height - sy).extrude(thickness)
        inner_x = x - outward * (width / 2 - radius) if horizontal else x
        inner_y = y if horizontal else y - outward * (height / 2 - radius)
        tip = cq.Workplane("XY").center(inner_x, inner_y).circle(radius).extrude(thickness)
        lead = shank.union(tip)
        body = body.cut(lead)
        model.add(lead, name=f"Terminal_{terminal.designator}", designator=terminal.designator)

    ep = dims.thermal_pad
    half_x, half_y = ep.length.nom / 2, ep.width.nom / 2
    exposed = cq.Workplane("XY").rect(ep.length.nom, ep.width.nom).extrude(thickness)
    exposed = exposed.edges("|Z").fillet(0.07)
    chamfer = 0.30
    cut = cq.Workplane("XY").polyline([
        (-half_x - chamfer, half_y + chamfer),
        (-half_x - chamfer, half_y - 2 * chamfer),
        (-half_x + 2 * chamfer, half_y + chamfer),
    ]).close().extrude(thickness)
    exposed = exposed.cut(cut)
    model.add(exposed, name="Exposed_pad", designator=ep.designator, color=(0.75, 0.68, 0.49))
    model.add(body.cut(exposed), name="Molded_body")
