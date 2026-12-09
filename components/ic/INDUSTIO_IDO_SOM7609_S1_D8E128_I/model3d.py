"""CadQuery model for the Industio IDO-SOM7609-S1 PCBA 1A.

The Spec supplies the outline, seating plane and 300 physical contact envelopes.
Top-side placement follows the V1.0 p.10 assembly view and companion CAD p.1.
Unspecified component heights, castellated plating and cosmetic detail are nominal.
"""

from math import atan2, degrees

import cadquery as cq


PCB_THICKNESS = 1.50
BOTTOM_METAL = 0.035
BARREL_RADIUS = 0.20
BARREL_OUTER_RADIUS = 0.24
TOP_MASK = (0.10, 0.17, 0.14)
PACKAGE_BASE = (0.19, 0.21, 0.19)
IC_CAP = (0.16, 0.16, 0.17)
SILVER = (0.69, 0.71, 0.73)
FERRITE = (0.24, 0.25, 0.26)
CERAMIC = (0.59, 0.45, 0.31)
PIN_MARK = (0.91, 0.86, 0.69)


def box(x, y, z, width, depth, height):
    """Make a box centered in XY with its bottom on z."""
    return (cq.Workplane("XY", origin=(x, y, z))
            .box(width, depth, height, centered=(True, True, False)).val())


def cylinder(x, y, z, radius, height):
    return cq.Solid.makeCylinder(radius, height, cq.Vector(x, y, z))


def castellation(length, width, seat, board_top):
    """Copper land and half-annular plated wall with the opening facing -X."""
    half_width = width / 2
    r, outer = BARREL_RADIUS, BARREL_OUTER_RADIUS
    land = (cq.Workplane("XY", origin=(0, 0, seat))
            .moveTo(0, -half_width).lineTo(length, -half_width)
            .lineTo(length, half_width).lineTo(0, half_width).lineTo(0, r)
            .threePointArc((r, 0), (0, -r)).close().extrude(BOTTOM_METAL).val())
    barrel = (cq.Workplane("XY", origin=(0, 0, seat + BOTTOM_METAL))
              .moveTo(0, outer).threePointArc((outer, 0), (0, -outer))
              .lineTo(0, -r).threePointArc((r, 0), (0, r)).close()
              .extrude(board_top - seat - BOTTOM_METAL).val())
    return land.fuse(barrel).clean()


def land_edge(terminal, center_x, center_y):
    """Locate the open edge and inward axis from the Spec's contact envelope."""
    x, y = terminal.x_mm, terminal.y_mm
    width, height = terminal.length_mm, terminal.width_mm
    if width > height:
        inward_x = 1 if x < center_x else -1
        return x - inward_x * width / 2, y, inward_x, 0, width, height
    inward_y = 1 if y < center_y else -1
    return x, y - inward_y * height / 2, 0, inward_y, height, width


def add_ic(model, name, x, y, z, width, depth, height):
    """Add a package substrate, beveled mold cap and an inset orientation dot."""
    base_height = 0.14
    model.add(box(x, y, z, width, depth, base_height),
              name=f"{name}_package_substrate", color=PACKAGE_BASE)
    cap = (cq.Workplane("XY").add(box(x, y, z + base_height, width - 0.22,
                                    depth - 0.22, height - base_height))
           .edges(">Z").chamfer(0.09).val())
    dot = cylinder(x - width / 2 + 0.60, y + depth / 2 - 0.60,
                   z + height - 0.045, 0.23, 0.045)
    model.add(cap.cut(dot), name=f"{name}_mold_cap", color=IC_CAP)
    model.add(dot, name=f"{name}_orientation_dot", color=PACKAGE_BASE)


def add_power_components(model, z, top):
    # Powered region to the left of the SoC and above the eMMC.
    pmic_x, pmic_y = -12.55, 9.35
    mold_width = 7.35
    package_width = 8.0
    lead_extent = (package_width - mold_width) / 2
    lead_center = mold_width / 2 + lead_extent / 2
    model.add(box(pmic_x, pmic_y, z, package_width, package_width, 0.11),
              name="RK806_QFN_package_base", color=PACKAGE_BASE)
    model.add(box(pmic_x, pmic_y, z + 0.11, mold_width, mold_width, 0.80),
              name="RK806_QFN_mold_cap", color=IC_CAP)
    for index in range(13):
        offset = (index - 6) * 0.47
        for side, x, y, w, h in (
            ("left", pmic_x - lead_center, pmic_y + offset, lead_extent, 0.23),
            ("right", pmic_x + lead_center, pmic_y + offset, lead_extent, 0.23),
            ("lower", pmic_x + offset, pmic_y - lead_center, 0.23, lead_extent),
            ("upper", pmic_x + offset, pmic_y + lead_center, 0.23, lead_extent),
        ):
            model.add(box(x, y, z + 0.11, w, h, 0.12),
                      name=f"RK806_lead_{side}_{index+1}", color=SILVER)

    inductors = (
        (-16.85, 16.00, 0), (-11.25, 16.00, 0), (-1.90, 15.25, 90),
        (-6.05, 13.50, 0), (-6.05, 10.15, 0), (-6.05, 7.05, 0),
        (-6.05, 4.36, 0), (-14.10, 2.68, 90), (-10.90, 2.68, 90),
        (-10.30, -2.20, 0), (15.95, 15.85, 0),
    )
    for index, (x, y, rotation) in enumerate(inductors, 1):
        height = top - z if index in (4, 5, 6) else 0.96
        for role, offset, width, color in (
            ("core", 0.0, 1.84, FERRITE),
            ("left_cap", -1.155, 0.47, SILVER),
            ("right_cap", 1.155, 0.47, SILVER),
        ):
            solid = box(offset, 0, z, width, 1.86, height)
            solid = solid.rotate((0, 0, 0), (0, 0, 1), rotation).translate((x, y, 0))
            model.add(solid, name=f"inductor_{index}_{role}", color=color)

    for name, x, y, w, d in (
        ("oscillator", -16.10, -3.25, 2.85, 1.12),
        ("shielded_clock", 5.05, 17.25, 2.20, 1.55),
    ):
        model.add(box(x, y, z, w, d, 0.16), name=f"{name}_base", color=IC_CAP)
        model.add(box(x, y, z + 0.16, w - 0.12, d - 0.12, 0.58),
                  name=f"{name}_lid", color=SILVER)


