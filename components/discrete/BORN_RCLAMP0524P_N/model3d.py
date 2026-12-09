"""BORN DFN10L, PDF p. 4. Local leadframe radii follow the outline drawing."""

import cadquery as cq


def _end_contact(half_width, outer, length, radius, clipped, thickness):
    """Build the negative-Y row from the PCB top view."""
    inner = outer + length
    if clipped:
        points = [(-half_width, outer), (half_width, outer), (half_width, inner),
                  (-half_width + radius, inner), (-half_width, inner - radius)]
        return cq.Workplane("XY").polyline(points).close().extrude(thickness).val()
    if radius == 0:
        return cq.Solid.makeBox(2 * half_width, length, thickness, cq.Vector(-half_width, outer, 0))
    offset = radius * (1 - 2 ** -0.5)
    return (
        cq.Workplane("XY").moveTo(-half_width, outer).lineTo(half_width, outer)
        .lineTo(half_width, inner - radius)
        .threePointArc((half_width - offset, inner - offset), (half_width - radius, inner))
        .lineTo(-half_width + radius, inner)
        .threePointArc((-half_width + offset, inner - offset), (-half_width, inner - radius))
        .close().extrude(thickness).val()
    )


def _ground_contact(outer, length, thickness, lower):
    """Model the wide ground land with the neck at the package edge."""
    half_width = 0.20
    neck_half_width = 0.12
    neck_length = 0.075
    inner = outer + length - (0.07 if lower else 0)
    points = [
        (-neck_half_width, outer), (neck_half_width, outer),
        (neck_half_width, outer + neck_length / 2), (half_width, outer + neck_length),
        (half_width, inner), (-half_width, inner),
        (-half_width, outer + neck_length), (-neck_half_width, outer + neck_length / 2),
    ]
    contact = cq.Workplane("XY").polyline(points).close().extrude(thickness)
    if lower:
        # The Pin 3 outline extends into the gap with a rounded lobe.
        lobe = cq.Solid.makeCylinder(0.09, thickness, cq.Vector(0, outer + length - 0.09, 0))
        return contact.val().fuse(lobe).clean()
    return contact.edges("|Z and >Y").fillet(0.055).val()


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height, base = (
        dims.body_length.nom, dims.body_width.nom, dims.body_height.nom, dims.standoff.nom
    )
    thickness, lead_length = dims.lead_thickness.nom, dims.lead_length.nom
    half_lead = dims.lead_width.nom / 2
    body = cq.Workplane("XY", origin=(0, 0, base)).box(
        length, width, height - base, centered=(True, True, False)
    ).val()
    for number in range(1, 11):
        lower = number <= 5
        x = ((number - 3) if lower else (8 - number)) * dims.pitch.nom
        middle = number in (3, 8)
        outer = -width / 2
        if middle:
            terminal = _ground_contact(outer, lead_length, thickness, lower)
        else:
            terminal = _end_contact(half_lead, outer, lead_length, 0.07,
                                    number == 1, thickness)
        if not lower:
            terminal = terminal.mirror("XZ")
        terminal = terminal.translate((x, 0, 0))
        body = body.cut(terminal)
        model.add(terminal, name=f"leadframe contact {number}", designator=str(number))

    # The top index is modeled flush; print and stamping details are cosmetic.
    dot = cq.Solid.makeCylinder(0.06, 0.012, cq.Vector(-1.02, -0.28, height - 0.012))
    body = body.cut(dot)
    model.add(body, name="molded case")
    model.add(dot, name="pin 1 index", color=(0.72, 0.73, 0.74))
