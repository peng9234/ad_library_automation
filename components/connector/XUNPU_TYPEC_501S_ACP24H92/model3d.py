"""TYPEC-501S-ACP24H92 upright USB-C receptacle, based on Rev A, pp. 1?2."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims, body = spec.package.dimensions, footprint.body_bounds
    top, tail = dims.body_height.nom, dims.tht_pin_tail_length.nom
    steel, lcp = (0.66, 0.70, 0.74), (0.13, 0.13, 0.15)
    gold, tin = (0.85, 0.66, 0.25), (0.74, 0.75, 0.73)
    port_width, port_depth, insertion = dims.body_length.nom, dims.body_width.nom, 4.95

    def stadium(width, depth, z, height):
        return cq.Workplane("XY", origin=(0, 0, z)).slot2D(width, depth).extrude(height).val()

    shell = stadium(port_width, port_depth, 0, top)
    flanges = []
    # The case flanges roll outward where the four shield tabs are stamped.
    for side in (-1, 1):
        extent = footprint.component_bounds.ymax if side > 0 else -footprint.component_bounds.ymin
        for x in (-2.40, 2.40):
            flange = (cq.Workplane("XY", origin=(x, side * (extent - 0.37), 0.20))
                      .box(1.35, 0.74, 0.37, centered=(True, True, False)).edges("|Z").chamfer(0.10).val())
            flanges.append(flange.cut(shell))

    inner_width, inner_depth = 8.34, 2.56
    # Through-shell lining starts at the (recessed) rear insulator; the lip has a shallow lead-in.
    bore = stadium(inner_width, inner_depth, -0.02, top + 0.08)
    flare = (cq.Workplane("XY", origin=(0, 0, top - 0.20)).slot2D(inner_width, inner_depth)
             .workplane(offset=0.24).slot2D(8.52, 2.74).loft().val())
    side = 1
    marker = cq.Solid.makeCylinder(0.085, 0.18, (-side * 2.39, side * (port_depth / 2 - 0.14), top - 0.09))
    windows = [cq.Solid.makeBox(0.68, 0.38, 0.65, (x - 0.34, port_depth / 2 - 0.34, 0.80))
               for x in (-1.69, 1.69)]
    shell = shell.cut(bore, flare, marker, *windows)

    seat = top - insertion
    insulator = stadium(8.24, 2.47, 0.14, seat)
    tongue = (cq.Workplane("XY", origin=(0, 0, seat))
              .box(6.65, 0.70, top - seat - 0.72, centered=(True, True, False))
              .edges("|Z").fillet(0.14).val())
    insulator = insulator.fuse(tongue).clean()

    tails, blades, stakes, tail_names = [], [], [], []
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        side = 1 if y > 0 else -1
        if name.startswith("MH"):
            peg = (cq.Workplane("XY", origin=(x, y, -0.45)).circle(0.25)
                   .extrude(0.45 + 0.44).edges("<Z").chamfer(0.08).val())
            shell, insulator = shell.cut(peg), insulator.cut(peg)
            model.add(peg, name=f"Molded locating post {name}", color=lcp)
        elif name.startswith("MP"):
            # The normal tabs fold inward from the measured outer envelope; the DSL stakes sit below the fixing wings.
            outer = abs(y)
            inside = outer - 0.21
            anchor = 1.33
            profile = [(outer, -tail), (inside, -tail), (inside, 0.23), (anchor, 0.43),
                       (anchor, 0.71), (outer - 0.09, 0.55), (outer, 0.31)]
            stake = (cq.Workplane("YZ", origin=(x - 0.5 / 2, 0, 0))
                     .polyline([(side * v, z) for v, z in profile]).close().extrude(0.5)
                     .edges("<Z").chamfer(0.058).val())
            shell, insulator = shell.cut(stake), insulator.cut(stake)
            flanges = [flange.cut(stake) for flange in flanges]
            stakes.append(stake)
        else:
            heel = abs(y) - 0.16
            profile = [(abs(y) + 0.16, 0), (heel, 0), (heel, 0.025), (heel - 0.16, 0.22), (0.33, 0.51),
                       (0.33, 0.65), (heel + 0.01, 0.39), (heel + 0.05, 0.14), (abs(y) + 0.16, 0.14)]
            metal = (cq.Workplane("YZ", origin=(x - 0.10, 0, 0))
                     .polyline([(side * v, z) for v, z in profile]).close().extrude(0.20).val())
            shell, insulator = shell.cut(metal), insulator.cut(metal)
            tails.append(metal)
            tail_names.append(name)
            blades.append(cq.Solid.makeBox(0.20, 0.06, insertion - 1.18,
                                           (x - 0.10, 0.35 if side > 0 else -0.41, seat + 0.26)))

    model.add(cq.Compound.makeCompound(flanges), name="Flared board-side shield flanges", color=steel)
    model.add(shell, name="Stainless shield with flared mouth", color=steel)
    model.add(insulator, name="LCP tongue and rear insulator", color=lcp)
    model.add(cq.Compound.makeCompound(tails), name="Tin SMT solder tails", color=tin, designators=tuple(tail_names))
    model.add(cq.Compound.makeCompound(blades), name="Gold tongue contacts", color=gold)
    model.add(cq.Compound.makeCompound(stakes), name="Folded shield stakes", color=steel)
