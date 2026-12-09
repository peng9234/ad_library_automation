"""GigaDevice Rev 1.3, ?10.3/10.4. USON pins and floating underside metal."""
import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    top, standoff = dims.body_height.nom, dims.standoff.nom
    thickness = dims.lead_thickness.nom
    terminal_length, terminal_width = dims.lead_length.nom, dims.lead_width.nom
    span = dims.lead_span_x.nom
    pullback = span < length
    contacts = []

    for pad in footprint.pads:
        if pad.designator.startswith("EP"):
            x, y = pad.x_mm, pad.y_mm
            half_x, half_y = pad.width_mm / 2, pad.height_mm / 2
            chamfer = half_x if pad.designator in {"EP", "EP1"} else 0
            if chamfer:
                outline = [
                    (x - half_x, y - half_y), (x + half_x, y - half_y),
                    (x + half_x, y + half_y), (x - half_x + chamfer, y + half_y),
                    (x - half_x, y + half_y - chamfer),
                ]
                contact = cq.Workplane("XY").polyline(outline).close().extrude(thickness)
            else:
                contact = (cq.Workplane("XY", origin=(x, y, 0))
                           .box(pad.width_mm, pad.height_mm, thickness, centered=(True, True, False)))
        else:
            side = -1 if pad.x_mm < 0 else 1
            x = side * (span - terminal_length) / 2
            y = pad.y_mm
            if pullback or pad.designator == "1":
                contact = (cq.Workplane("XY", origin=(x, y, 0))
                           .box(terminal_length, terminal_width, thickness, centered=(True, True, False)))
            else:
                # The drawing shows open-edge leads with a round inboard heel.
                radius = terminal_width / 2
                straight_length = terminal_length - radius
                straight_x = x + side * radius / 2
                round_x = x - side * (terminal_length / 2 - radius)
                straight = (cq.Workplane("XY", origin=(straight_x, y, 0))
                            .box(straight_length, terminal_width, thickness, centered=(True, True, False)))
                heel = cq.Workplane("XY", origin=(round_x, y, 0)).circle(radius).extrude(thickness)
                contact = straight.union(heel)
        contacts.append(contact.val())
        model.add(contact, name=f"leadframe_{pad.designator}", designator=pad.designator)

    mold = (cq.Workplane("XY", origin=(0, 0, standoff))
            .box(length, width, top - standoff, centered=(True, True, False))
            .edges(">Z").chamfer(0.035))
    index = (cq.Workplane("XY", origin=(-length / 2 + 0.28, width / 2 - 0.26, top - 0.025))
             .circle(0.10).extrude(0.025))
    model.add(mold.cut(cq.Compound.makeCompound(contacts)).cut(index), name="black_epoxy_mold")
    model.add(index, name="pin_1_index", color=(0.60, 0.60, 0.58))
