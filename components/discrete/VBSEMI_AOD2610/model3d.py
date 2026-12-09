"""DPAK, VBsemi AOD2610-VB, JEDEC TO-252AA DWG 5347 Rev. M (PDF page 6)."""

import cadquery as cq


def _front_lead(body_edge, toe, width, length, thickness):
    """Form the front ribbon in YZ, with a raised toe and two tangent bends."""
    flat_toe = toe + 0.165
    heel = flat_toe + length
    knee = heel + 0.65
    root = body_edge + 0.09
    rise = 0.925
    return (
        cq.Workplane("YZ")
        .moveTo(toe, 0.035).lineTo(flat_toe, 0).lineTo(heel, 0)
        .bezier([(heel + 0.22, 0), (knee - 0.24, rise), (knee, rise)],
                includeCurrent=True)
        .lineTo(root, rise).lineTo(root, rise + thickness).lineTo(knee, rise + thickness)
        .bezier([(knee - 0.24, rise + thickness), (heel + 0.22, thickness),
                 (heel, thickness)], includeCurrent=True)
        .lineTo(toe + 0.04, thickness).lineTo(toe, thickness - 0.04)
        .close().extrude(width / 2, both=True).val()
    )


def build_model(spec, footprint, model):
    dims, bounds = spec.package.dimensions, footprint.body_bounds
    base, top = dims.standoff.nom, dims.body_height.nom
    body = (
        cq.Workplane("XY", origin=(0, (bounds.ymin + bounds.ymax) / 2, base))
        .box(dims.body_length.nom, dims.body_width.nom, top - base,
             centered=(True, True, False))
        .faces(">Z").edges().chamfer(0.20)
        .faces("<Z").edges().chamfer(0.10).val()
    )
    dimple = cq.Solid.makeCylinder(0.23, 0.065, cq.Vector(-2.13, -1.34, top - 0.065))
    body = body.cut(dimple)
    ink = cq.Solid.makeCylinder(0.20, 0.008, cq.Vector(-2.13, -1.34, top - 0.065))
    model.add(ink, name="laser mark at dimple floor", color=(0.32, 0.32, 0.33))

    tab_land = next(pad for pad in footprint.pads if pad.designator == dims.thermal_pad.designator)
    tab_width, tab_length = dims.thermal_pad.length.nom, dims.thermal_pad.width.nom
    # E1 is the exposed seating width. The b3 shoulder and C2 thickness
    # describe the wider rear flange above the seating face.
    contact = cq.Solid.makeBox(tab_width, tab_length, 0.30,
                               cq.Vector(-tab_width / 2, tab_land.y_mm - tab_length / 2, 0))
    flange = (
        cq.Workplane("XY", origin=(0, 0, 0.15))
        .polyline([(-tab_width / 2, 2.52), (tab_width / 2, 2.52), (2.605, 3.15),
                   (2.605, 4.83), (2.485, 4.95), (-2.485, 4.95),
                   (-2.605, 4.83), (-2.605, 3.15)])
        .close().extrude(0.525).val()
    )
    tab = contact.fuse(flange).clean()
    body = body.cut(tab)
    model.add(tab, name="drain tab in tin plated copper", designator=tab_land.designator,
              color=(0.68, 0.65, 0.60))

    front = _front_lead(bounds.ymin, footprint.component_bounds.ymin, dims.lead_width.nom,
                        dims.lead_length.nom, dims.lead_thickness.nom)
    for pad in footprint.pads:
        if pad.designator == tab_land.designator:
            continue
        lead = front.translate((pad.x_mm, 0, 0))
        body = body.cut(lead)
        model.add(lead, name=f"formed tin plated terminal {pad.designator}", designator=pad.designator)

    stub = (
        cq.Workplane("XY", origin=(0, 0, 0.75))
        .polyline([(-0.475, bounds.ymin + 0.10), (-0.475, -2.94),
                   (-0.375, -3.04), (0.375, -3.04), (0.475, -2.94),
                   (0.475, bounds.ymin + 0.10)])
        .close().extrude(dims.lead_thickness.nom).val()
    )
    model.add(stub, name="cropped drain tie bar", color=(0.78, 0.78, 0.80))
    model.add(body.cut(stub), name="beveled charcoal epoxy", color=(0.12, 0.12, 0.13))
