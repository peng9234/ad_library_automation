"""XY2500R-G 3.5 mm 3-pole pluggable header, PDF p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, front, rear = d.body_height.nom, b.ymin, b.ymax
    green, tin, brass = (0.22, 0.47, 0.24), (0.73, 0.75, 0.73), (0.78, 0.59, 0.25)

    # The mating face is a keyed shroud with one blade per pole; the rib adds 0.30 mm in Z.
    housing = (cq.Workplane("XY", origin=(0, 0, d.standoff.nom))
               .box(d.body_length.nom, d.body_width.nom, top - 0.30, centered=(True, True, False))
               .edges("|Z").chamfer(0.16).val())
    rib = cq.Solid.makeBox(d.body_length.nom - 0.40, 0.76, 0.46, (b.xmin + 0.20, 1.71, top - 0.46))
    housing = housing.fuse(rib).clean()
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        profile = [(x - 1.48, 1.02), (x + 1.48, 1.02), (x + 1.48, 5.89),
                   (x + 0.91, 5.89), (x + 0.91, 6.38), (x - 0.91, 6.38),
                   (x - 0.91, 5.89), (x - 1.48, 5.89)]
        cavity = cq.Workplane("XZ", origin=(0, front - 0.04, 0)).polyline(profile).close().extrude(-6.84).val()
        key = cq.Solid.makeBox(1.66, 1.55, 1.15, (x - 0.83, front - 0.05, 5.97))
        housing = housing.cut(cavity, key)
        # Tin-plated vertical tail joins the right-angle blade at 3.5 mm height.
        tail = d.tht_pin_tail_length.nom
        section = [(y + 0.40, -tail), (y - 0.40, -tail), (y - 0.40, 3.10), (front + 0.88, 3.10),
                   (front + 0.63, 3.31), (front + 0.63, 3.70), (front + 0.88, 3.90), (y + 0.40, 3.90)]
        pin = (cq.Workplane("YZ", origin=(x - 0.40, 0, 0)).polyline(section).close().extrude(0.80)
               .edges("<Z").chamfer(0.12).val())
        seat = (cq.Workplane("XZ", origin=(x, 2.31, 3.50)).rect(1.22, 1.18).rect(0.80, 0.80)
                .extrude(0.30).val())
        housing = housing.cut(pin, seat)
        model.add(pin, name=f"Right-angle tin-plated blade {pad.designator}", color=tin, designator=pad.designator)
        model.add(seat, name=f"Blade retention collar {pad.designator}", color=brass)

    for z in (1.43, 4.95):
        latch_notch = [(b.xmin - 0.05, z - 0.21), (b.xmin + 0.43, z - 0.39),
                       (b.xmin + 0.43, z + 0.39), (b.xmin - 0.05, z + 0.21)]
        pocket = cq.Workplane("XZ", origin=(0, rear + 0.05, 0)).polyline(latch_notch).close().extrude(2.26).val()
        housing = housing.cut(pocket)
    marker = cq.Solid.makeCylinder(0.15, 0.15, (-3.50, 2.10, top - 0.09))
    model.add(housing.cut(marker), name="Green keyed plug header shroud and retention rib", color=green)
