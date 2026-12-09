"""PDFN3333-8L-Single, XNRUSEMI package drawing on PDF page 6."""

import cadquery as cq


COPPER_TIN = (0.74, 0.75, 0.77)
MOLD = (0.10, 0.10, 0.12)


def _metal(x, y, width, length, thickness, z=0):
    return cq.Solid.makeBox(width, length, thickness, (x - width / 2, y - length / 2, z))


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    width, length = dims.body_length.nom, dims.body_width.nom
    z0, top = dims.standoff.nom, dims.body_height.nom
    metal = dims.lead_thickness.nom
    pitch = dims.pitch.nom
    lead_width = dims.lead_width.nom
    toe = dims.lead_span_y.nom / 2
    lead_length = dims.lead_length.nom
    drain_width, tab_length, finger_length = 2.49, 1.80, 0.40
    body = (
        cq.Workplane("XY", origin=(0, 0, z0)).rect(width, length)
        .workplane(offset=0.13).rect(width, length)
        .workplane(offset=top-z0-0.13).rect(width-0.23, length-0.23)
        .loft(ruled=True).val()
    )
    mark = cq.Solid.makeCylinder(0.13, 0.075, cq.Vector(-0.99, -0.91, top-0.055))
    body = body.cut(mark)
    index = cq.Solid.makeCylinder(0.115, 0.018, cq.Vector(-0.99, -0.91, top-0.055))
    model.add(index, name="recessed Pin 1 index", color=(0.63, 0.63, 0.65))

    ys = toe-lead_length/2
    xs = [(i-1.5)*pitch for i in range(4)]
    # The recommended land's main drain center registers the common contact.
    heel = toe-finger_length-tab_length
    tab = _metal(0, heel+tab_length/2, drain_width, tab_length, metal)
    for number, x in enumerate(xs, 1):
        model.add(_metal(x, -ys, lead_width, lead_length, metal),
                  name=f"{'gate' if number == 4 else 'source'} lead {number}",
                  color=COPPER_TIN, designator=str(number))
        tab = tab.fuse(_metal(x, toe-finger_length/2-0.012, lead_width, finger_length+0.024, metal))
    # Tie bars emerge from the sides in the bottom view. Their thinner lower
    # step stays off the PCB seating plane, as on the molded leadframe.
    span_x = dims.lead_span_x.nom
    tab = tab.fuse(_metal(0, 0, span_x, 0.13, metal*0.62, metal*0.38)).clean()
    model.add(tab, name="integral stepped drain spreader and four fingers",
              color=COPPER_TIN, designator="5")
    model.add(body, name="chamfered epoxy mold", color=MOLD)
