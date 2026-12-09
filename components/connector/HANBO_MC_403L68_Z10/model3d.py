"""MC-403L68-Z10 (Rev A4, PDF p. 2) right-angle USB-C, from the outline and section A-A."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims, body = spec.package.dimensions, footprint.body_bounds
    front, rear, top = body.ymin, body.ymax, dims.body_height.nom
    width = dims.body_length.nom
    steel, lcp = (0.67, 0.71, 0.75), (0.13, 0.13, 0.15)
    gold, tin = (0.84, 0.65, 0.24), (0.74, 0.75, 0.73)

    # The drawing gives an 8.34 x 2.56 mating bore and a 6.69-class tongue.
    mouth = cq.Plane((0, front, top / 2), (1, 0, 0), (0, -1, 0))
    shell = cq.Workplane(mouth).slot2D(width, top).extrude(front - rear).val()
    bore = cq.Workplane(mouth).workplane(offset=0.05).slot2D(8.34, 2.56).extrude(front - rear - 0.10).val()
    lip = (cq.Workplane(mouth).workplane(offset=0.01).slot2D(8.52, 2.73)
           .workplane(offset=-0.25).slot2D(8.34, 2.56).loft().val())
    shell = shell.cut(bore, lip)
    # A blind orientation dimple and two stamped retention windows break the top skin.
    marker = cq.Solid.makeCylinder(0.16, 0.15, (-2.75, 0.75, top - 0.09))
    spring_windows = [cq.Solid.makeBox(0.90, 0.48, 0.44, (x - 0.45, -1.03, top - 0.38))
                      for x in (-2.15, 2.15)]
    shell = shell.cut(marker, *spring_windows)

    rear_insert = (cq.Workplane(mouth).workplane(offset=front - rear + 0.85)
                   .slot2D(8.24, 2.47).extrude(-0.83).val())
    tongue_front, tongue_rear = front + 1.10, rear - 0.60
    tongue = (cq.Workplane("XY", origin=(0, (tongue_front + tongue_rear) / 2, top / 2 - 0.35))
              .box(6.66, tongue_rear - tongue_front, 0.70, centered=(True, True, False))
              .edges("|Z").fillet(0.23).val())
    insert = rear_insert.fuse(tongue).clean()

    tips, tails, stakes, tail_names, stake_names = [], [], [], [], []
    widths = (0.20, 0.20, 0.20, 0.20, 0.20, 0.20, 0.20, 0.20)
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if pad.hole_mm:
            # The tabs descend at the PCB slot centers and fold into the sides of the shield.
            gauge, length = 0.3, 0.75
            tab = (cq.Workplane("XY", origin=(x, y, -dims.tht_pin_tail_length.nom))
                   .box(gauge, length, dims.tht_pin_tail_length.nom + 0.41, centered=(True, True, False))
                   .edges("<Z").chamfer(0.06).val())
            root = cq.Solid.makeBox(gauge + 0.16, length, 0.43,
                                    (x - gauge / 2 - (0.16 if x > 0 else 0), y - length / 2, 0.36))
            stake = tab.fuse(root).clean()
            shell = shell.cut(stake)
            stakes.append(stake)
            stake_names.append(name)
            continue

        # The flat at Z=0 is centered on the land. The bend rises inward into the rear insert.
        width = widths[len(tails)]
        half = min(0.27, footprint.component_bounds.ymax - y)
        toe, heel = y + half, y - half
        profile = [(toe, 0), (heel, 0), (heel, 0.025), (heel - 0.13, 0.19), (heel - 0.50, 0.48),
                   (heel - 0.68, 0.48), (heel - 0.68, 0.62), (heel - 0.46, 0.62),
                   (heel + 0.03, 0.14), (toe, 0.14)]
        tail = cq.Workplane("YZ", origin=(x - width / 2, 0, 0)).polyline(profile).close().extrude(width).val()
        shell, insert = shell.cut(tail), insert.cut(tail)
        tails.append(tail)
        tail_names.append(name)
        # A and B denote opposite tongue faces. Contact pitch follows the A/B mating assignment.
        index = int(name[1:]) - 1
        blade_x = (-2.75 + 0.5 * index) * (1 if name[0] == "A" else -1)
        z = top / 2 + 0.35 if name[0] == "A" else top / 2 - 0.41
        tips.append(cq.Solid.makeBox(0.23, 2.72, 0.06, (blade_x - 0.115, tongue_front + 0.32, z)))

    model.add(shell, name="Stainless shell with flared mating lip", color=steel)
    model.add(insert, name="Rear insulator and recessed LCP tongue", color=lcp)
    model.add(cq.Compound.makeCompound(tails), name="Tin solder tails", color=tin, designators=tuple(tail_names))
    model.add(cq.Compound.makeCompound(stakes), name="Folded shield stakes", color=steel, designators=tuple(stake_names))
    model.add(cq.Compound.makeCompound(tips), name="Gold tongue blades", color=gold)
