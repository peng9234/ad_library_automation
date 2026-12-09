"""BX-PM2.54-1-22PY female socket strip, Rev A p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, base, tail = d.body_height.nom, d.standoff.nom, d.tht_pin_tail_length.nom
    plastic, gold, tin = (0.14, 0.14, 0.16), (0.85, 0.67, 0.25), (0.73, 0.75, 0.73)
    housing = (cq.Workplane("XY", origin=(0, 0, base))
               .box(d.body_length.nom, d.body_width.nom, top - base, centered=(True, True, False))
               .edges("|Z").chamfer(0.12).val())
    bottom_channel = cq.Solid.makeBox(d.body_length.nom + 0.04, 0.76, 0.42,
                                     (b.xmin - 0.02, -0.38, -0.02))
    housing = housing.cut(bottom_channel)

    apertures, tails, springs, names = [], [], [], []
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        # Twenty-two square sockets have a tapered lead-in and two resilient gold beams.
        lead_in = (cq.Workplane("XY", origin=(x, y, top - 0.44)).rect(0.92, 0.92)
                   .workplane(offset=0.46).rect(1.66, 1.66).loft().val())
        well = cq.Solid.makeBox(0.92, 1.54, top - 1.98, (x - 0.46, y - 0.77, 1.55))
        square_neck = cq.Solid.makeBox(0.92, 0.92, 0.57, (x - 0.46, y - 0.46, top - 0.98))
        solder = (cq.Workplane("XY", origin=(x, y, -tail)).box(0.64, 0.40, tail + 1.74,
                   centered=(True, True, False)).edges("<Z").chamfer(0.11).val())
        roots = cq.Solid.makeBox(0.64, 1.25, 0.25, (x - 0.32, y - 0.625, 1.74))
        for s in (-1, 1):
            profile = [(0.60, 1.85), (0.44, 1.85), (0.44, 3.34), (0.19, 5.81), (0.40, 7.25),
                       (0.53, 7.28), (0.34, 5.81), (0.60, 3.35)]
            leaf = (cq.Workplane("YZ", origin=(x - 0.32, y, 0))
                    .polyline([(s * v, z) for v, z in profile]).close().extrude(0.64).val())
            roots = roots.fuse(leaf).clean()
        apertures.extend((lead_in, well, square_neck, solder))
        tails.append(solder)
        springs.append(roots)
        names.append(pad.designator)
    marker = cq.Solid.makeCylinder(0.16, 0.18, (b.xmin + 0.36, 0, top - 0.11))
    housing = housing.cut(*apertures, marker)
    model.add(housing, name="22-position keyed square socket housing", color=plastic)
    model.add(cq.Compound.makeCompound(springs), name="Gold twin-beam female contacts", color=gold)
    model.add(cq.Compound.makeCompound(tails), name="Tin 0.64 x 0.40 through-hole tails", color=tin,
              designators=tuple(names))
