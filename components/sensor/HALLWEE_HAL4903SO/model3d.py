"""Hallwee SO package with the device-specific gull-wing lead numbering."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    standoff = dims.standoff.nom
    lower = length - 0.10, width - 0.10
    mold = (
        cq.Workplane("XY", origin=(0, 0, standoff)).rect(*lower)
        .workplane(offset=0.47 - standoff).rect(length, width)
        .workplane(offset=0.15).rect(length, width)
        .workplane(offset=height - 0.62).rect(*lower)
        .loft(ruled=True)
    )
    marker = cq.Workplane("XY", origin=(-0.48, 1.0, height - 0.027)).circle(0.095)
    model.add(mold.cut(marker.extrude(0.033)), name="mold_with_cad_index")
    index = cq.Workplane("XY", origin=(-0.48, 1.0, height - 0.027)).circle(0.095).extrude(0.018)
    model.add(index, name="pin_one_cad_index", color=(0.53, 0.56, 0.59))

    toe = dims.lead_span_x.nom / 2
    heel = toe - dims.lead_length.nom
    thickness = dims.lead_thickness.nom
    root = length / 2
    section = (
        (root, 0.48), (root + 0.01, 0.48), (heel, 0), (toe, 0),
        (toe, thickness), (heel + 0.13, thickness), (root + 0.12, 0.48 + thickness),
        (root, 0.48 + thickness),
    )
    positive = (
        cq.Workplane("XZ").polyline(section).close()
        .extrude(dims.lead_width.nom / 2, both=True)
    )
    negative = positive.mirror("YZ")
    for pad in footprint.pads:
        terminal = positive if pad.x_mm > 0 else negative
        model.add(terminal.translate((0, pad.y_mm, 0)), name=f"gull_wing_{pad.designator}", designator=pad.designator)
