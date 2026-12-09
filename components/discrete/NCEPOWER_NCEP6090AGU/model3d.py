"""NCEPower DFN5X6-8L, V2.0, PDF pages 1 and 6."""

import cadquery as cq


def _drain(dims, signal_pads):
    toe = dims.lead_span_y.nom / 2
    heel = -toe + dims.lead_length.nom + 1.30
    shoulder = toe - 0.51
    half_slug = 3.81 / 2
    gauge = dims.lead_thickness.nom
    drain = cq.Solid.makeBox(2 * half_slug, shoulder - heel + 0.04, gauge,
                             (-half_slug, heel, 0))
    half_pin = dims.lead_width.nom / 2
    for pad in signal_pads:
        x = pad.x_mm
        finger = (
            cq.Workplane("XY").polyline([
                (x - half_pin, shoulder - 0.06), (x - half_pin, toe),
                (x + half_pin, toe), (x + half_pin, shoulder - 0.06),
            ]).close().extrude(gauge).val()
        )
        drain = drain.fuse(finger)

    # Two raised, stepped tie bars follow the backside outline and Detail Z.
    tie_tip = dims.body_length.nom / 2
    y = toe - 3.58
    tie = (
        cq.Workplane("XY", origin=(0, 0, 0.05)).polyline([
            (half_slug - 0.10, heel + 0.04), (half_slug + 0.12, heel + 0.04),
            (half_slug + 0.12, y - 0.32), (tie_tip, y - 0.32),
            (tie_tip, y - 0.09), (half_slug + 0.20, y - 0.09),
            (half_slug + 0.12, y), (half_slug - 0.10, y),
        ]).close().extrude(gauge - 0.05).val()
    )
    return drain.fuse(tie, tie.mirror("YZ")).clean()


def _signal(x, dims):
    toe = -dims.lead_span_y.nom / 2
    heel = toe + dims.lead_length.nom
    half = dims.lead_width.nom / 2
    # Narrow wettable edge, then the small shoulder visible in the backside view.
    return (
        cq.Workplane("XY").polyline([
            (x - half + 0.025, toe), (x + half - 0.025, toe),
            (x + half - 0.025, toe + 0.20), (x + half, toe + 0.26),
            (x + half, heel), (x - half, heel),
            (x - half, toe + 0.26), (x - half + 0.025, toe + 0.20),
        ]).close().extrude(dims.lead_thickness.nom).val()
    )


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length, width)
        .workplane(offset=dims.lead_thickness.nom - base).rect(length, width)
        .workplane(offset=top - dims.lead_thickness.nom).rect(length - 0.24, width - 0.24)
        .loft(ruled=True).val()
    )
    signals = [pad for pad in footprint.pads if pad.designator in {"1", "2", "3", "4"}]
    drain = _drain(dims, signals)
    body = body.cut(drain)
    model.add(drain, name="four-finger exposed drain and raised tie bars", designator="5")
    for pad in signals:
        terminal = _signal(pad.x_mm, dims)
        body = body.cut(terminal)
        model.add(terminal, name=f"stepped signal terminal {pad.designator}", designator=pad.designator)

    # The centerline ejector witness is separate from the PCB Pin 1 index.
    witness = cq.Solid.makeCylinder(0.50, 0.025, (0, 1.52, top - 0.015))
    mark_position = (-1.66, -2.04, top - 0.06)
    recess = cq.Solid.makeCylinder(0.18, 0.07, mark_position)
    floor = cq.Solid.makeCylinder(0.18, 0.012, mark_position)
    model.add(body.cut(witness, recess), name="drafted epoxy mold", color=(0.12, 0.12, 0.14))
    model.add(floor, name="Pin 1 dimple floor", color=(0.41, 0.41, 0.44))
