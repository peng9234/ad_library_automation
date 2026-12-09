"""NCD0603B1 blue chip LED, Nationstar FGH/BD-0053.01-15A, PDF page 2."""

import cadquery as cq

TIN = (0.77, 0.79, 0.80)
GOLD = (0.84, 0.63, 0.24)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    substrate_top, substrate_bottom = 0.28, 0.03
    substrate = cq.Solid.makeBox(length, width, substrate_top - substrate_bottom,
                                 cq.Vector(-length / 2, -width / 2, substrate_bottom))

    # The package terminal wraps the end of the substrate. A short outboard
    # seating strip retains the documented seating centroid.
    end, inner = length / 2, length / 2 - dims.lead_length.nom
    terminal = (
        cq.Workplane("XZ")
        .polyline([(end, 0), (end - 0.14, 0), (end - 0.14, 0.025),
                   (inner, 0.025), (inner, 0.08), (end - 0.045, 0.08),
                   (end - 0.045, 0.242), (end - 0.23, 0.242),
                   (end - 0.23, substrate_top), (end, substrate_top)])
        .close().extrude(dims.lead_width.nom / 2, both=True).val()
    )
    for pad in footprint.pads:
        contact = terminal.mirror("YZ") if pad.x_mm < 0 else terminal
        substrate = substrate.cut(contact)
        model.add(contact, name=f"tin wraparound termination {pad.designator}",
                  color=TIN, designator=pad.designator)
    model.add(substrate, name="ivory BT substrate", color=(0.88, 0.86, 0.77))

    cathode = cq.Solid.makeBox(0.30, 0.29, 0.024, cq.Vector(-0.36, -0.145, substrate_top))
    anode = cq.Solid.makeBox(0.21, 0.21, 0.024, cq.Vector(0.11, -0.105, substrate_top))
    die = cq.Solid.makeBox(0.12, 0.13, 0.045, cq.Vector(-0.26, -0.065, substrate_top + 0.024))
    bond_path = [(-0.19, 0.349), (-0.09, 0.50), (0.13, 0.43), (0.21, 0.304)]
    points = [cq.Vector(x, 0, z) for x, z in bond_path]
    path = cq.Wire.assembleEdges([cq.Edge.makeBezier(points)])
    profile = cq.Wire.makeCircle(0.012, points[0], path.tangentAt(0))
    bond = cq.Solid.sweep(profile, [], path, isFrenet=True).cut(anode, die)
    model.add(cathode, name="gold cathode die attach", color=GOLD)
    model.add(anode, name="gold anode bond pad", color=GOLD)
    model.add(bond, name="gold bond wire", color=GOLD)
    model.add(die, name="blue InGaN die", color=(0.18, 0.38, 0.78))

    band_spec = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_spec.size_mm, cq.Vector(*band_spec.origin_mm))
    # Keep the full-height inlay within the top flat of the optical lens.
    lens = (
        cq.Workplane("XY", origin=(0, 0, substrate_top))
        .box(1.00, width, top - substrate_top, centered=(True, True, False))
        .faces(">Z").edges().fillet(0.025).val()
    )
    name, tint = "translucent blue epoxy lens", (0.57, 0.78, 0.96)
    model.add(lens.cut(band, cathode, anode, die, bond), name=name, color=tint)
    # model.add records the preview RGB; the XCAF node supplies AP214 opacity.
    model.assembly.objects[name].color = cq.Color(*tint, 0.38)
    model.add(band, name="flush green cathode stripe", color=(0.08, 0.57, 0.21))
