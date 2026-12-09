"""Infineon PG-TDSON-8 SuperSO8, Rev. 2.3, PDF Figures 1 and 3."""

import cadquery as cq


def _leadframe(dims, footprint):
    lead_width = dims.lead_width.nom
    thickness = dims.lead_thickness.nom
    toe = dims.lead_span_y.nom / 2
    drain_pad = next(pad for pad in footprint.pads if pad.designator == dims.thermal_pad.designator)
    drain_width = dims.thermal_pad.length.nom
    drain_bottom = drain_pad.y_mm - dims.thermal_pad.width.nom / 2

    # Figure 1 D1 / E2 define the main seating outline. M is the depth
    # from the drain tips to the anti-flash line between the four fingers.
    finger_depth = 0.57
    anti_flash_y = toe - finger_depth
    drain = cq.Solid.makeBox(drain_width, anti_flash_y - drain_bottom + 0.03, thickness,
                             (-drain_width / 2, drain_bottom, 0))
    signal_pads = [pad for pad in footprint.pads if pad.y_mm < 0]
    for pad in signal_pads:
        x = pad.x_mm
        # Small chamfered shoulders join the stamped fingers to the slug.
        flare = min(0.06, drain_width / 2 - abs(x) - lead_width / 2)
        extension = (
            cq.Workplane("XY")
            .polyline([(x - lead_width / 2 - flare, anti_flash_y),
                       (x - lead_width / 2, anti_flash_y + 0.07),
                       (x - lead_width / 2, toe), (x + lead_width / 2, toe),
                       (x + lead_width / 2, anti_flash_y + 0.07),
                       (x + lead_width / 2 + flare, anti_flash_y)])
            .close().extrude(thickness).val()
        )
        drain = drain.fuse(extension)
    # D2 locates the lateral tie bars near the lower edge of the slug.
    # Their local step and width are undimensioned in Figure 1.
    wing_span = dims.lead_span_x.nom
    left_wing = (
        cq.Workplane("XY", origin=(0, 0, 0.045))
        .polyline([(-wing_span / 2, drain_bottom + 0.025),
                   (-drain_width / 2 - 0.075, drain_bottom + 0.025),
                   (-drain_width / 2 + 0.045, drain_bottom + 0.10),
                   (-drain_width / 2 + 0.045, drain_bottom + 0.34),
                   (-drain_width / 2 - 0.10, drain_bottom + 0.24),
                   (-wing_span / 2, drain_bottom + 0.24)])
        .close().extrude(thickness - 0.045).val()
    )
    return drain.fuse(left_wing, left_wing.mirror("YZ")).clean(), signal_pads


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    body = (
        cq.Workplane("XY", origin=(0, 0, base))
        .rect(length, width).workplane(offset=0.055).rect(length, width)
        .workplane(offset=top - base - 0.055).rect(length - 0.25, width - 0.26)
        .loft(ruled=True).val()
    )
    drain, signal_pads = _leadframe(dims, footprint)
    model.add(drain, name="stepped drain leadframe and fingers 5-8", designator=dims.thermal_pad.designator)

    for pad in signal_pads:
        contact_width, contact_length = dims.lead_width.nom, dims.lead_length.nom
        land = cq.Solid.makeBox(contact_width, contact_length, dims.lead_thickness.nom,
                                (pad.x_mm - contact_width / 2, pad.y_mm - contact_length / 2, 0))
        model.add(land, name=f"lead {pad.designator}", designator=pad.designator)

    # Figure 1 gives the side and corner for the circular index. Its depth,
    # radius and exact center are cosmetic because the drawing does not size it.
    pin_one = next(pad for pad in signal_pads if pad.designator == "1")
    mark_x, mark_y = pin_one.x_mm + 0.18, -width / 2 + 0.80
    recess = cq.Solid.makeCylinder(0.19, 0.06, (mark_x, mark_y, top - 0.055))
    mark_floor = cq.Solid.makeCylinder(0.19, 0.01, (mark_x, mark_y, top - 0.055))
    model.add(body.cut(recess), name="drafted epoxy mold with recessed index", color=(0.13, 0.13, 0.15))
    model.add(mark_floor, name="laser index floor", color=(0.39, 0.39, 0.42))
