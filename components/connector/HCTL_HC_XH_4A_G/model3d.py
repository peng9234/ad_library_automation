"""HC-XH-4A-G vertical XH header, Rev A p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, tail = d.body_height.nom, d.tht_pin_tail_length.nom
    ivory, tin = (0.89, 0.85, 0.73), (0.74, 0.76, 0.74)
    housing = (cq.Workplane("XY", origin=(0, 0, d.standoff.nom))
               .box(d.body_length.nom, d.body_width.nom, top, centered=(True, True, False))
               .edges("|Z").chamfer(0.18).val())
    outline = [(-5.24, -1.70), (5.24, -1.70), (5.24, 1.62), (4.91, 1.98),
               (-4.91, 1.98), (-5.24, 1.62)]
    cavity = cq.Workplane("XY", origin=(0, 0, 1.39)).polyline(outline).close().extrude(top).val()
    front_relief = cq.Solid.makeBox(9.76, 1.42, 3.49, (-4.88, b.ymin - 0.04, top - 3.10))
    housing = housing.cut(cavity, front_relief)
    for x in (-4.66, 4.66):
        latch = (cq.Workplane("XY", origin=(x, b.ymin + 0.42, top - 2.35))
                 .slot2D(1.01, 0.64, 90).extrude(2.51).val())
        housing = housing.cut(latch)

    # 0.64 mm square tin-plated brass pins continue through the keyed floor.
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        pin = (cq.Workplane("XY", origin=(x, y, -tail)).box(0.64, 0.64, tail + 5.82,
               centered=(True, True, False)).edges(">Z or <Z").chamfer(0.13).val())
        channel = cq.Solid.makeBox(1.42, 4.20, 0.34, (x - 0.71, -2.10, -0.05))
        housing = housing.cut(pin, channel)
        model.add(pin, name=f"Square tin-plated brass pin {pad.designator}", color=tin, designator=pad.designator)
    marker = cq.Solid.makeCylinder(0.15, 0.15, (b.xmin + 0.47, 0, top - 0.09))
    model.add(housing.cut(marker), name="Polarized ivory XH shroud", color=ivory)
