"""DB250S-3.5-2P-GY angled-entry spring clamp, Rev M0 p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, base = d.body_height.nom, d.standoff.nom
    gray, orange, tin, spring = (0.50, 0.51, 0.53), (0.92, 0.39, 0.10), (0.74, 0.75, 0.73), (0.60, 0.63, 0.65)

    # The sloping entry face and 0.60 x 0.50 tails are shown on the side elevation.
    side = [(b.ymin, base), (b.ymax, base), (b.ymax, top - 2.38), (b.ymax - 2.35, top),
            (b.ymin + 0.42, top), (b.ymin, top - 0.43)]
    housing = cq.Workplane("YZ", origin=(b.xmin, 0, 0)).polyline(side).close().extrude(d.body_length.nom).val()
    # Longitudinal recesses and flared dovetail profiles on the end faces.
    for y in (-3.83, 2.03):
        socket = [(b.xmin - 0.03, y - 0.25), (b.xmin + 0.46, y - 0.43),
                  (b.xmin + 0.46, y + 0.43), (b.xmin - 0.03, y + 0.25)]
        housing = housing.cut(cq.Workplane("XY", origin=(0, 0, 0.64)).polyline(socket)
                              .close().extrude(5.86).val())
        for offset in (-0.47, 0.47):
            groove = cq.Solid.makeBox(0.34, 0.24, 5.80, (b.xmax - 0.27, y + offset - 0.12, 0.66))
            housing = housing.cut(groove)

    axis = cq.Vector(0, -1, -1).normalized()
    for x in (-d.pitch.nom / 2, d.pitch.nom / 2):
        entry = cq.Vector(x, 4.55, top - 1.24)
        port = cq.Solid.makeCylinder(1.05, 4.55, entry, axis)
        lead_in = cq.Solid.makeCone(1.24, 1.05, 0.60, entry, axis)
        pocket = cq.Solid.makeBox(2.21, 2.30, 1.52, (x - 1.105, -2.30, top - 1.40))
        housing = housing.cut(port, lead_in, pocket)
        pusher = (cq.Workplane("XY", origin=(x, -1.15, top - 1.42))
                  .box(1.85, 1.82, 1.28, centered=(True, True, False)).edges("|Z").fillet(0.18).val())
        blade_slot = cq.Solid.makeBox(1.30, 0.36, 0.38, (x - 0.65, -1.33, top - 0.38))
        model.add(pusher.cut(blade_slot), name=f"Recessed clamp release {x:+g}", color=orange)
        clamp_plane = cq.Plane(entry + axis * 2.50, (1, 0, 0), axis)
        clip = (cq.Workplane(clamp_plane).rect(1.40, 1.13).rect(0.85, 0.64).extrude(0.25).val())
        model.add(clip, name=f"Spring clamp throat {x:+g}", color=spring)
    mark = cq.Solid.makeCylinder(0.17, 0.14, (-1.75, -3.08, top - 0.08))
    housing = housing.cut(mark)
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        tail = d.tht_pin_tail_length.nom
        lead = (cq.Workplane("XY", origin=(x, y, -tail)).box(0.60, 0.50, tail + 1.30,
                 centered=(True, True, False)).edges("<Z").chamfer(0.10).val())
        housing = housing.cut(lead)
        model.add(lead, name=f"Tin-plated solder pin {pad.designator}", color=tin, designator=pad.designator)
    model.add(housing, name="Angled-entry PA66 body with keyed end interlocks", color=gray)