def add_passives(model, z):
    # Representative passive clusters scaled from the top-view drawing.
    banks = (
        (-19.00, 13.20, 3, 2, 0.60, 0.82),
        (-14.40, 18.45, 8, 2, 0.60, 0.82),
        (-3.62, 12.40, 2, 5, 0.66, 0.84),
        (0.15, 16.70, 4, 2, 0.64, 0.85),
        (9.50, 16.85, 5, 2, 0.85, 0.85),
        (15.60, 8.40, 2, 5, 0.75, 0.85),
        (16.20, 0.10, 2, 5, 0.75, 0.85),
        (-16.25, 0.25, 5, 2, 0.80, 0.90),
        (-5.90, -1.95, 5, 2, 0.78, 0.88),
        (-4.15, -7.30, 2, 5, 0.75, 0.85),
        (-17.65, -7.45, 1, 8, 0.80, 0.87),
        (16.00, -9.00, 2, 6, 0.75, 0.86),
        (2.35, -17.70, 11, 1, 0.90, 0.90),
    )
    for bank, (x, y, columns, rows, dx, dy) in enumerate(banks, 1):
        ceramic, metal = [], []
        for index in range(columns * rows):
            row, col = divmod(index, columns)
            px, py = x + col * dx, y - row * dy
            ceramic.append(box(px, py, z, 0.38, 0.44, 0.28))
            for offset in (-0.245, 0.245):
                metal.append(box(px + offset, py, z, 0.11, 0.44, 0.28))
        model.add(cq.Compound.makeCompound(ceramic), name=f"passives_{bank}_ceramic", color=CERAMIC)
        model.add(cq.Compound.makeCompound(metal), name=f"passives_{bank}_termination", color=SILVER)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    seat = spec.package.mounting_plane_z_mm
    board_bottom = seat + BOTTOM_METAL
    board_top = board_bottom + PCB_THICKNESS
    top = dims.body_height.nom
    bounds = footprint.body_bounds
    center_x = (bounds.xmin + bounds.xmax) / 2
    center_y = (bounds.ymin + bounds.ymax) / 2

    castellations = [terminal for terminal in footprint.terminals if terminal.designator.isdecimal()]
    lga = [terminal for terminal in footprint.terminals if not terminal.designator.isdecimal()]
    if len(castellations) != 152 or len(lga) != 148:
        raise ValueError("Expected 152 LCC castellations and 148 LGA lands")

    cutters = []
    templates = {}
    for terminal in castellations:
        x, y, vx, vy, length, width = land_edge(terminal, center_x, center_y)
        radius_key = (length, width)
        if radius_key not in templates:
            templates[radius_key] = castellation(length, width, seat, board_top)
        angle = degrees(atan2(vy, vx))
        solid = templates[radius_key].rotate((0, 0, 0), (0, 0, 1), angle).translate((x, y, 0))
        model.add(solid, name=f"LCC_{terminal.designator}", designator=terminal.designator)
        cutters.append(cylinder(x, y, seat, BARREL_OUTER_RADIUS, board_top - seat + 0.01))

    for terminal in lga:
        solid = box(terminal.x_mm, terminal.y_mm, seat,
                    terminal.length_mm, terminal.width_mm, BOTTOM_METAL)
        model.add(solid, name=f"LGA_{terminal.designator}", designator=terminal.designator)

    # The two opposing tooling holes are dimensioned in datasheet p.11.
    for sx, sy in ((1, 1), (-1, -1)):
        x = center_x + sx * (dims.body_length.nom / 2 - 2.30)
        y = center_y + sy * (dims.body_width.nom / 2 - 2.30)
        cutters.append(cylinder(x, y, seat, 1.016 / 2, board_top - seat + 0.01))
    pcb = box(center_x, center_y, board_bottom, dims.body_length.nom, dims.body_width.nom, PCB_THICKNESS)
    model.add(pcb.cut(cq.Compound.makeCompound(cutters)), name="HDI_PCB", color=spec.package.model3d.body_color)
    model.add(box(-0.30, -3.44, board_top, 0.92, 0.65, 0.035),
              name="board_legend_field", color=TOP_MASK)

    # LPDDR4x and eMMC are rotated to match the footprint in the top view.
    add_ic(model, "RK3576", 6.25, 5.65, board_top, 17.2, 16.1, 1.11)
    add_ic(model, "LPDDR4x", 7.30, -11.47, board_top, 15.0, 10.0, 1.03)
    add_ic(model, "eMMC", -10.88, -11.90, board_top, 11.5, 13.0, 1.01)
    add_power_components(model, board_top, top)
    add_passives(model, board_top)

    model.add(cylinder(-18.10, 18.10, board_top, 0.43, top - board_top),
              name="Pin_1_orientation_marker", color=PIN_MARK)

