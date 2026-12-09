"""Belling SOT-223 mold and formed tin-plated leadframe."""

import cadquery as cq


def _formed_lead(terminal, root, root_z, thickness):
    side = 1 if terminal.y_mm > 0 else -1
    heel = abs(terminal.y_mm) - terminal.height_mm / 2
    toe = abs(terminal.y_mm) + terminal.height_mm / 2
    run = heel - root
    x = terminal.x_mm - terminal.width_mm / 2

    def at(distance, z):
        return cq.Vector(x, side * distance, z)

    def bend(offset, end_rise):
        return [
            at(root, root_z + offset),
            at(root + 0.55 * run, root_z + offset),
            at(heel - 0.34 * run, offset + end_rise),
            at(heel, offset + end_rise),
        ]

    # Keep the seating footprint flat up to the formed heel.
    bottom, top = bend(0, 0.025), bend(thickness, 0)
    heel_contact = at(heel, 0)
    tip_bottom, tip_top = at(toe, 0), at(toe, thickness)
    outline = cq.Wire.assembleEdges([
        cq.Edge.makeBezier(bottom),
        cq.Edge.makeLine(bottom[-1], heel_contact),
        cq.Edge.makeLine(heel_contact, tip_bottom),
        cq.Edge.makeLine(tip_bottom, tip_top),
        cq.Edge.makeLine(tip_top, top[-1]),
        cq.Edge.makeBezier(list(reversed(top))),
        cq.Edge.makeLine(top[0], bottom[0]),
    ])
    return cq.Solid.extrudeLinear(outline, [], cq.Vector(terminal.width_mm, 0, 0))


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    x, y = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    # A flat parting band separates the upper and lower mold draft.
    mold = (
        cq.Workplane("XY").workplane(offset=base).rect(x - 0.20, y - 0.18)
        .workplane(offset=0.40 - base).rect(x, y)
        .workplane(offset=0.23).rect(x, y)
        .workplane(offset=top - 0.63).rect(x - 0.41, y - 0.41)
        .loft(ruled=True).val()
    )
    pin1 = dims.physical_terminals["1"]
    dimple = (
        cq.Workplane("XY").workplane(offset=top - 0.075)
        .center(pin1.x_mm, -y / 2 + 0.65).circle(0.17).extrude(0.10).val()
    )
    leads = {
        number: _formed_lead(terminal, y / 2 - 0.28, 0.45, dims.lead_thickness.nom)
        for number, terminal in dims.physical_terminals.items()
    }
    model.add(mold.cut(dimple, *leads.values()), name="Drafted epoxy mold")
    for number, lead in leads.items():
        name = "Wide tin-plated VOUT tab" if number == "4" else f"Gull-wing lead {number}"
        model.add(lead, name=name, designator=number)
