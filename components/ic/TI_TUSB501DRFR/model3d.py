"""TI DRF: round-heel landside contacts, cross-shaped EP and top index."""
import cadquery as cq


def build_model(spec, footprint, model):
    package = spec.package
    dims = package.dimensions
    half_x, half_y = dims.body_length.nom / 2, dims.body_width.nom / 2
    top, standoff = dims.body_height.nom, dims.standoff.nom
    length, radius = dims.lead_length.nom, dims.lead_width.nom / 2
    thickness = dims.lead_thickness.nom
    body = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        2 * half_x, 2 * half_y, top - standoff, centered=(True, True, False)
    )
    body = body.faces(">Z").edges().chamfer(0.025)
    mark = cq.Workplane("XY", origin=(-0.63, 0.63, top - 0.025)).circle(0.105).extrude(0.025)
    body = body.cut(mark)

    lands = {pad.designator: pad for pad in footprint.pads}
    for n in range(1, dims.pin_count + 1):
        sign = -1 if n <= 4 else 1
        edge = sign * half_x
        y = lands[str(n)].y_mm
        shoulder, heel = sign * (half_x - length + radius), sign * (half_x - length)
        lead = (
            cq.Workplane("XY").moveTo(edge, y - radius)
            .lineTo(shoulder, y - radius)
            .threePointArc((heel, y), (shoulder, y + radius))
            .lineTo(edge, y + radius).close().extrude(thickness)
        )
        body = body.cut(lead)
        model.add(lead, name=f"terminal_{n}", color=package.model3d.lead_color, designator=str(n))

    # The 1.80 × 0.30 bar and 0.50 × 0.50 boss are dimensioned on PDF page 16.
    # The optional notch is undimensioned; its position and radius follow the drawing.
    bar = cq.Workplane("XY").rect(0.30, 1.80).extrude(thickness)
    boss = cq.Workplane("XY").rect(0.50, 0.50).extrude(thickness)
    notch = cq.Workplane("XY", origin=(-0.15, 0.57, 0)).circle(0.15).extrude(thickness)
    exposed_ground = bar.union(boss).cut(notch)
    model.add(exposed_ground, name="exposed_ground", color=package.model3d.lead_color, designator="9")
    model.add(body.cut(exposed_ground), name="molded_body", color=package.model3d.body_color)
    model.add(mark, name="pin_1_mark", color=(0.73, 0.75, 0.78))