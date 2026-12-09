"""ST CT wafer-level die and eight solder bumps, DS6638 Rev 36 Figures 29–30."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    top, bump_height = dims.body_height.nom, dims.standoff.nom
    die = (
        cq.Workplane("XY").workplane(offset=bump_height)
        .rect(length, width).extrude(top - bump_height)
    )
    # Figure 6 places the orientation dot below A3 at the center of the upper half.
    def dot(depth):
        return cq.Workplane("XY").workplane(offset=top - .012).center(-.005, .18).circle(.036).extrude(depth)

    model.add(die.cut(dot(.020)), name="silicon_die")
    model.add(dot(.009), name="orientation_index", color=(.62, .63, .66))

    radius = dims.lead_width.nom / 2
    # Use a spherical profile and a small flat crown for a finite PCB contact face.
    sphere = cq.Workplane("XY").sphere(radius).translate((0, 0, radius - .005))
    bump = sphere.intersect(
        cq.Workplane("XY").box(3 * radius, 3 * radius, bump_height, centered=(True, True, False))
    )
    for pad in footprint.pads:
        model.add(bump.translate((pad.x_mm, pad.y_mm, 0)), name=f"solder_bump_{pad.designator}",
                  designator=pad.designator)
