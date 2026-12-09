"""Model the molded package, gull-wing leads, and underside exposed paddle."""

import cadquery as cq


def gull_wing(terminal, body, root_z, thickness):
    """Sweep a tangent bend and flat solder foot across the stamped lead width."""
    direction = -1 if terminal.side == 'left' else 1
    center = direction * terminal.x_mm
    heel = center - terminal.length_mm / 2
    toe = center + terminal.length_mm / 2
    body_edge = body.xmax if direction == 1 else -body.xmin
    root = min(body_edge, heel) - max(thickness, terminal.length_mm / 3)
    run = heel - root
    y = terminal.y_mm - terminal.width_mm / 2

    def point(radial, z):
        return cq.Vector(direction * radial, y, z)

    def bend(offset):
        return cq.Edge.makeBezier([
            point(root, root_z + offset),
            point(root + run / 3, root_z + offset),
            point(heel - run / 3, offset),
            point(heel, offset),
        ])

    wire = cq.Wire.assembleEdges([
        bend(0),
        cq.Edge.makeLine(point(heel, 0), point(toe, 0)),
        cq.Edge.makeLine(point(toe, 0), point(toe, thickness)),
        cq.Edge.makeLine(point(toe, thickness), point(heel, thickness)),
        bend(thickness),
        cq.Edge.makeLine(point(root, root_z + thickness), point(root, root_z)),
    ])
    return cq.Solid.extrudeLinear(wire, [], cq.Vector(0, terminal.width_mm, 0))


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    x, y = dims.body_length.nom, dims.body_width.nom
    top, base = dims.body_height.nom, dims.standoff.nom
    thickness = dims.lead_thickness.nom
    root_z = base + (top - base - thickness) / 3
    bounds = footprint.body_bounds
    origin = cq.Vector(bounds.xmin, bounds.ymin, base)
    body = cq.Solid.makeBox(x, y, top - base, origin)

    # The top pin-one dimple is modeled as a shallow circular recess.
    mark_radius = min(x, y) * 0.055
    mark_depth = min(.05, (top - base) / 8)
    mark = cq.Solid.makeCylinder(mark_radius, 2 * mark_depth,
                                 cq.Vector(bounds.xmin + .20 * x, bounds.ymax - .16 * y, top - mark_depth))
    body = body.cut(mark)

    leads = {terminal.designator: gull_wing(terminal, bounds, root_z, thickness)
             for terminal in footprint.terminals}
    ep = dims.thermal_pad
    land = next(pad for pad in footprint.pads if pad.designator == ep.designator)
    paddle = cq.Solid.makeBox(ep.length.nom, ep.width.nom, max(thickness, base + .04),
                             cq.Vector(land.x_mm - ep.length.nom / 2, land.y_mm - ep.width.nom / 2, 0))
    body = body.cut(cq.Compound.makeCompound([*leads.values(), paddle]))
    model.add(body, name='molded_body')
    for number, lead in leads.items():
        model.add(lead, name=f'lead_{number}', designator=number)
    model.add(paddle, name='exposed_paddle', designator=ep.designator, color=(.66, .67, .70))
