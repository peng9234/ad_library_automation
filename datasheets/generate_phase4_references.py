"""Generate the Phase 4 generic library reference PDFs from the checked-in Specs.

From the repository root: .venv\Scripts\python.exe datasheets/generate_phase4_references.py
"""

from pathlib import Path

import pymupdf

from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint


SAMPLES = {
    "passive/RC0603_10K": ("0603 chip resistor", "A 10 kOhm, two-terminal, nonpolar SMD reference."),
    "ic/QFN16_3X3_EP_REF": ("QFN-16 with exposed pad", "A 16-terminal reference IC with a grounded exposed pad."),
    "connector/HDR_1X04_254": ("1 x 4 vertical pin header", "A single-row, 2.54 mm pitch through-hole reference."),
}
EDGE = 48
WIDTH = 499
NAVY = (0.07, 0.15, 0.24)
TEAL = (0.0, 0.33, 0.36)
MUTED = (0.26, 0.34, 0.41)
PALE = (0.92, 0.96, 0.96)
LINE = (0.71, 0.78, 0.81)
WHITE = (1, 1, 1)


def label(page, x, y, value, size=10, *, color=NAVY, bold=False):
    page.insert_text((x, y), str(value), fontsize=size, fontname="hebo" if bold else "helv", color=color)


def paragraph(page, y, value, height=55):
    remaining = page.insert_textbox((EDGE, y, EDGE + WIDTH, y + height), value, fontsize=11,
                                    lineheight=1.35, fontname="helv", color=NAVY)
    if remaining < 0:
        raise ValueError(f"page {page.number + 1} paragraph does not fit: {value}")


def sheet(document, spec, title, index, total):
    page = document.new_page(width=595, height=842)
    label(page, EDGE, 53, "COMMON LIBRARY REFERENCE  /  PHASE 4", 10, color=TEAL, bold=True)
    label(page, EDGE, 78, f"{spec.part_id}  /  Revision {spec.metadata.datasheet_revision}", 10, color=MUTED)
    page.draw_line((EDGE, 95), (EDGE + WIDTH, 95), color=LINE)
    label(page, EDGE, 139, title, 25, bold=True)
    page.draw_line((EDGE, 783), (EDGE + WIDTH, 783), color=LINE)
    label(page, EDGE, 806, "Generic library qualification sample", 9, color=MUTED)
    label(page, 487, 806, f"Page {index} of {total}", 9, color=MUTED)
    return page


def table(page, y, caption, columns, rows, row_height=24):
    label(page, EDGE, y, caption, 11, color=TEAL, bold=True)
    top = y + 12
    values = [tuple(title for title, _ in columns), *rows]
    for index, row in enumerate(values):
        bottom = top + row_height
        if bottom >= 771:
            raise ValueError(f"page {page.number + 1} table exceeds content area: {caption}")
        fill = TEAL if index == 0 else PALE if index % 2 else WHITE
        page.draw_rect((EDGE, top, EDGE + WIDTH, bottom), color=None, fill=fill)
        x = EDGE
        for value, (_, width) in zip(row, columns, strict=True):
            font = "hebo" if index == 0 else "helv"
            if pymupdf.get_text_length(str(value), fontname=font, fontsize=10) > width - 20:
                raise ValueError(f"table cell too wide: {value}")
            label(page, x + 10, top + row_height / 2 + 3.4, value, 10,
                  color=WHITE if index == 0 else NAVY, bold=index == 0)
            x += width
        page.draw_line((EDGE, bottom), (EDGE + WIDTH, bottom), color=LINE, width=0.35)
        top = bottom
    return top


def overview(document, spec, title, summary, total):
    page = sheet(document, spec, title, 1, total)
    paragraph(page, 163, summary)
    table(page, 236, "Table 1. Reference identity and ordering code",
          [("Field", 165), ("Reference value", 334)],
          [("Reference ordering code", spec.metadata.mpn),
           ("Reference publisher", spec.metadata.manufacturer),
           ("Revision", spec.metadata.datasheet_revision),
           ("Package variant", spec.metadata.package_variant),
           ("CAD footprint", spec.package.footprint_name),
           ("Mounting", spec.package.mount_type.upper())])
    paragraph(page, 450, "This project-authored reference defines a Phase 4 generic standard library sample. "
                        "The ordering code is an internal identifier for CAD qualification. Electrical ratings "
                        "and purchasing data are outside the scope of this reference.")
    sections = ["2   Pin definitions", "3   Mechanical package outline"]
    if total == 4:
        sections.append("4   Recommended land pattern and stencil")
    elif spec.package.family == "pin_header":
        sections[1] += " and recommended land pattern"
    for y, entry in enumerate(sections, start=0):
        label(page, EDGE, 543 + y * 26, entry, 11, bold=True)


