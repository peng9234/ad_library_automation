"""Nexperia SOT1061-3, DFN2020-3, PDF Figure 10."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    base, thickness = dims.standoff.nom, dims.lead_thickness.nom
    body = cq.Workplane("XY", origin=(0, 0, base)).box(
        length, width, top - base, centered=(True, True, False)
    ).val()

    lead_width, lead_length = dims.lead_width.nom, dims.lead_length.nom
    for sign, number in ((1, "1"), (-1, "2")):
        x = sign * dims.pitch.nom / 2
        # The contact narrows to b1 at the edge of the molding.
        outer, shoulder, inner = width / 2, width / 2 - 0.08, width / 2 - lead_length
        end_half, full_half = 0.21 / 2, lead_width / 2
        outline = [(x - full_half, inner), (x + full_half, inner), (x + full_half, shoulder),
                   (x + end_half, outer), (x - end_half, outer), (x - full_half, shoulder)]
        terminal = cq.Workplane("XY").polyline(outline).close().extrude(thickness).val()
        body = body.cut(terminal)
        model.add(terminal, name=f"cathode contact {number}", designator=number)

    # The wide exposed anode has the inner-corner chamfer and a narrow edge tab.
    half = 0.75
    tab, tab_end = 0.15, 0.105
    outer, bottom, inner = -width / 2, -0.75, 0.30
    outline = [(-half, inner), (half - 0.20, inner), (half, inner - 0.20),
               (half, bottom), (tab, bottom), (tab, outer + 0.07), (tab_end, outer),
               (-tab_end, outer), (-tab, outer + 0.07), (-tab, bottom), (-half, bottom)]
    anode = cq.Workplane("XY").polyline(outline).close().extrude(thickness).val()
    body = body.cut(anode)
    dot = cq.Solid.makeCylinder(0.085, 0.015, cq.Vector(0.69, 0.65, top - 0.015))
    model.add(body.cut(dot), name="molded case")
    model.add(dot, name="pin 1 index", color=(0.73, 0.74, 0.76))
    model.add(anode, name="exposed anode and edge tab", designator="3")
