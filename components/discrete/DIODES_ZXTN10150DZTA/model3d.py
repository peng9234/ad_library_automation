"""Diodes Incorporated SOT89-3L leadframe and mold, DS35096 PDF page 6."""

import cadquery as cq


def _lead(x, y, width, length, thickness):
    return cq.Solid.makeBox(width, length, thickness, (x - width/2, y - length/2, 0))


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    width, length = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    metal = dims.lead_thickness.nom
    pitch = dims.pitch.nom
    y_from = -length/2-dims.lead_length.nom
    y_to = y_from+dims.lead_span_y.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(width, length)
        .workplane(offset=0.13).rect(width, length)
        .workplane(offset=top-base-0.13).rect(width-0.21, length-0.21)
        .loft(ruled=True).val()
    )
    # The molded package illustration does not dimension the optional CAD index.
    mark_x, mark_y = -1.51, -0.69
    mark = cq.Solid.makeCylinder(0.14, 0.09, (mark_x, mark_y, top-0.065))
    model.add(body.cut(mark), name="drafted epoxy body", color=(0.11, 0.11, 0.13))

    for number, x in (("1", -pitch), ("3", pitch)):
        center = next(p.y_mm for p in footprint.pads if p.designator == number)
        lead = _lead(x, center, dims.lead_width.nom, 2*(center-y_from), metal)
        model.add(lead, name=f"matte-tin outer lead {number}", designator=number)

    # D1 nominal from the print. R0.20 is called out on the exposed corners.
    root = -length/2 + 0.43
    tab = (
        cq.Workplane("XY").center(0, (root+y_to)/2).rect(1.675, y_to-root).extrude(metal)
        .edges("|Z and >Y").fillet(0.20).val()
    )
    shoulder = root+0.14
    stem = _lead(0, (y_from+shoulder)/2, 0.53, shoulder-y_from, metal)
    model.add(tab.fuse(stem).clean(), name="integral collector tab and center lead", designator="2")
