"""Model the molded module, laminate carrier, and plated LGA terminals."""

import cadquery as cq


def contact(pad, thickness):
    x0, y0 = pad.x_mm - pad.width_mm / 2, pad.y_mm - pad.height_mm / 2
    solid = cq.Solid.makeBox(pad.width_mm, pad.height_mm, thickness, cq.Vector(x0, y0, 0))
    if pad.designator == '1':
        # The PCB-facing top view puts the pin-one bevel at the upper, inner corner.
        xmax, ymax = x0 + pad.width_mm, y0 + pad.height_mm
        cut = (cq.Workplane('XY').polyline([(xmax, ymax), (xmax - .15, ymax), (xmax, ymax - .15)])
               .close().extrude(thickness).val())
        return solid.cut(cut)
    axis = 'X' if pad.designator in {'2', '8', '9'} else 'Y'
    position = pad.x_mm if axis == 'X' else pad.y_mm
    selector = f"|Z and {'>' if position < 0 else '<'}{axis}"
    return cq.Workplane(obj=solid).edges(selector).fillet(.065).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    x, y, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    bounds = footprint.body_bounds
    interface = .26  # Nominal carrier thickness from the datasheet side view.
    metal = .04      # Undimensioned plating/termination stack represented at nominal.
    bottom = .02     # Clearance below the laminate away from the solder terminals.
    origin = cq.Vector(bounds.xmin, bounds.ymin, interface)
    cap = cq.Solid.makeBox(x, y, top - interface, origin)
    marker = cq.Solid.makeCylinder(.17, .08, cq.Vector(bounds.xmin + .38, bounds.ymax - .38, top - .035))
    cap = cap.cut(marker)
    carrier = cq.Solid.makeBox(x, y, interface - bottom, cq.Vector(bounds.xmin, bounds.ymin, bottom))
    terminals = {pad.designator: contact(pad, metal) for pad in footprint.pads}
    carrier = carrier.cut(cq.Compound.makeCompound(list(terminals.values())))
    model.add(cap, name='molded_module', color=(.14, .14, .16))
    model.add(carrier, name='laminate_carrier', color=(.19, .26, .20))
    for number, terminal in terminals.items():
        model.add(terminal, name=f'lga_terminal_{number}', designator=number, color=(.79, .71, .46))
