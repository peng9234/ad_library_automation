"""Top-port GSA4030H10-F26-4P, INGHAi, PDF pages 5 and 7."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    plating, substrate_top = 0.05, 0.30
    substrate = cq.Solid.makeBox(length, width, substrate_top - plating,
                                 cq.Vector(-length / 2, -width / 2, plating))
    model.add(substrate, name="dark green FR4 substrate")
    for index, pad in enumerate(footprint.pads, 1):
        contact = cq.Solid.makeBox(pad.width_mm, pad.height_mm, plating,
                                   cq.Vector(pad.x_mm - pad.width_mm / 2,
                                             pad.y_mm - pad.height_mm / 2, 0))
        model.add(contact, name=f"gold contact {pad.designator} position {index}",
                  designator=pad.designator)

    cap_length, cap_width = 2.85, 3.85
    cap = (
        cq.Workplane("XY", origin=(0, 0, substrate_top))
        .box(cap_length, cap_width, top - substrate_top, centered=(True, True, False))
        .edges("|Z").fillet(0.25).faces(">Z").edges().fillet(0.06).val()
    )
    cavity = (
        cq.Workplane("XY", origin=(0, 0, substrate_top - 0.01))
        .box(cap_length - 0.20, cap_width - 0.20, top - substrate_top - 0.11,
             centered=(True, True, False))
        .edges("|Z").fillet(0.15).val()
    )
    port_x, port_y = 0.0, 0.58
    roof_bottom = top - 0.12
    bore = cq.Solid.makeCylinder(0.325, 0.16, cq.Vector(port_x, port_y, roof_bottom - 0.02))
    mark_x, mark_y = 1.05, -1.55
    mark_base = top - 0.035
    marker = cq.Solid.makeCylinder(0.12, 0.035, cq.Vector(mark_x, mark_y, mark_base))
    dot = cq.Solid.makeCylinder(0.106, 0.006, cq.Vector(mark_x, mark_y, mark_base))
    model.add(cap.cut(cavity, bore, marker), name="filleted nickel silver shield with open top port",
              color=(0.66, 0.69, 0.71))
    model.add(dot, name="pin 1 laser dot at recess floor", color=(0.26, 0.28, 0.29))

    # Perforations represent the acoustic screen under the shield opening.
    screen = cq.Solid.makeCylinder(0.385, 0.028, cq.Vector(port_x, port_y, roof_bottom - 0.028))
    holes = [
        cq.Solid.makeCylinder(0.025, 0.06, cq.Vector(port_x + i * 0.09,
                                                    port_y + j * 0.09, roof_bottom - 0.042))
        for i in range(-3, 4) for j in range(-3, 4) if i * i + j * j <= 9
    ]
    model.add(screen.cut(*holes), name="recessed perforated acoustic screen", color=(0.09, 0.10, 0.11))
