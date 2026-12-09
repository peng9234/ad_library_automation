"""Build the asymmetric wettable-flank QFN-19 and shared leadframe lands."""

import cadquery as cq


def rectangle(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def mirror_x(points):
    return [(-x, y) for x, y in points]


def metal_solid(points, thickness):
    return cq.Workplane('XY').polyline(points).close().extrude(thickness).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    bounds = footprint.body_bounds
    top, base = dims.body_height.nom, dims.standoff.nom
    thickness = dims.lead_thickness.nom
    body = cq.Solid.makeBox(dims.body_length.nom, dims.body_width.nom, top - base,
                            cq.Vector(bounds.xmin, bounds.ymin, base))
    marker = cq.Solid.makeCylinder(.17, .10, cq.Vector(-1.05, 1.94, top - .04))
    body = body.cut(marker)

    # Terminal profiles from the bottom view reflected in X. Pin pairs 7/8
    # and 10/11 are continuous pieces of metal, as shown in both vendor views.
    upper_corner = [(-1.5, 1.8), (-1.05, 1.8), (-.9, 1.95), (-.9, 2.5),
                    (-1.2, 2.5), (-1.2, 2.2), (-1.5, 2.2)]
    upper_unmarked = [(-1.5, 1.8), (-.9, 1.8), (-.9, 2.5),
                      (-1.2, 2.5), (-1.2, 2.2), (-1.5, 2.2)]
    lower_corner = [(-1.5, -2.3), (-1.2, -2.3), (-1.2, -2.5),
                    (-.9, -2.5), (-.9, -1.9), (-1.5, -1.9)]
    profiles = {
        '1': upper_corner,
        '3': rectangle(-1.5, -.15, .525, .775),
        '6': lower_corner,
        '7': [(-.625, -2.5), (-.375, -2.5), (-.375, -2.3), (-.125, -2.3),
              (-.125, -2.5), (.125, -2.5), (.125, -1.9), (-.625, -1.9)],
        '9': mirror_x(lower_corner),
        '10': [(.9, -1.625), (1.5, -1.625), (1.5, -1.375), (1.30, -1.375),
               (1.30, -1.125), (1.5, -1.125), (1.5, -.875), (.9, -.875)],
        '15': mirror_x(upper_unmarked),
        '19': rectangle(-.15, .15, -1.025, -.375),
    }
    for n, y in [(2, 1.15), (4, -.65), (5, -1.15)]:
        profiles[str(n)] = rectangle(-1.5, -.9, y - .125, y + .125)
    for n, y in [(12, -.50), (13, .65), (14, 1.15)]:
        profiles[str(n)] = rectangle(.9, 1.5, y - .125, y + .125)
    for n, x in [(16, .5), (17, 0), (18, -.5)]:
        profiles[str(n)] = rectangle(x - .125, x + .125, 1.9, 2.5)

    full_leads = {n: metal_solid(points, thickness) for n, points in profiles.items()}
    body = body.cut(cq.Compound.makeCompound(list(full_leads.values())))
    model.add(body, name='molded_package', color=(.14, .14, .16))

    # Section A-A gives a 0.05 to 0.15 mm edge recess and 0.12 to 0.18 mm
    # vertical step. Model the nominal dimensions at each wetted package edge.
    recess_height = .15
    flank_cuts = [
        cq.Solid.makeBox(.20, 5.2, recess_height, cq.Vector(-1.6, -2.6, 0)),
        cq.Solid.makeBox(.20, 5.2, recess_height, cq.Vector(1.4, -2.6, 0)),
        cq.Solid.makeBox(3.2, .20, recess_height, cq.Vector(-1.6, 2.4, 0)),
        cq.Solid.makeBox(3.2, .20, recess_height, cq.Vector(-1.6, -2.6, 0)),
    ]
    for n, lead in full_leads.items():
        for cut in flank_cuts:
            lead = lead.cut(cut)
        model.add(lead, name=f'wettable_terminal_{n}', designator=n, color=(.77, .78, .80))
