"""AMPAK AP6256 shielded module based on datasheet sections 5 and 6."""


import cadquery as cq


SUBSTRATE_TOP_MM = 0.49
CASTELLATION_RADIUS_MM = 0.25
SHIELD_WIDTH_MM = 10.60
GOLD = (0.84, 0.66, 0.24)


def _castellation(pad, half, base):
    """Build the bottom land and plated wall in a common edge orientation."""
    is_side = abs(pad.x_mm) > abs(pad.y_mm)
    radial = pad.x_mm if is_side else pad.y_mm
    along = pad.y_mm if is_side else pad.x_mm
    inside = 2*abs(radial)-half
    lead = cq.Solid.makeBox(half-inside, 0.50, base, (inside, -0.25, 0))
    center = cq.Vector(half, 0, 0)
    drill = cq.Solid.makeCylinder(CASTELLATION_RADIUS_MM, SUBSTRATE_TOP_MM+0.01, center)
    collar = cq.Solid.makeCylinder(CASTELLATION_RADIUS_MM+0.045, SUBSTRATE_TOP_MM-base/2,
                                  (half, 0, base/2))
    clip = cq.Solid.makeBox(0.33, 0.57, SUBSTRATE_TOP_MM, (half-0.33, -0.285, 0))
    wall = collar.intersect(clip)
    lead = lead.fuse(wall).cut(drill).clean()
    if radial < 0:
        lead, drill = lead.mirror("YZ"), drill.mirror("YZ")
    if is_side:
        return lead.translate((0, along, 0)), drill.translate((0, along, 0))
    angle = 90
    return tuple(shape.rotate((0, 0, 0), (0, 0, 1), angle).translate((along, 0, 0)) for shape in (lead, drill))


def _shield(top):
    width = SHIELD_WIDTH_MM
    flange_top = SUBSTRATE_TOP_MM+0.11
    rim = (
        cq.Workplane("XY", origin=(0, 0, SUBSTRATE_TOP_MM)).rect(width, width)
        .extrude(flange_top-SUBSTRATE_TOP_MM).edges("|Z").chamfer(0.12).val()
    )
    shell = (
        cq.Workplane("XY", origin=(0, 0, flange_top)).rect(width-0.14, width-0.14)
        .extrude(top-flange_top).edges("|Z").chamfer(0.16).faces(">Z").edges().chamfer(0.12).val()
    )
    cavity = cq.Solid.makeBox(width-0.58, width-0.58, top-SUBSTRATE_TOP_MM-0.16,
                             (-(width-0.58)/2, -(width-0.58)/2, SUBSTRATE_TOP_MM))
    can = rim.fuse(shell).cut(cavity)
    mark_x, mark_y = -3.76, 3.48
    mark = cq.Solid.makeCylinder(0.28, 0.073, (mark_x, mark_y, top-0.047))
    index = cq.Solid.makeCylinder(0.266, 0.019, (mark_x, mark_y, top-0.047))
    return can.cut(mark), index


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    width, length = dims.body_length.nom, dims.body_width.nom
    base = dims.standoff.nom
    substrate = cq.Solid.makeBox(width, length, SUBSTRATE_TOP_MM-base, (-width/2, -length/2, base))
    plated = []
    for pad in footprint.pads:
        if pad.shape == "round":
            lead = cq.Solid.makeCylinder(0.25, base, (pad.x_mm, pad.y_mm, 0))
        else:
            half = (width if abs(pad.x_mm) > abs(pad.y_mm) else length)/2
            lead, drill = _castellation(pad, half, base)
            substrate = substrate.cut(drill)
            plated.append(lead)
        model.add(lead, name=f"ENIG terminal {pad.designator}", color=GOLD, designator=pad.designator)
    model.add(substrate.cut(*plated), name="solder-masked laminate", color=(0.07, 0.29, 0.16))
    can, marker = _shield(dims.body_height.nom)
    model.add(can, name="stamped EMI shield and stepped rim", color=(0.72, 0.74, 0.77))
    model.add(marker, name="recessed Pin 1 index", color=(0.27, 0.28, 0.29))
