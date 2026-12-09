"""MC-107DMS rack shell, insulating insert, stamped tabs and signal tails."""

import cadquery as cq


def build_model(spec, footprint, model):
    box, dims = footprint.body_bounds, spec.package.dimensions
    front, rear = box.ymin, box.ymax
    height, width = dims.body_height.nom, dims.body_length.nom
    steel, lcp, gold = (0.65, 0.70, 0.74), (0.15, 0.15, 0.17), (0.85, 0.65, 0.24)
    # Section dimensions called out for the mating opening, with a nominal sheet gauge.
    shell_height, sheet = 3.16, 0.16
    mouth = cq.Plane((0, front, shell_height / 2), (1, 0, 0), (0, -1, 0))
    flare = (cq.Workplane(mouth).slot2D(width, shell_height).workplane(offset=-0.28)
             .slot2D(width - 0.08, shell_height - 0.06).loft())
    barrel = (cq.Workplane(mouth).workplane(offset=-0.28).slot2D(width - 0.08, shell_height)
              .extrude(front + 0.28 - rear))
    throat = (cq.Workplane(mouth).workplane(offset=0.05)
              .slot2D(width - 2 * sheet, shell_height - 2 * sheet).extrude(front - rear - 0.1))
    shell = flare.union(barrel).cut(throat)
    for x in (-1.65, 1.65):
        spring = (cq.Workplane("XY", origin=(x, -0.85, shell_height - 0.10))
                  .slot2D(1.32, 0.59, 90).extrude(height - shell_height + 0.10))
        shell = shell.union(spring)
    # Rev A4 p. 1 pin assignment sets the orientation. The emboss and recess are modeled details.
    marker_x, marker_y, marker_radius = -2.75, 0.75, 0.16
    emboss = cq.Solid.makeCylinder(marker_radius + 0.17, 0.17, (marker_x, marker_y, height - 0.17))
    recess = cq.Solid.makeCylinder(marker_radius, 0.23, (marker_x, marker_y, height - 0.12))
    shell = shell.union(emboss).cut(recess)

    insert = (cq.Workplane(mouth).workplane(offset=front - rear + 0.64)
              .slot2D(width - 0.42, shell_height - 0.38).extrude(-0.62))
    tongue = (cq.Workplane("XY", origin=(0, (front + rear) / 2 + 0.49, 1.16))
              .box(width - 2.42, rear - front - 1.9, 0.78, centered=(True, True, False)).edges("|Z").fillet(0.25))
    insert = insert.union(tongue)
    for pad in footprint.pads:
        name, x, y = pad.designator, pad.x_mm, pad.y_mm
        if name in {"MP1", "MP2", "MP3", "MP4"}:
            # Rev A4 p. 1 outline and plated slots locate the 0.90 mm tails. Stake section is nominal.
            w, l, h = 0.30, 0.75, 1.10
            z0 = -dims.tht_pin_tail_length.nom
            tab = cq.Workplane("XY", origin=(x, y, z0)).box(w, l, h, centered=(True, True, False))
            shoulder_width = w + 0.44
            shoulder_x = x - w / 2 - (0.44 if x > 0 else 0)
            shoulder = cq.Solid.makeBox(shoulder_width, l + 0.23, 0.53,
                                        (shoulder_x, y - (l + 0.23) / 2, 0.10))
            tab = tab.union(shoulder)
            shell = shell.cut(tab)
            model.add(tab, name=f"Shell stake {name}", color=steel, designator=name)
        elif name in {"MH1", "MH2"}:
            # Rev A4 p. 1 outline and PCB layout locate the pegs. Include the modeled shoulder overlap.
            z0, radius, peg_height = -0.45, 0.25, 0.57
            peg = (cq.Workplane("XY", origin=(x, y, z0)).circle(radius)
                   .extrude(peg_height + 0.27).edges("<Z").chamfer(0.07))
            shell = shell.cut(peg)
            model.add(peg, name=f"Locator {name}", color=lcp, designator=name)
        else:
            # Rev A4 p. 1 recommended PCB layout sets the centers. Use the verified nominal tail section.
            w, l, h = 0.20, 0.07, 0.15
            toe, heel = y + l / 2, y - l / 2
            profile = [(toe, 0), (heel, 0), (heel - 0.15, 0.18), (heel - 0.40, 0.49),
                       (heel - 0.79, 0.49), (heel - 0.79, 0.49 + h),
                       (heel - 0.33, 0.49 + h), (heel + 0.06, h), (toe, h)]
            lead = cq.Workplane("YZ", origin=(x - w / 2, 0, 0)).polyline(profile).close().extrude(w)
            shell, insert = shell.cut(lead), insert.cut(lead)
            model.add(lead, name=f"Solder tail {name}", color=gold, designator=name)
            strip_length = 1.72
            for side, z in (("top", 1.94), ("bottom", 1.10)):
                strip = cq.Solid.makeBox(w * 0.78, strip_length, 0.06, (x - w * 0.39, front + 1.56, z))
                model.add(strip, name=f"Mating contact {side} {name}", color=gold)
    model.add(shell, name="Flared stainless shield", color=steel)
    model.add(insert, name="LCP tongue and rear insert", color=lcp)
