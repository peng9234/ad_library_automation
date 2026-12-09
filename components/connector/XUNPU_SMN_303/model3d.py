"""SMN-303 push-push Nano-SIM, Rev A p. 1 outline and board layout."""

import cadquery as cq


def build_model(spec, footprint, model):
    body, dims = footprint.body_bounds, spec.package.dimensions
    front, rear, top = body.ymin, body.ymax, dims.body_height.nom
    steel, lcp = (0.68, 0.72, 0.77), (0.13, 0.13, 0.15)
    gold, tin = (0.85, 0.64, 0.22), (0.74, 0.75, 0.73)

    # A thin drawn lid with folded sides and an unobstructed 9.02 mm card entrance.
    lid = (cq.Workplane("XY", origin=(0, 0, 0.17))
           .box(dims.body_length.nom, dims.body_width.nom, top - 0.17, centered=(True, True, False))
           .edges("|Z").chamfer(0.23).val())
    inside = cq.Solid.makeBox(12.64, 13.23, 1.05, (-6.32, front + 0.20, 0.15))
    mouth = cq.Solid.makeBox(9.02, 0.56, 0.87, (-4.51, front - 0.06, 0.32))
    rear_exit = cq.Solid.makeBox(8.80, 0.82, 0.86, (-5.26, rear - 0.60, 0.15))
    eject = (cq.Workplane("XY", origin=(5.15, -2.58, 1.14)).slot2D(4.12, 0.90, 90).extrude(0.28).val())
    windows = [cq.Solid.makeCylinder(0.42, 0.28, (x, y, 1.15))
               for x, y in [(-3.72, -2.78), (-1.25, -2.78), (1.23, -2.78), (-3.72, 2.68), (-1.25, 2.68)]]
    marker = cq.Solid.makeCylinder(0.15, 0.15, (-4.83, 6.30, top - 0.08))
    lid = lid.cut(inside, mouth, rear_exit, eject, marker, *windows)
    # Folded bottom lip sets the shell seating datum. Breaks expose the four independent anchor feet.
    for side in (-1, 1):
        hem = cq.Solid.makeBox(0.18, 9.7, 0.37, (side * 6.41 - 0.09, -4.85, 0))
        lid = lid.fuse(hem).clean()

    tray = cq.Solid.makeBox(12.50, 13.43, 0.47, (-6.25, front + 0.12, 0.10))
    card = [(-4.51, front - 0.02), (4.51, front - 0.02), (4.51, 4.85),
            (3.30, 6.05), (-4.51, 6.05)]
    pocket = cq.Workplane("XY", origin=(0, 0, 0.33)).polyline(card).close().extrude(0.32).val()
    rail_track = cq.Solid.makeBox(1.14, 10.1, 0.32, (4.79, -5.30, 0.29))
    tray = tray.cut(pocket, rail_track)
    rail_outline = [(4.91, -5.03), (5.80, -5.03), (5.80, 4.49), (5.38, 4.49),
                    (5.38, 3.92), (4.83, 3.92), (4.83, 1.21), (5.07, 0.95), (4.91, 0.62)]
    rail = cq.Workplane("XY", origin=(0, 0, 0.30)).polyline(rail_outline).close().extrude(0.64).val()
    cam = cq.Solid.makeBox(0.38, 2.94, 0.13, (5.14, -4.10, 0.84))
    rail = rail.cut(cam)
    model.add(rail, name="Push-push ejector slide with cam track", color=(0.30, 0.31, 0.33))

    tails, tips, names = [], [], []
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if name.startswith("MH"):
            peg = (cq.Workplane("XY", origin=(x, y, -0.47)).circle(0.30)
                   .extrude(0.72).edges("<Z").chamfer(0.08).val())
            tray = tray.cut(peg)
            model.add(peg, name=f"Locating post {name}", color=lcp)
        elif name.startswith("MP"):
            s = 1 if x > 0 else -1
            # The drawing uses the outer foot edge as the land-center X datum.
            bend = [(6.50, 0), (6.08, 0), (6.08, 0.14), (6.32, 0.14),
                    (6.32, 0.72), (6.50, 0.77)]
            anchor = (cq.Workplane("XZ", origin=(0, y + 0.75, 0))
                      .polyline([(s * u, z) for u, z in bend]).close().extrude(1.50).val())
            lid, tray = lid.cut(anchor), tray.cut(anchor)
            model.add(anchor, name=f"Folded steel anchor {name}", color=steel)
        else:
            profile = [(y + 0.27, 0), (y - 0.27, 0), (y - 0.27, 0.025), (y - 0.53, 0.24), (y - 1.46, 0.24),
                       (y - 1.46, 0.38), (y - 0.44, 0.38), (y - 0.22, 0.14), (y + 0.27, 0.14)]
            tail = cq.Workplane("YZ", origin=(x - 0.225, 0, 0)).polyline(profile).close().extrude(0.45).val()
            tip_y = 1.30 if name in {"C3", "C2", "C1", "CD"} else 0.31
            leaf = [(y - 1.46, 0.24), (tip_y + 0.64, 0.39), (tip_y, 0.72), (tip_y - 0.29, 0.66),
                    (tip_y - 0.30, 0.78), (tip_y + 0.04, 0.84), (tip_y + 0.70, 0.53), (y - 1.46, 0.38)]
            tip = cq.Workplane("YZ", origin=(x - 0.165, 0, 0)).polyline(leaf).close().extrude(0.33).val()
            tray = tray.cut(tail, tip)
            tails.append(tail)
            tips.append(tip)
            names.append(name)

    model.add(lid, name="Stainless lid with inspection and eject apertures", color=steel)
    model.add(tray, name="Keyed Nano-SIM card tray", color=lcp)
    model.add(cq.Compound.makeCompound(tips), name="Gold card-contact springs", color=gold)
    model.add(cq.Compound.makeCompound(tails), name="Tin SMT solder tails", color=tin, designators=tuple(names))
