"""INN100EBD035DAD molded GaN HEMT on En-FCLGA substrate."""

import cadquery as cq


def rectangle(x, y, width, length, z, height):
    return cq.Workplane("XY").workplane(offset=z).center(x, y).rect(width, length).extrude(height)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    h, lam = dims.body_height.nom, 0.424
    length, width = dims.body_length.nom, dims.body_width.nom
    # The land finish and embedded copper are below the substrate parting plane.
    plate_t = 0.052
    drain = rectangle(0, 0.635, 3.72, 3.65, 0, plate_t)
    for x in (-1.905, -0.635, 0.635, 1.905):
        drain = drain.union(rectangle(x, 2.6825, 0.410, 0.485, 0, plate_t))
    for sign in (-1, 1):
        drain = drain.union(rectangle(sign*2.1325, -0.69, 0.585, 0.46, 0, plate_t))
    drain = drain.union(rectangle(0, 0.64, 3.57, 3.48, plate_t-0.012, 0.075))
    gold = (0.80, 0.62, 0.25)
    model.add(drain, name="Au_drain_paddle_and_fingers_5_through_8", color=gold, designator="5")

    substrate = rectangle(0, 0, length, width, 0, lam).cut(drain)
    for pad in footprint.pads[:4]:
        contact = rectangle(pad.x_mm, -2.6925, pad.width_mm, 0.465, 0, plate_t)
        shoulder_x = 1.905 if pad.designator == "4" else pad.x_mm
        contact = contact.union(rectangle(shoulder_x, -2.68, 0.32, 0.34, plate_t-0.012, 0.067))
        model.add(contact, name=f"Au_signal_contact_{pad.designator}", color=gold, designator=pad.designator)
        substrate = substrate.cut(contact)
    model.add(substrate, name="Laminate", color=(0.10, 0.24, 0.12))

    mold = rectangle(0, 0, length, width, lam, h-lam).edges(">Z").chamfer(0.06)
    legend = rectangle(0, -0.46, 2.72, 2.31, h-0.015, 0.015)
    index = (cq.Workplane("XY").workplane(offset=h-0.048)
             .center(-1.08, -1.39).circle(0.10).extrude(0.06))
    model.add(mold.cut(legend).cut(index), name="Chamfered_epoxy_mold")
    model.add(legend.cut(index), name="Matte_marking_field", color=(0.30, 0.30, 0.31))
