"""Bottom-port GSA3526H10-B26-4P, INGHAi Rev. A, PDF pages 8 and 9."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    plating, substrate_top = 0.05, 0.292
    substrate = cq.Solid.makeBox(length, width, substrate_top - plating,
                                 cq.Vector(-length / 2, -width / 2, plating))
    ring, = footprint.annular_rings
    port_xy = (ring.x_mm, ring.y_mm)
    # The plated annulus and the smaller acoustic bore through the substrate
    # have different IDs in the mechanical drawing.
    acoustic_bore = cq.Solid.makeCylinder(0.1625, substrate_top, cq.Vector(*port_xy, 0))
    gold_ring = (
        cq.Workplane("XY", origin=(*port_xy, 0))
        .circle(ring.outer_diameter_mm / 2).circle(ring.inner_diameter_mm / 2)
        .extrude(plating).val()
    )
    model.add(substrate.cut(acoustic_bore), name="dark green FR4 with open acoustic bore")
    model.add(gold_ring, name="hollow gold acoustic ground ring", designator=ring.designator)

    for pad in footprint.pads:
        if pad.hole_mm or pad.designator == ring.designator:
            continue
        contact = cq.Solid.makeBox(pad.width_mm, pad.height_mm, plating,
                                   cq.Vector(pad.x_mm - pad.width_mm / 2,
                                             pad.y_mm - pad.height_mm / 2, 0))
        model.add(contact, name=f"gold contact {pad.designator}", designator=pad.designator)

    # The lid encloses a cavity open to the bottom port via the substrate.
    cap_length, cap_width = 2.244, 3.094
    cap = (
        cq.Workplane("XY", origin=(0, 0, substrate_top))
        .box(cap_length, cap_width, top - substrate_top, centered=(True, True, False))
        .edges("|Z").fillet(0.23).faces(">Z").edges().fillet(0.055).val()
    )
    cavity = (
        cq.Workplane("XY", origin=(0, 0, substrate_top - 0.01))
        .box(cap_length - 0.18, cap_width - 0.18, top - substrate_top - 0.08,
             centered=(True, True, False))
        .edges("|Z").fillet(0.15).val()
    )
    marker = cq.Solid.makeCylinder(0.13, 0.035, cq.Vector(-0.48, 0.88, top - 0.035))
    dot = cq.Solid.makeCylinder(0.117, 0.006, cq.Vector(-0.48, 0.88, top - 0.035))
    model.add(cap.cut(cavity, marker), name="filleted nickel silver EMI shield", color=(0.66, 0.69, 0.71))
    model.add(dot, name="pin 1 laser dot at recess floor", color=(0.26, 0.28, 0.29))
