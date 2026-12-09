"""HC-RJ45-055-7 mid-mount jack with an open, keyed 8P8C mating cavity."""

import cadquery as cq


def build_model(spec, footprint, model):
    body, dims = footprint.body_bounds, spec.package.dimensions
    w, l, h = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    front, rear = body.ymin, body.ymax
    steel, gray, gold = (0.68, 0.71, 0.74), (0.30, 0.31, 0.33), (0.84, 0.65, 0.22)

    outer = cq.Workplane("XY").box(w, l, h, centered=(True, True, False)).edges("|Z").chamfer(0.24)
    # A stepped plug profile with the latch opening below the eight contacts.
    opening = [(-5.86, 7.36), (5.86, 7.36), (5.86, 2.18), (3.13, 2.18),
               (3.13, 1.38), (2.04, 1.38), (2.04, 0.66), (-2.04, 0.66),
               (-2.04, 1.38), (-3.13, 1.38), (-3.13, 2.18), (-5.86, 2.18)]
    aperture = cq.Workplane("XZ", origin=(0, front - 0.08, 0)).polyline(opening).close().extrude(-9.96)
    inner = cq.Solid.makeBox(w - 0.42, l - 0.42, h - 0.20, (-w / 2 + 0.21, front + 0.21, -0.04))
    # Rev A p. 1 PAD AREA numbering locates the modeled Pin 1 orientation recess.
    marker_origin = (-3.57, 5.35, 8.40)
    shield = outer.cut(inner).cut(aperture).cut(cq.Solid.makeCylinder(0.30, 0.30, marker_origin))
    liner = cq.Workplane("XY").box(w - 0.44, l - 0.44, h - 0.29, centered=(True, True, False)).cut(aperture)
    # Rev A p. 1 SECTION A-A and side elevation set the sunken housing and its board datum.
    ax, ay, az = (-6.55, -6.40, -2.70)
    aw, al = 13.10, 10.40
    belly = (cq.Workplane("YZ", origin=(ax, 0, 0))
             .polyline([(ay, 0), (ay, az + 0.73), (ay + 0.92, az), (ay + al, az), (ay + al, 0)])
             .close().extrude(aw))
    # Rev A p. 1 front and underside views set the mounting-ear span and location.
    ear_origins = ((-8.80, -3.85, 0.0), (7.15, -3.85, 0.0))
    ear_size = (1.65, 6.20, 0.60)
    ears = [(cq.Workplane("XY", origin=origin).box(*ear_size, centered=(False, False, False))
             .edges("|Z").chamfer(0.18)) for origin in ear_origins]
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if name in {"MH1", "MH2"}:
            # Rev A p. 1 PAD AREA and side elevation locate the rear posts below the board.
            locator = (cq.Workplane("XY", origin=(x, y, -2.00)).circle(0.80)
                       .extrude(2.00 + 0.31).edges("<Z").chamfer(0.18))
            shield, liner = shield.cut(locator), liner.cut(locator)
            model.add(locator, name=f"Rear locating post {name}", color=gray)
        elif name in {"S1", "S2"}:
            # Rev A p. 1 side elevation and material note 1.3 give the stake width and sheet thickness.
            stake_origin = (x - 0.10, y - 0.30, -2.00)
            pin = (cq.Workplane("XY", origin=stake_origin)
                   .box(0.20, 0.60, 2.20, centered=(False, False, False)).edges("<Z and |X").chamfer(0.08))
            index = 0 if x < 0 else 1
            ears[index] = ears[index].cut(pin)
            model.add(pin, name=f"Shield stake {name}", color=steel, designator=name)
        else:
            # Rev A p. 1 PAD AREA and underside view locate the eight nominal signal tails.
            width, length, thick = 0.45, 3.00, 0.30
            heel, toe = y - length / 2, y + length / 2
            outline = [(heel, 0), (toe, 0), (toe, thick), (heel + 0.38, thick), (heel + 0.12, 0.67),
                       (heel - 0.62, 0.94), (heel - 0.62, 0.70), (heel - 0.01, 0.48)]
            tail = cq.Workplane("YZ", origin=(x - width / 2, 0, 0)).polyline(outline).close().extrude(width)
            spring = (cq.Workplane("YZ", origin=(x - 0.19, 0, 0))
                      .polyline([(-4.72, 6.90), (-4.18, 6.82), (1.64, 4.73), (2.20, 4.78),
                                 (2.17, 4.96), (1.65, 4.91), (-4.11, 7.00), (-4.72, 7.08)])
                      .close().extrude(0.38))
            shield, liner = shield.cut(tail), liner.cut(tail)
            model.add(tail, name=f"Bent solder tail {name}", color=gold, designator=name)
            model.add(spring, name=f"Mating spring {name}", color=gold)
    for side, ear in zip(("left", "right"), ears, strict=True):
        model.add(ear, name=f"Stainless mounting ear {side}", color=steel)
    model.add(shield, name="Chamfered EMI shield", color=steel)
    model.add(liner, name="8P8C housing insert", color=gray)
    model.add(belly, name="Sunken housing", color=gray)
