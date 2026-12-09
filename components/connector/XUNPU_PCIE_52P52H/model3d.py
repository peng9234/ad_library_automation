"""PCIE-52P52H Mini PCIe socket, Rev A p. 1 mechanical and PCB views."""

import cadquery as cq


def build_model(spec, footprint, model):
    body, dims = footprint.body_bounds, spec.package.dimensions
    top, front, rear = dims.body_height.nom, body.ymax, body.ymin
    lcp, gold, steel = (0.13, 0.13, 0.15), (0.84, 0.65, 0.24), (0.68, 0.71, 0.73)

    # The 28.30 mm base flares into the 29.90 mm hold-down ears.
    housing = (cq.Workplane("XY", origin=(0, (front + rear) / 2, 0))
               .box(28.30, front - rear, top, centered=(True, True, False)).edges("|Z").chamfer(0.23).val())
    for x in (-14.35, 14.35):
        ear = (cq.Workplane("XY", origin=(x, -1.40, 0))
               .box(1.20, 4.30, 1.62, centered=(True, True, False)).edges("|Z").chamfer(0.20).val())
        housing = housing.fuse(ear).clean()

    # The card edge enters below the top lip. Retain the asymmetrical web between the two slots.
    slot_section = [(front + 0.06, 2.77), (front - 0.50, 2.99), (-1.15, 2.99), (-1.15, 4.12),
                    (front - 0.55, 4.12), (front + 0.06, 4.44)]
    for left, right in ((-12.23, -5.45), (-2.58, 12.23)):
        slot = (cq.Workplane("YZ", origin=(left, 0, 0)).polyline(slot_section)
                .close().extrude(right - left).val())
        housing = housing.cut(slot)
    marker = cq.Solid.makeCylinder(0.18, 0.17, (-11.80, -3.10, top - 0.11))
    housing = housing.cut(marker)

    tails, springs, names = [], [], []
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if name.startswith("MH"):
            r = 0.675 if name == "MH1" else 0.425
            peg = (cq.Workplane("XY", origin=(x, y, -0.60)).circle(r).extrude(0.90)
                   .edges("<Z").chamfer(0.12).val())
            housing = housing.cut(peg)
            model.add(peg, name=f"Polarized locating peg {name}", color=lcp)
        elif name.startswith("MP"):
            side = 1 if x > 0 else -1
            outline = [(14.95, 0), (14.34, 0), (14.34, 0.17), (14.65, 0.33),
                       (14.65, 1.38), (13.79, 1.38), (13.79, 1.61), (14.95, 1.61)]
            anchor = (cq.Workplane("XZ", origin=(0, y + 0.75, 0))
                      .polyline([(side * u, z) for u, z in outline]).close().extrude(1.50).val())
            housing = housing.cut(anchor)
            model.add(anchor, name=f"Stainless hold-down {name}", color=steel)
        else:
            side = 1 if y > 0 else -1
            # Rear row reaches the -4.58 mm terminal-span edge. It sits under the staggered contact row.
            toe = abs(footprint.component_bounds.ymin) if side < 0 else 4.10
            heel = 2 * abs(y) - toe
            section = [(toe, 0), (heel, 0), (heel, 0.025), (heel - 0.31, 0.28), (heel - 0.41, 0.72),
                       (heel - 0.25, 0.74), (heel - 0.14, 0.35), (heel + 0.08, 0.15), (toe, 0.15)]
            tail = (cq.Workplane("YZ", origin=(x - 0.075, 0, 0))
                    .polyline([(side * u, z) for u, z in section]).close().extrude(0.15).val())
            z, bend = (3.04, 0.26) if side > 0 else (4.04, -0.26)
            crown = [(-1.46, z), (2.60, z), (3.25, z + bend), (3.58, z + bend * 0.80)]
            leaf = crown + [(u, v - 0.10) for u, v in reversed(crown)]
            finger = (cq.Workplane("YZ", origin=(x - 0.075, 0, 0)).polyline(leaf)
                      .close().extrude(0.15).val())
            tails.append(tail)
            names.append(name)
            springs.append(finger)
    housing = housing.cut(*tails, *springs)
    model.add(housing, name="Keyed black housing and mounting ears", color=lcp)
    model.add(cq.Compound.makeCompound(springs), name="Staggered gold card contacts", color=gold)
    model.add(cq.Compound.makeCompound(tails), name="Staggered gold SMT solder tails", color=gold, designators=tuple(names))
