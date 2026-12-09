"""AUGO-B01F-X-10P battery socket, Rev 01 p. 1, 3.0 mm tail option."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    front, rear = b.ymin, b.ymax
    top, tail = d.body_height.nom, d.tht_pin_tail_length.nom
    nylon, gold, tin = (0.87, 0.82, 0.68), (0.85, 0.66, 0.26), (0.74, 0.75, 0.73)

    # End wings and the 5.52 mm side-view housing outline.
    housing = (cq.Workplane("XY", origin=(0, 0, d.standoff.nom))
               .box(d.body_length.nom, d.body_width.nom, top, centered=(True, True, False))
               .edges("|Z").chamfer(0.13).val())
    end_flange = 1.48
    for x in (b.xmin - 0.02, b.xmax - end_flange):
        housing = housing.cut(cq.Solid.makeBox(end_flange + 0.04, 5.63, 1.10, (x, front - 0.05, 5.50)))
        housing = housing.cut(cq.Solid.makeBox(end_flange + 0.04, 5.63, 0.61, (x, front - 0.05, -0.01)))

    leads, leaves, names = [], [], []
    for pad in footprint.pads:
        x, y, name = pad.x_mm, pad.y_mm, pad.designator
        if name.startswith("MH"):
            peg = (cq.Workplane("XY", origin=(x, y, -1.00)).circle(0.40).extrude(1.45)
                   .edges("<Z").chamfer(0.09).val())
            housing = housing.cut(peg)
            model.add(peg, name=f"Locating peg {name}", color=nylon)
            continue
        entry = cq.Plane((x, front - 0.04, 4.16), (1, 0, 0), (0, -1, 0))
        chamfer = (cq.Workplane(entry).rect(1.60, 4.14).workplane(offset=-0.52)
                   .rect(0.99, 3.18).loft().val())
        chamber = cq.Workplane(entry).workplane(offset=-0.49).rect(0.99, 3.18).extrude(-3.80).val()
        key = cq.Solid.makeBox(0.55, 1.29, 0.34, (x - 0.275, front - 0.03, 5.96))
        housing = housing.cut(chamfer, chamber, key)
        # Rear solder tail turns into the bottom of the socket, where it joins the gold contact.
        outline = [(y - 0.10, -tail), (y + 0.10, -tail), (y + 0.10, 2.81), (y - 0.16, 3.22),
                   (0.62, 3.22), (0.62, 3.02), (y - 0.28, 3.02), (y - 0.10, 2.69)]
        pin = (cq.Workplane("YZ", origin=(x - 0.40, 0, 0)).polyline(outline).close().extrude(0.80)
               .edges("<Z and |Y").chamfer(0.075).val())
        spring_profile = [(0.62, 3.02), (-0.92, 3.15), (-1.88, 3.73), (-2.03, 4.46), (-1.80, 4.63),
                          (-1.62, 4.54), (-1.80, 4.35), (-1.67, 3.90), (-0.84, 3.37), (0.62, 3.22)]
        leaf = (cq.Workplane("YZ", origin=(x - 0.36, 0, 0)).polyline(spring_profile)
                .close().extrude(0.72).val())
        housing = housing.cut(pin, leaf)
        leads.append(pin)
        leaves.append(leaf)
        names.append(name)

    datum = cq.Solid.makeCylinder(0.17, 0.16, (footprint.pads[0].x_mm, rear - 0.96, top - 0.09))
    model.add(housing.cut(datum), name="Keyed right-angle battery socket housing", color=nylon)
    model.add(cq.Compound.makeCompound(leaves), name="Gold mating springs", color=gold)
    model.add(cq.Compound.makeCompound(leads), name="Tin through-hole solder tails", color=tin, designators=tuple(names))
