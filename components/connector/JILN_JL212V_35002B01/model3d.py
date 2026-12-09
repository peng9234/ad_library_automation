"""JL212V-35002B01 vertical JILN spring clamp, Rev A0 p. 1."""

import cadquery as cq


def build_model(spec, footprint, model):
    b, d = footprint.body_bounds, spec.package.dimensions
    top, molded_top, base = d.body_height.nom, 12.30, d.standoff.nom
    plastic, button = (0.19, 0.19, 0.20), (0.88, 0.88, 0.85)
    tin, spring = (0.73, 0.75, 0.74), (0.57, 0.60, 0.63)
    body = (cq.Workplane("XY", origin=(0, 0, base))
            .box(d.body_length.nom, d.body_width.nom, molded_top - base, centered=(True, True, False))
            .edges("|Z").chamfer(0.16).val())
    # End interlock profile and undercuts. The right-hand grooves leave a male rib between them.
    for y in (-2.66, 2.64):
        shape = [(b.xmin - 0.05, y - 0.23), (b.xmin + 0.42, y - 0.41),
                 (b.xmin + 0.42, y + 0.41), (b.xmin - 0.05, y + 0.23)]
        mortise = cq.Workplane("XY", origin=(0, 0, base + 0.58)).polyline(shape).close().extrude(10.65).val()
        body = body.cut(mortise)
        for dy in (-0.45, 0.45):
            body = body.cut(cq.Solid.makeBox(0.32, 0.24, 10.56, (b.xmax - 0.27, y + dy - 0.12, base + 0.65)))

    # The top view shows separate wire and pusher rows. The white pushers have screwdriver saddles.
    for x in (-d.pitch.nom / 2, d.pitch.nom / 2):
        wire_y, release_y = -1.75, 1.90
        tunnel = cq.Solid.makeBox(2.20, 2.25, 4.90, (x - 1.10, wire_y - 1.125, molded_top - 4.72))
        lead_in = cq.Solid.makeCone(0.93, 1.27, 0.63, (x, wire_y, molded_top - 0.55))
        pusher_bore = cq.Solid.makeBox(2.82, 2.45, 1.90, (x - 1.41, release_y - 1.225, molded_top - 1.78))
        body = body.cut(tunnel, lead_in, pusher_bore)
        pusher = (cq.Workplane("XY", origin=(x, release_y, molded_top - 1.22))
                  .box(2.48, 2.08, top - molded_top + 1.22, centered=(True, True, False))
                  .edges("|Z").fillet(0.18).val())
        saddle = cq.Solid.makeBox(1.25, 2.10, 0.55, (x - 0.625, release_y - 1.05, top - 0.45))
        # Fixed end guides extend alongside the white pusher to the working envelope.
        guide_x = b.xmin + 0.18 if x < 0 else b.xmax - 0.62
        guide = cq.Solid.makeBox(0.44, 2.53, top - molded_top + 0.45,
                                  (guide_x, release_y - 1.265, molded_top - 0.45))
        body = body.fuse(guide).clean()
        if x < 0:
            end_mark = cq.Solid.makeCylinder(0.12, 0.16, (x - 0.91, release_y, top - 0.10))
            pusher = pusher.cut(end_mark)
            # The audited datum is bottom-left in PCB view, on the fixed wire-side guide.
            datum = cq.Solid.makeBox(0.58, 0.98, top - molded_top + 0.27,
                                     (b.xmin + 0.15, -2.95, molded_top - 0.27))
            marker = cq.Solid.makeCylinder(0.13, 0.16, (b.xmin + 0.44, -2.45, top - 0.10))
            body = body.fuse(datum.cut(marker)).clean()
        model.add(pusher.cut(saddle), name=f"Recessed white release lever {x:+g}", color=button)
        leaf = (cq.Workplane("XY", origin=(x, wire_y, molded_top - 2.33))
                .rect(1.87, 1.82).rect(1.07, 0.98).extrude(0.29).val())
        model.add(leaf, name=f"Metal spring cage {x:+g}", color=spring)

    # Two independent physical solder terminals per pole share the existing designator.
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        tail = d.tht_pin_tail_length.nom
        lead = (cq.Workplane("XY", origin=(x, y, -tail)).box(0.80, 0.40, tail + 1.20,
                 centered=(True, True, False)).edges("<Z").chamfer(0.12).val())
        body = body.cut(lead)
        model.add(lead, name=f"Tin solder terminal {pad.designator} at {y:+g}", color=tin, designator=pad.designator)
    model.add(body, name="Keyed PA66 spring terminal housing", color=plastic)
