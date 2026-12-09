"""Model the QFN leadframe, pin-one features, and mold compound."""

import cadquery as cq


def stamped_terminal(x, y, length, width, axis, thickness, chamfer=0):
    dx, dy = (length, width) if axis == 'x' else (width, length)
    solid = cq.Solid.makeBox(dx, dy, thickness, cq.Vector(x - dx / 2, y - dy / 2, 0))
    negative = (x if axis == 'x' else y) < 0
    inner_edge = '>' if negative else '<'
    face_axis = axis.upper()
    heel_edges = cq.Workplane(obj=solid).edges(f'|Z and {inner_edge}{face_axis}')
    if chamfer:
        return heel_edges.chamfer(chamfer).val()
    return heel_edges.fillet(width / 5).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    bounds = footprint.body_bounds
    x, y = dims.body_length.nom, dims.body_width.nom
    top, base = dims.body_height.nom, dims.standoff.nom
    body = cq.Solid.makeBox(x, y, top - base, cq.Vector(bounds.xmin, bounds.ymin, base))
    marker = cq.Solid.makeCylinder(.15, .1, cq.Vector(bounds.xmin + .35, bounds.ymax - .35, top - .04))
    body = body.cut(marker)

    # Each outer toe is followed by the matching land section centered on the physical terminal.
    contacts = {pad.designator: pad for pad in footprint.pads}
    terminals = {}
    for number, land in contacts.items():
        if number == 'EP':
            continue
        axis = 'y' if 10 <= int(number) <= 16 or 26 <= int(number) <= 32 else 'x'
        terminal_length = dims.lead_length.nom
        bevel = .10 if int(number) in {10, 16, 26, 32} else 0
        terminals[number] = stamped_terminal(land.x_mm, land.y_mm, terminal_length, dims.lead_width.nom,
                                              axis, dims.lead_thickness.nom, bevel)
    ep = dims.thermal_pad
    hx, hy = ep.length.nom / 2, ep.width.nom / 2
    polygon = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx + .30, hy), (-hx, hy - .30)]
    terminals[ep.designator] = (cq.Workplane('XY').polyline(polygon).close()
                                .extrude(dims.lead_thickness.nom).val())
    body = body.cut(cq.Compound.makeCompound(list(terminals.values())))
    model.add(body, name='molded_package', color=(.15, .15, .16))
    for number, terminal in terminals.items():
        model.add(terminal, name=f'terminal_{number}', designator=number, color=(.77, .78, .80))
