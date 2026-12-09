"""Bruckewell dual PDFN 3.3X3.3, Rev. A -2023, PDF page 1."""

import cadquery as cq


def _right_drain(dims):
    # Bottom-view dimensions E2, K, D2 and H, in PCB top-view coordinates.
    outer_x = 2.49 / 2
    inner_x = 0.30 / 2
    toe = dims.lead_span_y.nom / 2
    shoulder = toe - 0.39
    heel = shoulder - 1.88
    gauge = dims.lead_thickness.nom
    half_pin = dims.lead_width.nom / 2
    pin_inner = dims.pitch.nom / 2
    pin_outer = 3 * pin_inner
    drain = (
        cq.Workplane("XY").polyline([
            (inner_x, heel), (outer_x, heel), (outer_x, shoulder),
            (pin_outer + half_pin, shoulder), (pin_outer + half_pin, toe),
            (pin_outer - half_pin, toe), (pin_outer - half_pin, shoulder),
            (pin_inner + half_pin, shoulder), (pin_inner + half_pin, toe),
            (pin_inner - half_pin, toe), (pin_inner - half_pin, shoulder),
            (inner_x, shoulder),
        ]).close().extrude(gauge).val()
    )
    # The stamping's side tie-bar is raised off the seating plane.
    tip_x = dims.lead_span_x.nom / 2
    tie = (
        cq.Workplane("XY", origin=(0, 0, 0.045)).polyline([
            (outer_x - 0.08, -0.14), (outer_x + 0.04, -0.14),
            (tip_x - 0.09, -0.065), (tip_x, -0.065), (tip_x, 0.065),
            (tip_x - 0.09, 0.065), (outer_x + 0.04, 0.14), (outer_x - 0.08, 0.14),
        ]).close().extrude(gauge - 0.045).val()
    )
    return drain.fuse(tie).clean()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    metal = dims.lead_thickness.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length - 0.07, width - 0.07)
        .workplane(offset=metal - base).rect(length, width)
        .workplane(offset=top - metal).rect(length - 0.22, width - 0.22)
        .loft(ruled=True).val()
    )
    y_toe = -dims.lead_span_y.nom / 2
    lead_w, lead_l = dims.lead_width.nom, dims.lead_length.nom
    for pad in footprint.pads:
        if pad.y_mm >= -1:
            continue
        lead = cq.Solid.makeBox(lead_w, lead_l, metal, (pad.x_mm - lead_w / 2, y_toe, 0))
        body = body.cut(lead)
        model.add(lead, name=f"flat signal terminal {pad.designator}", designator=pad.designator)

    right = _right_drain(dims)
    for designator, drain in (("5", right), ("7", right.mirror("YZ"))):
        body = body.cut(drain)
        model.add(drain, name=f"stepped exposed drain {designator}", designator=designator)

    # The datasheet specifies the index corner. The recess size is cosmetic.
    position = (-length / 2 + 0.46, -width / 2 + 0.46, top - 0.05)
    recess = cq.Solid.makeCylinder(0.15, 0.06, position)
    floor = cq.Solid.makeCylinder(0.15, 0.012, position)
    model.add(body.cut(recess), name="drafted epoxy mold with Pin 1 dimple", color=(0.12, 0.12, 0.14))
    model.add(floor, name="Pin 1 dimple floor", color=(0.41, 0.41, 0.44))
