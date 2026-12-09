"""LUTE LTC2410TSK, square ceramic tube and plated end caps, PDF p. 3."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    cap_length = dims.lead_length.nom
    cap_wall = 0.12  # Local construction and rounding are unquantified in the drawing.
    inset = 0.06
    tube_length = length - 2 * cap_wall
    exterior = cq.Workplane("XY").box(tube_length, width - 2 * inset, height - 2 * inset)
    bore = cq.Workplane("XY").box(tube_length + 0.2, width - 0.65, height - 0.65)
    tube = exterior.cut(bore).val().translate((0, 0, height / 2))
    model.add(tube, name="square ceramic tube")
    cap = (
        cq.Workplane("XY").box(cap_length, width, height)
        .edges("|X").fillet(0.10).val()
    )
    half_cap = cap_length / 2
    interior = cq.Solid.makeBox(cap_length - cap_wall, width - 2 * inset, height - 2 * inset,
                                cq.Vector(-half_cap, -width / 2 + inset, -height / 2 + inset))
    cap = cap.cut(interior)
    center = (length - cap_length) / 2
    model.add(cap.translate((center, 0, height / 2)), name="right gold-plated end cap", designator="2")
    model.add(cap.mirror("YZ").translate((-center, 0, height / 2)),
              name="left gold-plated end cap", designator="1")