def pinout(document, spec, total):
    page = sheet(document, spec, "Pin definitions", 2, total)
    text = {
        "chip": "Both terminals are electrically interchangeable. The pin numbers establish the CAD mapping.",
        "qfn": "Pins are listed by physical number. Connect exposed pad 17 to ground with VSS1 and VSS2.",
        "pin_header": "Contacts are numbered left to right in the top view on page 3.",
    }[spec.package.family]
    paragraph(page, 163, text)
    table(page, 221, "Table 2. Pin assignments and functional groups",
          [("Pin", 65), ("Name", 150), ("Electrical type", 142), ("Group", 142)],
          [(p.designator, p.name, p.electrical_type.title(), p.group.title()) for p in spec.symbol.pins])


def projected_box(page, cx, cy, scale, box, fill):
    x0, y0, x1, y1 = box
    page.draw_rect((cx + scale * x0, cy - scale * y1, cx + scale * x1, cy - scale * y0),
                   color=TEAL, width=0.8, fill=fill)


def outline(page, spec, footprint):
    label(page, EDGE, 194, "Figure 1. Mechanical outline, PCB top view", 11, color=TEAL, bold=True)
    family = spec.package.family
    scale = 85 if family == "chip" else 38
    box = footprint.body_bounds
    cx = 297.5 - scale * (box.xmax + box.xmin) / 2
    cy = 285
    projected_box(page, cx, cy, scale, (box.xmin, box.ymin, box.xmax, box.ymax), PALE)
    for terminal in footprint.terminals:
        length, width = terminal.length_mm, terminal.width_mm
        if terminal.side in {"top", "bottom"}:
            length, width = width, length
        x, y = terminal.x_mm, terminal.y_mm
        projected_box(page, cx, cy, scale,
                      (x - length / 2, y - width / 2, x + length / 2, y + width / 2), LINE)
        if terminal.designator == "1":
            edge, ordinate = cx + scale * (x - length / 2), cy - scale * y
            page.draw_line((edge - 12, ordinate), (edge, ordinate), width=0.7, color=TEAL)
            label(page, edge - 34, ordinate + 3, "Pin 1", 8, bold=True)
    if family == "qfn":
        pad = spec.package.dimensions.thermal_pad
        x, y = pad.length.nom / 2, pad.width.nom / 2
        projected_box(page, cx, cy, scale, (-x, -y, x, y), WHITE)
        label(page, cx - 13, cy + 3, "EP 17", 9, bold=True)
    label(page, EDGE, 359, "Seating plane Z = 0 mm. Drawing illustrates contact orientation.", 10, color=MUTED)


def dimension_rows(spec):
    dims = spec.package.dimensions
    items = [("Body length (X)", dims.body_length), ("Body width (Y)", dims.body_width),
             ("Body height", dims.body_height)]
    if dims.pitch:
        items.append(("Terminal pitch", dims.pitch))
    if dims.lead_length:
        items.append(("Terminal length", dims.lead_length))
    if dims.lead_width:
        items.append(("Terminal width", dims.lead_width))
    if dims.thermal_pad:
        items.extend([("Body standoff", dims.standoff), ("Exposed pad length (X)", dims.thermal_pad.length),
                      ("Exposed pad width (Y)", dims.thermal_pad.width)])
    rows = [(title, *(f"{value:.2f}" for value in (dim.low, dim.nom, dim.high))) for title, dim in items]
    if dims.tht_lead_diameter:
        rows.extend([("Square pin side", "0.62", "0.64", "0.66"),
                     ("Insertion diagonal", f"{dims.tht_lead_diameter.low:.5f}",
                      f"{dims.tht_lead_diameter.nom:.5f}", f"{dims.tht_lead_diameter.high:.5f}"),
                     ("Pin above body", f"{dims.tht_pin_above_body_length.low:.2f}",
                      f"{dims.tht_pin_above_body_length.nom:.2f}", f"{dims.tht_pin_above_body_length.high:.2f}"),
                     ("Pin tail below seat", f"{dims.tht_pin_tail_length.low:.2f}",
                      f"{dims.tht_pin_tail_length.nom:.2f}", f"{dims.tht_pin_tail_length.high:.2f}")])
    return rows


