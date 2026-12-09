"""Seam-welded quartz package on the datasheet seating plane."""

from itertools import product

import cadquery as cq


# Inside gaps of the plated terminal outlines in the datasheet bottom view.
TERMINAL_GAP_X_MM = 0.95
TERMINAL_GAP_Y_MM = 0.65
RELIEVED_TERMINAL = "1"


def box(x, y, width, height, bottom, top):
    return (
        cq.Workplane("XY")
        .workplane(offset=bottom)
        .center(x, y)
        .rect(width, height)
        .extrude(top - bottom)
    )


def rounded_plate(width, height, bottom, top, radius):
    return box(0, 0, width, height, bottom, top).edges("|Z").fillet(radius)


def terminal_projection(pad, dims):
    """Build the plated outline and the portion of its surface seated over the copper land."""
    sx = -1 if pad.x_mm < 0 else 1
    sy = -1 if pad.y_mm < 0 else 1
    inner_x = TERMINAL_GAP_X_MM / 2
    outer_x = inner_x + dims.lead_length.nom
    if dims.pin_count == 2:
        inner_y, outer_y = -dims.lead_width.nom / 2, dims.lead_width.nom / 2
    else:
        inner_y = TERMINAL_GAP_Y_MM / 2
        outer_y = inner_y + dims.lead_width.nom
    coat = dims.lead_thickness.nom

    def plate(left, right, near, far, bottom, top):
        return box(sx * (left + right) / 2, sy * (near + far) / 2,
                   right - left, far - near, bottom, top)

    # The plating returns onto the castellation. Its lower face is kept inside the
    # package electrode and registered to the recommended solder land.
    seat_x = max(inner_x, min(2 * abs(pad.x_mm) - outer_x, outer_x - .10))
    seat_y = inner_y if dims.pin_count == 2 else max(
        inner_y, min(2 * abs(pad.y_mm) - outer_y, outer_y - .10)
    )
    seated = plate(seat_x, outer_x, seat_y, outer_y, 0, coat)
    underside = plate(inner_x, outer_x, inner_y, outer_y, coat * .72, coat * 1.35)
    edge = dims.body_length.nom / 2
    return_band = plate(min(edge - .08, outer_x - .02), edge, inner_y, outer_y,
                        coat, min(.12, dims.body_height.nom / 3))
    terminal = seated.union(underside).union(return_band)
    if pad.designator == RELIEVED_TERMINAL:
        clip = min(.13, (outer_y - inner_y) / 3)
        corner = cq.Workplane("XY").workplane(offset=-.01).polyline([
            (sx * inner_x, sy * inner_y),
            (sx * (inner_x + clip), sy * inner_y),
            (sx * inner_x, sy * (inner_y + clip)),
        ]).close().extrude(.20)
        terminal = terminal.cut(corner)
    return terminal


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    ceramic_top = height * .76
    lid_bottom = height * .85
    base = box(0, 0, length, width, dims.standoff.nom, ceramic_top)
    castellation_radius = min(.12, width * .065)
    reliefs = [
        cq.Workplane("XY").center(sx * length / 2, sy * width / 2)
        .circle(castellation_radius).extrude(ceramic_top + .01)
        for sx, sy in product((-1, 1), repeat=2)
    ]
    for relief in reliefs:
        base = base.cut(relief)

    for pad in footprint.pads:
        contact = terminal_projection(pad, dims)
        for relief in reliefs:
            contact = contact.cut(relief)
        base = base.cut(contact)
        model.add(contact, name=f"gold_terminal_{pad.designator}", designator=pad.designator)
    model.add(base, name="castellated_ceramic")

    rim = rounded_plate(length - .14, width - .14, ceramic_top, lid_bottom, .16)
    rim_opening = rounded_plate(length - .34, width - .34, ceramic_top - .01, lid_bottom + .01, .11)
    model.add(rim.cut(rim_opening), name="weld_seam", color=(.63, .54, .36))
    lid = rounded_plate(length - .20, width - .20, lid_bottom, height, .15)
    lid = lid.edges(">Z").chamfer(min(.035, (height - lid_bottom) * .35))

    marker_x = -.31 * length
    marker_y = 0 if spec.package.pin1_quadrant == "left" else -.28 * width
    dot_depth = min(.022, (height - lid_bottom) * .45)
    def marker():
        return (cq.Workplane("XY").workplane(offset=height - dot_depth)
              .center(marker_x, marker_y).circle(min(.085, width * .052)))
    model.add(lid.cut(marker().extrude(dot_depth + .01)), name="nickel_alloy_lid", color=(.73, .76, .79))
    model.add(marker().extrude(dot_depth * .60), name="pin_one_index", color=(.27, .29, .32))
