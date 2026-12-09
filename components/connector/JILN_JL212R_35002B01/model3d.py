"""JL212R-35002B01 horizontal JILN spring clamp, Rev A0 p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, front, base = d.body_height.nom, b.ymax, d.standoff.nom
    face = front - 1.50
    plastic, button = (0.19, 0.19, 0.20), (0.87, 0.87, 0.84)
    tin, spring = (0.73, 0.75, 0.74), (0.58, 0.61, 0.64)

    # The drawing gives 12.30 mm to the face and 13.80 mm to the full pusher envelope.
    housing = (cq.Workplane("XY", origin=(0, (b.ymin + face) / 2, base))
               .box(d.body_length.nom, face - b.ymin, top - base, centered=(True, True, False))
               .edges("|Z").chamfer(0.19).val())
    for x in (b.xmin + 0.18, b.xmax - 0.71):
        guard = cq.Solid.makeBox(0.53, 1.84, 2.32, (x, face - 0.34, 1.18))
        housing = housing.fuse(guard).clean()
    for y in (-4.74, 1.17):
        notch = [(b.xmin - 0.05, y - 0.25), (b.xmin + 0.45, y - 0.45),
                 (b.xmin + 0.45, y + 0.45), (b.xmin - 0.05, y + 0.25)]
        socket = cq.Workplane("XY", origin=(0, 0, 0.82)).polyline(notch).close().extrude(6.86).val()
        housing = housing.cut(socket)
        for dy in (-0.45, 0.45):
            housing = housing.cut(cq.Solid.makeBox(0.36, 0.25, 6.78, (b.xmax - 0.29, y + dy - 0.125, 0.87)))

    for x in (-d.pitch.nom / 2, d.pitch.nom / 2):
        tunnel = cq.Solid.makeBox(2.33, 5.40, 2.91, (x - 1.165, face - 5.32, 4.07))
        lead_in = cq.Solid.makeCone(1.36, 1.02, 0.67, (x, face + 0.07, 5.52), (0, -1, 0))
        pusher_bore = cq.Solid.makeBox(2.84, 1.81, 2.50, (x - 1.42, face - 1.70, 1.06))
        housing = housing.cut(tunnel, lead_in, pusher_bore)
        pusher = (cq.Workplane("XY", origin=(x, face + 0.32, 1.26)).box(2.48, 2.36, 1.99,
                  centered=(True, True, False)).edges("|Z").fillet(0.19).val())
        saddle = cq.Solid.makeBox(1.20, 0.45, 2.03, (x - 0.60, front - 0.36, 1.24))
        model.add(pusher.cut(saddle), name=f"White recessed release lever {x:+g}", color=button)
        cage_plane = cq.Plane((x, face - 2.2, 5.52), (1, 0, 0), (0, -1, 0))
        cage = cq.Workplane(cage_plane).rect(1.95, 2.32).rect(1.12, 1.38).extrude(0.24).val()
        model.add(cage, name=f"Spring cage {x:+g}", color=spring)

    marker = cq.Solid.makeCylinder(0.16, 0.16, (-1.75, -5.20, top - 0.09))
    housing = housing.cut(marker)
    for pad in footprint.pads:
        x, y, tail = pad.x_mm, pad.y_mm, d.tht_pin_tail_length.nom
        lead = (cq.Workplane("XY", origin=(x, y, -tail)).box(0.80, 0.40, tail + 1.20,
                 centered=(True, True, False)).edges("<Z").chamfer(0.12).val())
        housing = housing.cut(lead)
        model.add(lead, name=f"Tin through-hole terminal {pad.designator}", color=tin, designator=pad.designator)
    model.add(housing, name="Side-entry PA66 body with end interlocks", color=plastic)