def mechanical(document, spec, footprint, total, standards):
    page = sheet(document, spec, "Mechanical package outline", 3, total)
    outline(page, spec, footprint)
    end = table(page, 386, "Table 3. Mechanical dimensions (mm)",
                [("Dimension", 244), ("Min", 85), ("Nom", 85), ("Max", 85)], dimension_rows(spec), 21)
    if spec.package.family == "chip":
        ipc = standards.pcb.land_pattern.ipc_nominal
        calc, = footprint.ipc_calculations
        paragraph(page, end + 13, "No recommended land pattern is supplied. Use IPC-7351B section 3.1.5 "
                                  "and Table 3-5, Density B, with the tolerances in Table 4.", 48)
        table(page, end + 72, "Table 4. IPC Nominal land pattern calculation (mm)",
              [("Fabrication F", 110), ("Placement P", 110), ("Z", 93), ("G", 93), ("X", 93)],
              [(f"{ipc.fabrication_tolerance_mm:.2f}", f"{ipc.placement_tolerance_mm:.2f}",
                f"{calc.z_mm:.4f}", f"{calc.g_mm:.4f}", f"{calc.x_mm:.4f}")], 21)
    elif spec.package.family == "pin_header":
        paragraph(page, end + 13, "Insertion diagonal is the square side times sqrt(2), rounded outward at "
                                  "the limits. Overall nominal tip-to-tip height is 8.50 mm.", 40)
        first, other = footprint.pads[:2]
        table(page, end + 63, "Table 4. Recommended plated through-hole land pattern (mm)",
              [("Pads", 90), ("Copper size and shape", 183), ("Finished hole dia.", 125), ("Pitch", 101)],
              [("1", f"{first.width_mm:.2f} square", f"{first.hole_mm:.2f}", "2.54"),
               ("2-4", f"{other.width_mm:.2f} round", f"{other.hole_mm:.2f}", "2.54")], 21)
        paragraph(page, end + 150, "Pin 1 is the origin. Pads 2-4 are on +X at 2.54, 5.08 and 7.62 mm.", 30)
    else:
        paragraph(page, end + 16, "Four terminals per side. Numbering proceeds down the left side from pin 1 "
                                  "in the PCB top view. The exposed pad is centered at (0, 0).", 45)


def qfn_land_pattern(document, spec, footprint):
    page = sheet(document, spec, "Recommended land pattern", 4, 4)
    label(page, EDGE, 194, "Figure 2. Copper lands and exposed-pad stencil", 11, color=TEAL, bold=True)
    for pad in footprint.pads:
        box = pad.bounds
        projected_box(page, 297.5, 307, 55, (box.xmin, box.ymin, box.xmax, box.ymax), PALE)
    for window in footprint.paste_windows:
        box = window.bounds
        projected_box(page, 297.5, 307, 55, (box.xmin, box.ymin, box.xmax, box.ymax), TEAL)
    label(page, 178, 260, "Pin 1", 9, bold=True)
    label(page, EDGE, 432, "Solid teal rectangles show the four TopPaste openings.", 10, color=MUTED)
    outer, ep = footprint.pads[0], footprint.pads[-1]
    aperture = footprint.paste_windows[0].bounds
    table(page, 474, "Table 4. Recommended land and stencil sizes (mm)",
          [("Feature", 260), ("Size or coordinate", 239)],
          [("Peripheral copper (radial x tangential)", f"{outer.width_mm:.2f} x {outer.height_mm:.2f}"),
           ("Peripheral row center from package center", f"{abs(outer.x_mm):.2f}"),
           ("Along-row center offsets", "-0.75, -0.25, +0.25, +0.75"),
           ("Peripheral land pitch", "0.50"),
           ("Exposed copper pad 17 at origin", f"{ep.width_mm:.2f} x {ep.height_mm:.2f}"),
           ("Four equal square TopPaste openings", f"{aperture.xmax - aperture.xmin:.5f} per side"),
           ("Opening centers (independent X/Y signs)", "+/-0.41250, +/-0.41250"),
           ("Total coverage of exposed copper", "60%")], 23)
    paragraph(page, 708, "Disable the full-pad paste opening for pad 17. Use the four separate stencil "
                         "apertures shown above, with one in each quadrant.", 52)


def generate():
    standards = load_design_standards()
    for sample, (title, summary) in SAMPLES.items():
        spec = load_spec(WORKSPACE_ROOT / "components" / sample / "spec.yaml", standards=standards)
        footprint = resolve_footprint(spec, standards)
        target = WORKSPACE_ROOT / spec.metadata.datasheet_file
        target.parent.mkdir(parents=True, exist_ok=True)
        total = 4 if spec.package.family == "qfn" else 3
        with pymupdf.open() as document:
            document.set_metadata({"title": f"{spec.part_id} - Standard Reference",
                                   "author": spec.metadata.manufacturer,
                                   "subject": "Phase 4 generic standard library qualification sample"})
            overview(document, spec, title, summary, total)
            pinout(document, spec, total)
            mechanical(document, spec, footprint, total, standards)
            if total == 4:
                qfn_land_pattern(document, spec, footprint)
            document.save(target, garbage=4, deflate=True, no_new_id=True)
        print(target.relative_to(WORKSPACE_ROOT))


if __name__ == "__main__":
    generate()
