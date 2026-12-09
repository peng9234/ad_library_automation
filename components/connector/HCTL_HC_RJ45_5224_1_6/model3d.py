"""HC-RJ45-5224-1-6 unshielded jack, Rev A p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    body, dims = footprint.body_bounds, spec.package.dimensions
    rear, front = body.ymin, body.ymax
    top, tail = dims.body_height.nom, dims.tht_pin_tail_length.nom
    plastic, gold, tin = (0.12, 0.12, 0.13), (0.84, 0.65, 0.24), (0.74, 0.75, 0.73)

    # Lower mold flange is 15.20 wide; the front elevation calls out 14.55 above it.
    profile = [(-7.60, 0), (7.60, 0), (7.60, 1.15), (7.275, 1.55),
               (7.275, top), (-7.275, top), (-7.275, 1.55), (-7.60, 1.15)]
    housing = cq.Workplane("XZ", origin=(0, front, 0)).polyline(profile).close().extrude(front - rear).val()
    # 8P8C opening, stepped latch pocket and front latch relief.
    opening = [(-5.88, 13.55), (5.88, 13.55), (5.88, 6.60), (3.30, 6.60), (3.30, 5.51),
               (2.09, 5.51), (2.09, 4.95), (-2.09, 4.95), (-2.09, 5.51), (-3.30, 5.51),
               (-3.30, 6.60), (-5.88, 6.60)]
    aperture = cq.Workplane("XZ", origin=(0, front + 0.05, 0)).polyline(opening).close().extrude(11.7).val()
    latch = cq.Solid.makeBox(6.60, 1.22, 1.0, (-3.30, front - 1.12, 4.74))
    marker = cq.Solid.makeCylinder(0.23, 0.20, (-4.445, -7.09, top - 0.12))
    housing = housing.cut(aperture, latch, marker)

    springs, tails, names = [], [], []
    diameter = dims.tht_lead_diameter.nom
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if name.startswith("MH"):
            peg = (cq.Workplane("XY", origin=(x, y, -3.10)).circle(1.50).extrude(3.42)
                   .edges("<Z").chamfer(0.22).val())
            split = cq.Solid.makeBox(0.39, 3.2, 1.98, (x - 0.195, y - 1.6, -3.14))
            peg = peg.cut(split)
            housing = housing.cut(peg)
            model.add(peg, name=f"Split locating post {name}", color=plastic)
            continue
        pin = cq.Solid.makeCylinder(diameter / 2, tail + 2.15, (x, y, -tail))
        # Rear seat at the cavity ceiling and a cantilever curved inward into the plug path.
        finger = [(6.46, 13.86), (6.46, 13.40), (5.55, 13.38), (-0.33, 10.74),
                  (-1.15, 10.65), (-1.19, 10.97), (-0.36, 11.08), (5.47, 13.73)]
        spring = (cq.Workplane("YZ", origin=(x - diameter / 2, 0, 0)).polyline(finger)
                  .close().extrude(diameter).val())
        housing = housing.cut(pin, spring)
        springs.append(spring)
        tails.append(pin)
        names.append(name)

    model.add(housing, name="Stepped black modular jack housing", color=plastic)
    model.add(cq.Compound.makeCompound(springs), name="Eight angled gold spring contacts", color=gold)
    model.add(cq.Compound.makeCompound(tails), name="Tin through-hole tails", color=tin, designators=tuple(names))
