"""BMM350 nine-ball WLCSP with the marking layer shown in Bosch Figure 10."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    bump_height = dims.standoff.nom
    index_pad = next(pad for pad in footprint.pads if pad.designator == "A1")

    def index(depth):
        return (
            cq.Workplane("XY", origin=(0, 0, top - 0.012))
            .center(index_pad.x_mm, index_pad.y_mm)
            .circle(0.036)
            .extrude(depth)
        )

    marking_layer = 0.025  # Reference thickness at the top surface in Fig. 10.
    silicon = (
        cq.Workplane("XY", origin=(0, 0, bump_height))
        .rect(length, width)
        .extrude(top - bump_height - marking_layer)
    )
    marking_face = cq.Workplane("XY", origin=(0, 0, top - marking_layer)).rect(length, width).extrude(marking_layer)
    model.add(silicon, name="wafer")
    model.add(marking_face.cut(index(0.018)), name="wafer_back_coating", color=(0.21, 0.22, 0.25))
    model.add(index(0.008), name="laser_index", color=(0.58, 0.62, 0.66))

    radius = dims.lead_width.nom / 2
    # Truncate at the wafer interface and retain a narrow, flat seating crown at Z=0.
    ball = cq.Workplane("XY").sphere(radius).translate((0, 0, radius - 0.005))
    height_limit = cq.Workplane("XY").box(3 * radius, 3 * radius, bump_height, centered=(True, True, False))
    bump = ball.intersect(height_limit)
    for pad in footprint.pads:
        model.add(
            bump.translate((pad.x_mm, pad.y_mm, 0)),
            name=f"solder_bump_{pad.designator}",
            designator=pad.designator,
        )
