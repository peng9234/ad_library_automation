"""VL53L9CX optical LGA assembly from DS14879 Rev 9 Figures 23–25."""

import cadquery as cq


def rectangle(x, y, z, width, height, thickness, radius=0):
    shape = cq.Workplane("XY", origin=(x, y, z)).rect(width, height).extrude(thickness)
    return shape.edges("|Z").fillet(radius) if radius else shape


def cylinder(x, y, z, radius, thickness):
    return cq.Workplane("XY", origin=(x, y, z)).circle(radius).extrude(thickness)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    substrate_top = dims.standoff.nom
    substrate = rectangle(0, 0, 0, 12.60, 5.90, substrate_top, 0.12)
    cap = rectangle(0, 0, substrate_top, length, width, top - substrate_top, 0.20)

    # Board metallization follows the individual contacts shown in Fig. 25.
    for pad in footprint.pads:
        terminal = rectangle(pad.x_mm, pad.y_mm, 0, pad.width_mm, pad.height_mm, 0.018)
        substrate = substrate.cut(terminal)
        model.add(terminal, name=f"contact_{pad.designator}", designator=pad.designator)

    for y in (-3.08, 3.08):
        recess = rectangle(0, y, substrate_top, 1.949, 0.34, top - substrate_top + 0.03, 0.14)
        cap = cap.cut(recess)

    rx_x, tx_x = -4.216, 2.950
    rx_seat = rectangle(rx_x, 0, top - 0.45, 3.355, 3.055, 0.50, 0.10)
    tx_seat = rectangle(tx_x, 0, top - 0.48, 3.54, 4.36, 0.53, 0.28)
    cap = cap.cut(rx_seat).cut(tx_seat)

    # The uncut cap bridge is the optical barrier between the Rx and Tx wells.
    rx_carrier = rectangle(rx_x, 0, top - 0.45, 3.28, 2.96, 0.24, 0.09)
    rx_window = cylinder(rx_x, 0, top - 0.21, 0.92, 0.12)
    tx_carrier = rectangle(tx_x, 0, top - 0.48, 3.44, 4.25, 0.23, 0.24)
    for name, y in (("a", 1.0), ("b", -1.0)):
        optic = cylinder(tx_x, y, top - 0.25, 0.82, 0.15).edges(">Z").fillet(0.07)
        model.add(optic, name=f"tx_{name}_optic", color=(0.47, 0.35, 0.60))

    index_x, index_y = 5.896, -2.598
    index_cut = cylinder(index_x, index_y, top - 0.07, 0.17, 0.10)
    cap = cap.cut(index_cut)
    model.add(substrate, name="laminate_substrate", color=(0.20, 0.34, 0.24))
    model.add(cap, name="dark_cap_with_optical_barrier")
    model.add(rx_carrier, name="rx_window_carrier", color=(0.43, 0.26, 0.16))
    model.add(rx_window, name="rx_spad_window", color=(0.25, 0.42, 0.48))
    model.add(tx_carrier, name="tx_dual_lens_carrier", color=(0.21, 0.22, 0.27))
    model.add(cylinder(index_x, index_y, top - 0.07, 0.17, 0.05),
              name="a1_index", color=(0.55, 0.58, 0.61))
