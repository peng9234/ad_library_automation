"""AK09919C WLCSP from AKM Figures 13.1–13.3."""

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

    die = cq.Workplane("XY", origin=(0, 0, bump_height)).rect(length, width).extrude(top - bump_height)
    model.add(die.cut(index(0.018)), name="wafer")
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
