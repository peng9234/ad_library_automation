"""AUGO-B01M-R1 10P battery plug, Rev 01 p. 1, 4.20 mm blade option."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, base = d.body_height.nom, d.standoff.nom
    tip = top + spec.package.custom_tht_upper_length_mm
    tail = d.tht_pin_tail_length.nom
    lcp, gold, tin = (0.19, 0.20, 0.21), (0.85, 0.65, 0.24), (0.74, 0.75, 0.73)

    # Molded open blade carrier. The 1.60 mm underside relief leaves narrow seating rails.
    body = (cq.Workplane("XY", origin=(0, 0, base))
            .box(d.body_length.nom, d.body_width.nom, top - base, centered=(True, True, False))
            .edges("|Z").chamfer(0.17).val())
    underside = cq.Solid.makeBox(d.body_length.nom + 0.12, 1.60, 0.32, (b.xmin - 0.06, -0.80, -0.02))
    body = body.cut(underside)
    for x in (b.xmin + 0.52, b.xmax - 0.52):
        key = cq.Solid.makeBox(0.58, 0.46, 1.09, (x - 0.29, b.ymin - 0.04, top - 0.85))
        body = body.cut(key)

    blades, tails, names = [], [], []
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        # The barrel shank is 0.60 x 0.50. The formed barb flares below the board.
        profile = [(-0.20, -tail), (0.20, -tail), (0.445, -2.11), (0.445, -1.43), (0.25, -1.12),
                   (0.25, 1.16), (-0.25, 1.16), (-0.25, -1.12), (-0.445, -1.43), (-0.445, -2.11)]
        pin = cq.Workplane("YZ", origin=(x - 0.30, y, 0)).polyline(profile).close().extrude(0.60).val()
        # The physical blade broadens to 2.37 mm and has a chamfered insertion tip.
        profile = [(-0.25, 1.16), (0.25, 1.16), (1.185, 1.68), (1.185, tip - 0.53),
                   (0.86, tip), (-0.86, tip), (-1.185, tip - 0.53), (-1.185, 1.68)]
        blade = cq.Workplane("YZ", origin=(x - 0.30, y, 0)).polyline(profile).close().extrude(0.60).val()
        seat = cq.Solid.makeBox(1.02, 2.77, 0.22, (x - 0.51, y - 1.385, top - 0.17))
        body = body.cut(pin, blade, seat)
        tails.append(pin)
        blades.append(blade)
        names.append(pad.designator)

    marker = cq.Solid.makeCylinder(0.24, 0.14, (-12.60, 1.20, top - 0.08))
    model.add(body.cut(marker), name="Keyed nylon blade carrier", color=lcp)
    model.add(cq.Compound.makeCompound(blades), name="Gold 4.20 mm mating blades", color=gold)
    model.add(cq.Compound.makeCompound(tails), name="Tin retention-barb solder tails", color=tin,
              designators=tuple(names))
