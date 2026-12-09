"""XT30(2+2) PB-M keyed housing, split power contacts and square signal pins."""

import cadquery as cq


def build_model(spec, footprint, model):
    box, dims = footprint.body_bounds, spec.package.dimensions
    xl, xr, yb, yt = box.xmin, box.xmax, box.ymin, box.ymax
    top = dims.body_height.nom
    black, gold = (0.14, 0.14, 0.16), (0.85, 0.64, 0.22)

    def keyed(inset, bevel, z, height):
        left, right, bottom, upper = xl + inset, xr - inset, yb + inset, yt - inset
        profile = [(left, bottom + bevel), (left + bevel, bottom), (right, bottom),
                   (right, upper), (left + bevel, upper), (left, upper - bevel)]
        return cq.Workplane("XY", origin=(0, 0, z)).polyline(profile).close().extrude(height)

    housing = keyed(0, 1.12, 0, top).cut(keyed(0.65, 0.83, 2.65, top - 2.55))
    for side in (-1, 1):
        # Recess channels between ribs while leaving the outside envelope intact.
        for x in (-2.95, -1.96, 2.03, 3.02):
            groove = cq.Solid.makeBox(0.29, 0.32, 4.65, (x, side * (yt - 0.12) - (0.20 if side < 0 else 0), 1.46))
            housing = housing.cut(groove)
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if name in {"1", "2"}:
            # Outline and solder-tail height (p. 2) and PCB layout (p. 3) give the 2.50 mm tail and diameter.
            base = -dims.tht_pin_tail_length.nom
            tail_r = dims.tht_lead_diameter.nom / 2
            tail = cq.Solid.makeCylinder(tail_r, -base + 1.90, (x, y, base))
            step = cq.Solid.makeCone(0.80, 1.0, 0.50, (x, y, 1.90))
            pin = cq.Solid.makeCylinder(1.0, 5.48, (x, y, 2.40))
            tip = cq.Solid.makeCone(1.0, 0.83, 0.27, (x, y, 7.88))
            contact = tail.fuse(step, pin, tip).clean()
            slot_x = cq.Solid.makeBox(0.29, 2.40, 1.77, (x - 0.145, y - 1.20, 6.50))
            slot_y = cq.Solid.makeBox(2.40, 0.29, 1.77, (x - 1.20, y - 0.145, 6.50))
            contact = contact.cut(slot_x, slot_y)
        elif name in {"3", "4"}:
            # PCB layout (p. 3) gives the square section. Side elevation puts the tip above the power tips.
            w, l = 0.60, 0.60
            base = -2.25
            contact = (cq.Workplane("XY", origin=(x, y, base)).box(w, l, 6.83 - base, centered=(True, True, False))
                       .edges(">Z").chamfer(0.11)).val()
        else:
            raise ValueError(f"Unexpected XT30 pad designator: {name}")
        housing = housing.cut(contact)
        model.add(contact, name=f"Gold contact {name}", color=gold, designator=name)
    # PCB layout (p. 3) sets Pin 1 orientation. The modeled insert sits on the keyed shroud's solid ledge.
    mark_x = xl + 0.31
    mark = cq.Solid.makeCylinder(0.18, 0.06, (mark_x, 0, top - 0.06))
    model.add(housing.cut(mark), name="Keyed and ribbed shroud", color=black)
    model.add(mark, name="Pin 1 identification insert", color=(0.75, 0.75, 0.72))
