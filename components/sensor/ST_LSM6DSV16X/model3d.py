"""Molded 14-contact LGA. The terminals follow the package outline, including their rotation."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    land_length, land_width = dims.lead_length.nom, dims.lead_width.nom
    substrate_top = 0.100  # Illustrative substrate split in the Fig. 33 envelope.
    finish_thickness = 0.012  # Illustrative metal thickness within the package height.
    terminal_solids = {}
    laminate = cq.Workplane("XY").rect(length, width).extrude(substrate_top)
    for pad in footprint.pads:
        vertical = pad.designator in {"5", "6", "7", "12", "13", "14"}
        contact_width, contact_height = (land_width, land_length) if vertical else (land_length, land_width)
        terminal = (
            cq.Workplane("XY", origin=(pad.x_mm, pad.y_mm, 0))
            .rect(contact_width, contact_height)
            .extrude(finish_thickness)
        )
        laminate = laminate.cut(terminal)
        terminal_solids[pad.designator] = terminal

    def index(depth):
        return cq.Workplane("XY", origin=(-1.30, 1.05, height - 0.025)).circle(0.075).extrude(depth)

    mold = (
        cq.Workplane("XY", origin=(0, 0, substrate_top)).rect(length, width)
        .extrude(height - substrate_top)
        .edges("|Z").fillet(0.035)
    )
    model.add(laminate, name="laminate", color=(0.20, 0.28, 0.23))
    model.add(mold.cut(index(0.030)), name="mold_compound")
    model.add(index(0.016), name="pin_one_index", color=(0.58, 0.61, 0.63))
    for designator, terminal in terminal_solids.items():
        model.add(terminal, name=f"contact_{designator}", designator=designator)
