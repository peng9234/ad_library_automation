"""Shared solid and stamping operations for the Wave 4 models (mm)."""

import cadquery as cq

TIN = (0.72, 0.74, 0.77)
STEEL = (0.58, 0.60, 0.63)
GOLD = (0.86, 0.65, 0.26)
WHITE = (0.93, 0.92, 0.87)
BLACK = (0.13, 0.14, 0.15)


def block(x, y, length, width, bottom, top):
    """Box centered in XY with explicit elevations."""
    return cq.Solid.makeBox(length, width, top - bottom,
                            cq.Vector(x - length / 2, y - width / 2, bottom))


def clipped_box(x, y, length, width, bottom, top, corner):
    """Extrude a rectangle with clipped vertical corners."""
    a, b = length / 2, width / 2
    outline = [(-a + corner, -b), (a - corner, -b), (a, -b + corner), (a, b - corner),
               (a - corner, b), (-a + corner, b), (-a, b - corner), (-a, -b + corner)]
    return (cq.Workplane("XY", origin=(x, y, bottom)).polyline(outline).close()
            .extrude(top - bottom).val())


def cylinder(x, y, radius, bottom, top):
    return cq.Solid.makeCylinder(radius, top - bottom, cq.Vector(x, y, bottom))


def profile(section, width, across, sign, axis):
    """Extrude a sheet cross-section defined by outward distance and Z."""
    stamping = cq.Workplane("XZ").polyline(section).close().extrude(width / 2, both=True).val()
    if sign < 0:
        stamping = stamping.mirror("YZ")
    if axis == "Y":
        return stamping.rotate((0, 0, 0), (0, 0, 1), 90).translate((across, 0, 0))
    return stamping.translate((0, across, 0))


def gullwing(toe, heel, shoulder, root, rise, thickness):
    """Flat solder foot, sloping web and upper shoulder of a stamped lead."""
    return [(toe, 0), (toe, thickness), (heel, thickness),
            (shoulder, rise + thickness), (root, rise + thickness),
            (root, rise), (shoulder - min(thickness / 4, (shoulder - root) / 2), rise),
            (heel, 0.02), (heel, 0)]


def add_contacts(model, rows, name, color):
    # CadQueryModel exports one assembly node while retaining each pad identity.
    contacts, designators = zip(*rows, strict=True)
    model.add(cq.Compound.makeCompound(contacts), name=name, color=color, designators=designators)


def stamped_frame(length, width, hole_length, hole_width, base, top, tab_bottom, *,
                  tab_span, corner):
    """Open stamped cover with four folded retaining tabs."""
    outer = clipped_box(0, 0, length, width, base, top, corner)
    inner = clipped_box(0, 0, hole_length, hole_width, base - 0.02, top + 0.02, corner / 2)
    frame = outer.cut(inner)
    tab_depth = min(0.16, (width - hole_width) / 4)
    tabs = [
        block(sx * (length / 2 - corner - tab_span / 2), sy * (width - tab_depth) / 2,
              tab_span, tab_depth, tab_bottom, top)
        for sx in (-1, 1) for sy in (-1, 1)
    ]
    return frame.fuse(*tabs).clean()
