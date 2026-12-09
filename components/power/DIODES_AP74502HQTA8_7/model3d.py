"""Diodes SOT28 per DS47093 Rev. 2 - 2, page 20, with pin 1 upper left."""

from math import radians, tan

import cadquery as cq


def _mold(dims):
    base = dims.standoff.nom
    top = dims.body_height.nom
    parting = (base + top) / 2
    width, length = dims.body_length.nom, dims.body_width.nom
    draft = tan(radians(10))
    lower_inset = (parting - base) * draft
    upper_inset = (top - parting) * draft
    return (
        cq.Workplane("XY", origin=(0, 0, base))
        .rect(width - 2 * lower_inset, length - 2 * lower_inset)
        .workplane(offset=parting - base)
        .rect(width, length)
        .workplane(offset=top - parting)
        .rect(width - 2 * upper_inset, length - 2 * upper_inset)
        .loft(ruled=True)
    )


def _gull_wing(dims):
    """Extrude the formed strip profile across its nominal lead width."""
    toe = dims.lead_span_x.nom / 2
    edge = dims.body_length.nom / 2
    thick = dims.lead_thickness.nom
    root = (dims.body_height.nom + dims.standoff.nom) / 2
    # The gauge plane is L2 = 0.25 mm above seating. L is measured from that plane.
    # The lower inside bend reaches the seating plane 0.06 mm behind it.
    flat_heel = toe - dims.lead_length.nom - 0.06
    return (
        cq.Workplane("XZ")
        .moveTo(edge - 0.10, root)
        .lineTo(edge + 0.015, root)
        .threePointArc((edge + 0.12, root - 0.043), (edge + 0.17, root - 0.14))
        .lineTo(flat_heel + 0.13, thick + 0.046)
        .threePointArc((flat_heel + 0.161, thick + 0.012), (flat_heel + 0.22, thick))
        .lineTo(toe, thick)
        .lineTo(toe, 0)
        .lineTo(flat_heel, 0)
        .threePointArc((flat_heel - 0.034, 0.024), (flat_heel - 0.049, 0.081))
        .lineTo(edge + 0.014, root - thick - 0.055)
        .threePointArc((edge + 0.006, root - thick - 0.014), (edge - 0.03, root - thick))
        .lineTo(edge - 0.10, root - thick)
        .close()
        .extrude(dims.lead_width.nom / 2, both=True)
    )


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    mold = _mold(dims)
    # The pin-assignment drawing marks pin 1. Dot diameter and depth are unquoted.
    marker = (
        cq.Workplane("XY", origin=(-0.44, 0.91, dims.body_height.nom - 0.04))
        .circle(0.115)
        .extrude(0.06)
    )
    mold = mold.cut(marker)
    right = _gull_wing(dims)
    for number in range(1, dims.pin_count + 1):
        left_row = number <= dims.pin_count // 2
        index_along_row = number - 1 if left_row else dims.pin_count - number
        y = (1.5 - index_along_row) * dims.pitch.nom
        lead = right.mirror("YZ") if left_row else right
        lead = lead.translate((0, y, 0))
        mold = mold.cut(lead)
        model.add(lead, name=f"gull_wing_{number}", designator=str(number))
    model.add(mold, name="molded_epoxy")

