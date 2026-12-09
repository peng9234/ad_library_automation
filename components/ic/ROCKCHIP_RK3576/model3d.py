"""FCCSP698L package in PCB top-view coordinates, in millimetres."""

from math import sqrt

import cadquery as cq


def _solder_ball(diameter: float, height: float) -> cq.Solid:
    """Revolve spherical shoulders and a tangent equatorial band."""
    radius = diameter / 2
    base_radius = radius - 0.030
    top_radius = radius - 0.020
    bottom_shoulder = sqrt(radius**2 - base_radius**2)
    top_shoulder = sqrt(radius**2 - top_radius**2)
    upper_equator = height - top_shoulder

    return (
        cq.Workplane("XZ")
        .moveTo(0, 0)
        .lineTo(base_radius, 0)
        .threePointArc(
            (sqrt(radius**2 - (bottom_shoulder / 2)**2), bottom_shoulder / 2),
            (radius, bottom_shoulder),
        )
        .lineTo(radius, upper_equator)
        .threePointArc(
            (sqrt(radius**2 - (top_shoulder / 2)**2), upper_equator + top_shoulder / 2),
            (top_radius, height),
        )
        .lineTo(0, height)
        .close()
        .revolve(360, (0, 0), (0, 1))
        .val()
    )


def build_model(spec, footprint, model) -> None:
    dims = spec.package.dimensions
    x, y = dims.body_length.nom / 2, dims.body_width.nom / 2
    standoff = dims.standoff.nom
    substrate_thickness = dims.substrate_thickness.nom
    mold_bottom = standoff + substrate_thickness
    mold_top = dims.body_height.nom

    # Small laminate corner breaks with a larger chamfer on the Pin 1 corner.
    corner, pin1_corner = 0.05, 0.16
    outline = [
        (-x, -y + corner), (-x + corner, -y),
        (x - corner, -y), (x, -y + corner),
        (x, y - corner), (x - corner, y),
        (-x + pin1_corner, y), (-x, y - pin1_corner),
    ]
    substrate = (
        cq.Workplane("XY", origin=(0, 0, standoff))
        .polyline(outline).close().extrude(substrate_thickness)
    )
    model.add(substrate, name="Laminate", color=(0.07, 0.23, 0.14))

    # Fig. 2-2 establishes the index corner. The unscaled chamfer and dimple
    # are modeled details, with the dimple fully inside the mold cap.
    mold = (
        cq.Workplane("XY", origin=(0, 0, mold_bottom))
        .rect(2 * x, 2 * y).extrude(mold_top - mold_bottom)
        .faces(">Z").workplane().center(-x + 0.80, y - 0.80)
        .circle(0.23).cutBlind(-0.075)
    )
    model.add(mold, name="Epoxy")

    master_ball = _solder_ball(dims.lead_width.nom, standoff)
    balls = [
        master_ball.moved(cq.Location((pad.x_mm, pad.y_mm, 0.0)))
        for pad in footprint.pads
    ]
    model.add(
        cq.Compound.makeCompound(balls),
        name="SnAgCu_Balls",
        designators=tuple(pad.designator for pad in footprint.pads),
    )
