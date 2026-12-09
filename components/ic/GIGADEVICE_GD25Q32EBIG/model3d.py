"""GigaDevice Rev 1.3, ?10.6/10.7. PCB top view, Z=0 ball seating."""
import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    width, length = dims.body_length.nom, dims.body_width.nom
    ball_top = dims.standoff.nom
    top = dims.body_height.nom
    substrate_thickness = 0.20
    mold_base = ball_top + substrate_thickness
    corner = 0.28
    left, right = -width / 2, width / 2
    bottom, upper = -length / 2, length / 2

    # The substrate corner identifies A1 on the package underside.
    substrate_outline = [
        (left, bottom), (right, bottom), (right, upper),
        (left + corner, upper), (left, upper - corner),
    ]
    substrate = (cq.Workplane("XY", origin=(0, 0, ball_top))
                 .polyline(substrate_outline).close().extrude(substrate_thickness))
    model.add(substrate, name="laminate_substrate", color=(0.16, 0.30, 0.20))

    mold = (cq.Workplane("XY", origin=(0, 0, mold_base))
            .box(width, length, top - mold_base, centered=(True, True, False))
            .edges(">Z").chamfer(0.08))
    mark_x, mark_y = left + 0.66, upper - 0.66
    mark = (cq.Workplane("XY", origin=(mark_x, mark_y, top - 0.045))
            .circle(0.16).extrude(0.045))
    model.add(mold.cut(mark), name="black_epoxy_mold")
    model.add(mark, name="a1_index", color=(0.66, 0.66, 0.64))

    # Trim the spherical ball only at its board seating and substrate interfaces.
    diameter = dims.lead_width.nom
    trim = (cq.Workplane("XY").box(diameter, diameter, ball_top, centered=(True, True, False)))
    ball = (cq.Workplane("XY", origin=(0, 0, diameter / 2 - 0.02))
            .sphere(diameter / 2).intersect(trim))
    for pad in footprint.pads:
        model.add(ball.translate((pad.x_mm, pad.y_mm, 0)),
                  name=f"solder_ball_{pad.designator}", designator=pad.designator)
