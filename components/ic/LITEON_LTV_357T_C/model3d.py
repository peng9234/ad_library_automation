"""Lite-On SOP-4, oriented with the anode in the upper-left corner."""
import cadquery as cq


def build_model(spec, footprint, model):
    package = spec.package
    dims = package.dimensions
    x_size, y_size = dims.body_length.nom, dims.body_width.nom
    top, standoff = dims.body_height.nom, dims.standoff.nom
    body = cq.Workplane("XY").workplane(offset=standoff).box(
        x_size, y_size, top - standoff, centered=(True, True, False)
    )
    body = body.faces(">Z").edges().chamfer(0.16)
    body = body.faces("<Z").edges().chamfer(0.09)
    body = body.faces(">Z").workplane().center(-1.40, 1.25).hole(0.52, 0.08)

    toe = dims.lead_span_x.nom / 2
    heel = toe - dims.lead_length.nom
    width, thickness = dims.lead_width.nom, dims.lead_thickness.nom
    shoulder = 2.65  # Half the 5.30 mm bend-shoulder span on PDF page 2.
    root = x_size / 2 - 0.08
    # Piecewise approximation of the sheet-metal bends in the section drawing.
    profile = [
        (root, 1.04), (shoulder - 0.13, 1.04), (shoulder, 0.98),
        (2.79, 0.84), (2.89, 0.36), (heel, 0.23),
        (toe, thickness), (toe, 0), (heel, 0), (2.77, 0.10),
        (2.68, 0.28), (2.59, 0.74), (2.49, 0.84), (root, 0.84),
    ]
    for pad in footprint.pads:
        side = -1 if pad.x_mm < 0 else 1
        lead = (cq.Workplane("XZ", origin=(0, pad.y_mm + width / 2, 0))
                .polyline([(side * x, z) for x, z in profile]).close().extrude(width))
        body = body.cut(lead)
        model.add(lead, name=f"lead_{pad.designator}", color=package.model3d.lead_color,
                  designator=pad.designator)
    model.add(body, name="molded_body", color=package.model3d.body_color)
