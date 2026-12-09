"""BWIPX-1-001E coax jack, assembly drawing 20279 Rev 7, PDF p. 2."""

import cadquery as cq


def build_model(spec, footprint, model):
    body, dims = footprint.body_bounds, spec.package.dimensions
    cy, base, top = 0.25, dims.standoff.nom, dims.body_height.nom
    ivory, dielectric = (0.90, 0.87, 0.77), (0.97, 0.96, 0.90)
    brass, gold = (0.73, 0.48, 0.17), (0.88, 0.69, 0.25)
    width = dims.body_length.nom
    substrate = (cq.Workplane("XY", origin=(0, cy, base))
                 .box(width, width, 0.23, centered=(True, True, False)).edges("|Z").chamfer(0.14).val())
    # Revolved barrel: formed retention bead and a chamfered entry over a 2.00 mm OD sleeve.
    profile = [(0.76, 0.40), (0.98, 0.40), (1.00, 0.59), (0.93, 0.68), (0.93, 0.85),
               (1.00, 0.94), (1.00, 1.16), (0.91, top), (0.82, top), (0.76, 1.14)]
    barrel = (cq.Workplane("XZ", origin=(0, cy, 0)).polyline(profile).close()
              .revolve(axisStart=(0, 0), axisEnd=(0, 1)).val())
    gap = cq.Solid.makeBox(0.14, 0.39, 0.43, (-0.07, cy + 0.69, 0.89))
    marker = cq.Solid.makeCylinder(0.078, 0.21, (-0.63, cy - 0.62, top - 0.11))
    barrel = barrel.cut(gap, marker)
    ring = (cq.Workplane("XY", origin=(0, cy, 0.40)).circle(0.76).circle(0.25)
            .extrude(0.53).edges(">Z").chamfer(0.055).val())
    pin = cq.Solid.makeCylinder(0.25, 0.72, (0, cy, 0.39)).fuse(
        cq.Solid.makeCone(0.25, 0.20, 0.06, (0, cy, 1.11))).clean()

    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        if pad.designator == "1":
            # Formed feed strip continues under the dielectric, then turns down at the signal land.
            section = [(body.ymin, 0), (2 * y - body.ymin, 0), (2 * y - body.ymin, 0.025), (-0.79, 0.21),
                       (cy, 0.29), (cy, 0.42), (-0.83, 0.34), (-1.03, 0.11), (body.ymin, 0.11)]
            foot = cq.Workplane("YZ", origin=(-0.26, 0, 0)).polyline(section).close().extrude(0.52).val()
            color = gold
        else:
            s = 1 if x > 0 else -1
            outer = footprint.component_bounds.xmax
            # 3.00 mm maximum span leaves 0.05 mm of centered flat at the seating plane.
            section = [(outer, 0), (2 * abs(x) - outer, 0), (2 * abs(x) - outer, 0.025), (1.25, 0.14), (0.88, 0.30),
                       (0.88, 0.46), (1.34, 0.33), (outer, 0.15)]
            foot = (cq.Workplane("XZ", origin=(0, y + 0.76, 0))
                    .polyline([(s * u, z) for u, z in section]).close().extrude(1.52).val())
            color = brass
        substrate, barrel, pin = substrate.cut(foot), barrel.cut(foot), pin.cut(foot)
        model.add(foot, name=f"Formed SMT solder foot {pad.designator}", color=color, designator=pad.designator)

    model.add(substrate, name="Ivory square dielectric base", color=ivory)
    model.add(barrel, name="Slit chamfered ground barrel", color=brass)
    model.add(ring, name="Low-friction dielectric ring", color=dielectric)
    model.add(pin, name="Gold central coax contact", color=gold)
