"""Vishay VEML6030 with a cast optical cap, bonded die and plated LGA contacts."""

import cadquery as cq


def _box(width, length, height, x, y, base):
    return cq.Workplane("XY").box(width, length, height, centered=(True, True, False)).translate((x, y, base))


def _contact(terminal, number, substrate_base, substrate_top):
    x, y = terminal.x_mm, terminal.y_mm
    w, h = terminal.width_mm / 2, terminal.height_mm / 2
    side = 1 if x > 0 else -1
    outer, inner = x + side * w, x - side * w
    chamfer = 0.07 if number == "1" else 0.035
    outline = [
        (outer, y - h), (outer, y + h),
        (inner + side * 0.035, y + h), (inner, y + h - 0.035),
        (inner, y - h + chamfer), (inner + side * chamfer, y - h),
    ]
    pad = cq.Workplane("XY").polyline(outline).close().extrude(substrate_base).val()
    # The plating wraps up the plated half-hole visible along the package side.
    center = cq.Vector(outer, y, substrate_base)
    barrel = cq.Solid.makeCylinder(0.141, substrate_top - substrate_base, center)
    bore = cq.Solid.makeCylinder(0.118, substrate_top - substrate_base, center)
    half = _box(0.4, 0.4, substrate_top - substrate_base, outer - side * 0.2, y, substrate_base)
    wrap = barrel.cut(bore).intersect(half.val())
    return pad.fuse(wrap), barrel


def _bond_wire(start, end):
    start, end = cq.Vector(*start), cq.Vector(*end)
    curve = cq.Edge.makeBezier([
        start, start + cq.Vector(0, 0, 0.27), end + cq.Vector(0, 0, 0.29), end,
    ])
    cross_section = cq.Workplane(cq.Plane(origin=start, normal=curve.tangentAt(0))).circle(0.012)
    return cross_section.sweep(cq.Wire.assembleEdges([curve]), isFrenet=True).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    width, length, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    substrate_base = dims.standoff.nom
    substrate_top = substrate_base + dims.substrate_thickness.nom
    substrate = _box(width, length, dims.substrate_thickness.nom, 0, 0, substrate_base)
    cap = _box(width, length, top - substrate_top, 0, 0, substrate_top)
    cap = cap.edges(">Z").chamfer(0.025).val()
    die_height = 0.095
    die_top = substrate_top + die_height
    die = _box(0.90, 0.98, die_height, 0, 0, substrate_top).val()
    photosite = _box(0.55, 0.53, 0.014, 0.025, 0, die_top).val()
    pin1 = dims.physical_terminals["1"]
    index = cq.Solid.makeCylinder(0.09, 0.024, cq.Vector(pin1.x_mm - 0.15, pin1.y_mm, top - 0.024))

    recesses = []
    inserts = [die, photosite, index]
    for number, terminal in dims.physical_terminals.items():
        contact, recess = _contact(terminal, number, substrate_base, substrate_top)
        recesses.append(recess)
        model.add(contact, name=f"Gold LGA terminal {number}", designator=number)

        side = 1 if terminal.x_mm > 0 else -1
        finger_x, finger_y = side * 0.76, terminal.y_mm
        finger = _box(0.20, 0.20, 0.016, finger_x, finger_y, substrate_top).val()
        wire = _bond_wire((side * 0.375, finger_y * 0.52, die_top), (finger_x, finger_y, substrate_top + 0.016))
        inserts.extend((finger, wire))
        model.add(finger, name=f"Gold bond finger {number}", color=(0.91, 0.73, 0.36))
        model.add(wire, name=f"Gold bond wire {number}", color=(0.98, 0.80, 0.36))

    model.add(substrate.val().cut(*recesses), name="Dark LGA substrate")
    model.add(die, name="Silicon die", color=(0.25, 0.22, 0.37))
    model.add(photosite, name="Photodiode active area", color=(0.43, 0.36, 0.59))
    model.add(index, name="Flush top Pin 1 index", color=(0.45, 0.37, 0.29))
    cap_name = "Transparent optical resin"
    resin_rgb = (0.75, 0.83, 0.72)
    model.add(cap.cut(*inserts), name=cap_name, color=resin_rgb)
    # The shared model wrapper records RGB. Apply the optical alpha on the STEP assembly node.
    model.assembly.objects[cap_name].color = cq.Color(*resin_rgb, 0.28)
