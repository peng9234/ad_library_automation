"""SGMICRO TX00206.000 alternate A-1 leadframe, in the PCB top-view orientation."""

import cadquery as cq


def _paddle(half_core_x, half_core_y, half_span_y, thickness):
    # Drawing Detail A: continuous EP with two forked leadframe ties.
    half_tie = 0.375
    half_notch = 0.100
    notch_floor = half_span_y - 0.325
    corner = 0.25  # Pin 1 relief from the bottom view, mirrored to PCB coordinates.
    outline = [
        (-half_core_x, -half_core_y),
        (-half_tie, -half_core_y), (-half_tie, -half_span_y),
        (-half_notch, -half_span_y), (-half_notch, -notch_floor),
        (half_notch, -notch_floor), (half_notch, -half_span_y),
        (half_tie, -half_span_y), (half_tie, -half_core_y),
        (half_core_x, -half_core_y), (half_core_x, half_core_y),
        (half_tie, half_core_y), (half_tie, half_span_y),
        (half_notch, half_span_y), (half_notch, notch_floor),
        (-half_notch, notch_floor), (-half_notch, half_span_y),
        (-half_tie, half_span_y), (-half_tie, half_core_y),
        (-half_core_x + corner, half_core_y),
        (-half_core_x, half_core_y - corner),
    ]
    return cq.Workplane("XY").polyline(outline).close().extrude(thickness).val()


def _terminal(pad, thickness):
    x, y = pad.x_mm, pad.y_mm
    horizontal = abs(x) > abs(y)
    width = pad.height_mm if horizontal else pad.width_mm
    length = pad.width_mm if horizontal else pad.height_mm
    toe_to_heel = (1 if x > 0 else -1) if horizontal else (1 if y > 0 else -1)

    # A-1: rectangular outside end and a radiused inboard end.
    along_center = x if horizontal else y
    heel = along_center - toe_to_heel * length / 2
    toe = along_center + toe_to_heel * length / 2
    tangent = heel + toe_to_heel * width / 2
    across_center = y if horizontal else x

    def xy(along, across):
        return (along, across) if horizontal else (across, along)

    low, high = across_center - width / 2, across_center + width / 2
    return (
        cq.Workplane("XY")
        .moveTo(*xy(toe, low)).lineTo(*xy(tangent, low))
        .threePointArc(xy(heel, across_center), xy(tangent, high))
        .lineTo(*xy(toe, high)).close().extrude(thickness).val()
    )


def build_model(spec, footprint, model):
    dimensions = spec.package.dimensions
    body_x, body_y = dimensions.body_length.nom, dimensions.body_width.nom
    height, standoff = dimensions.body_height.nom, dimensions.standoff.nom
    metal_thickness = dimensions.lead_thickness.nom
    core = footprint.pads[-1]
    paddle = _paddle(core.width_mm / 2, core.height_mm / 2, body_y / 2, metal_thickness)
    contacts = {pad.designator: pad for pad in footprint.pads if pad.designator != "EP"}
    terminals = {number: _terminal(pad, metal_thickness) for number, pad in contacts.items()}

    mold = (
        cq.Workplane("XY").workplane(offset=standoff)
        .box(body_x, body_y, height - standoff, centered=(True, True, False))
        .edges(">Z").chamfer(0.06).val()
    )
    pin1_recess = (
        cq.Workplane("XY").workplane(offset=height - 0.05)
        .center(-1.30, 1.31).circle(0.14).extrude(0.07).val()
    )
    mold = mold.cut(pin1_recess).cut(paddle).cut(*terminals.values())
    model.add(mold, name="Chamfered mold with Pin 1 recess")
    model.add(paddle, name="Forked exposed ground leadframe", designator="EP",
              color=(0.71, 0.67, 0.55))
    for number, contact in terminals.items():
        model.add(contact, name=f"Terminal {number}", designator=number)
