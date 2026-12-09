"""Quectel 44-contact FCS960K module, Hardware Design figures 16-19."""

import cadquery as cq


PAD_LENGTH_MM = 0.875
PAD_WIDTH_MM = 0.50
CASTELLATION_ID_MM = 0.40
CASTELLATION_OD_MM = 0.65
SUBSTRATE_THICKNESS_MM = 0.60
SHIELD_WIDTH_MM = 10.50


def _edge_terminal(pad, edge, base):
    """Create the PCB-side land and the metallized half-hole above it."""
    is_side = abs(pad.x_mm) > abs(pad.y_mm)
    across = pad.x_mm if is_side else pad.y_mm
    along = pad.y_mm if is_side else pad.x_mm
    inner = CASTELLATION_ID_MM/2
    outer = CASTELLATION_OD_MM/2
    board_top = base+SUBSTRATE_THICKNESS_MM
    drill = cq.Solid.makeCylinder(inner, board_top+0.01, (edge, 0, 0))
    plating = cq.Solid.makeCylinder(outer, board_top-base/2, (edge, 0, base/2))
    side = cq.Solid.makeBox(outer, 2*outer, board_top, (edge-outer, -outer, 0))
    land = cq.Solid.makeBox(PAD_LENGTH_MM, PAD_WIDTH_MM, base, (edge-PAD_LENGTH_MM, -PAD_WIDTH_MM/2, 0))
    contact = land.fuse(plating.intersect(side)).cut(drill).clean()
    if across < 0:
        contact, drill = contact.mirror("YZ"), drill.mirror("YZ")
    if is_side:
        return contact.translate((0, along, 0)), drill.translate((0, along, 0))
    return tuple(shape.rotate((0, 0, 0), (0, 0, 1), 90).translate((along, 0, 0)) for shape in (contact, drill))


def _shield(board_top, top):
    width = SHIELD_WIDTH_MM
    rim_height = 0.10
    skirt = (
        cq.Workplane("XY", origin=(0, 0, board_top)).rect(width, width).extrude(rim_height)
        .edges("|Z").chamfer(0.14).val()
    )
    wall = (
        cq.Workplane("XY", origin=(0, 0, board_top+rim_height)).rect(width-0.12, width-0.12)
        .extrude(top-board_top-rim_height).edges("|Z").chamfer(0.14).faces(">Z").edges().chamfer(0.15).val()
    )
    inner = width-0.51
    hollow = cq.Solid.makeBox(inner, inner, top-board_top-0.14, (-inner/2, -inner/2, board_top))
    x, y = -3.83, 3.79
    recess = cq.Solid.makeCylinder(0.32, 0.086, (x, y, top-0.061))
    marker = cq.Solid.makeCylinder(0.31, 0.021, (x, y, top-0.061))
    return skirt.fuse(wall).cut(hollow, recess), marker


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    width, length = dims.body_length.nom, dims.body_width.nom
    base = dims.standoff.nom
    substrate = cq.Solid.makeBox(width, length, SUBSTRATE_THICKNESS_MM, (-width/2, -length/2, base))
    contacts = []
    for pad in footprint.pads:
        if pad.shape != "oval":
            continue
        edge = (width if abs(pad.x_mm) > abs(pad.y_mm) else length)/2
        lead, drill = _edge_terminal(pad, edge, base)
        substrate = substrate.cut(drill)
        contacts.append(lead)
        model.add(lead, name=f"ENIG plated half-hole and land {pad.designator}",
                  color=(0.86, 0.68, 0.24), designator=pad.designator)
    model.add(substrate.cut(*contacts), name="green solder-masked substrate", color=(0.07, 0.31, 0.17))
    can, mark = _shield(base+SUBSTRATE_THICKNESS_MM, dims.body_height.nom)
    model.add(can, name="stamped stainless EMI shield", color=(0.69, 0.72, 0.75))
    model.add(mark, name="recessed circular Pin 1 mark", color=(0.15, 0.16, 0.17))
