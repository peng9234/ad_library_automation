"""R1 and R2 checks against the Spec and the saved schematic symbol."""

from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import date
from hashlib import sha256
from itertools import takewhile
from os.path import commonprefix
from pathlib import Path
import re

import pymupdf

from tools.ad_builder.job import _ELECTRICAL, _ORIENTATION
from tools.config import WORKSPACE_ROOT
from tools.spec.naming import symbol_name_errors
from tools.spec.symbol_graphics import (
    SymbolArc, SymbolEllipse, SymbolLine, SymbolPolygon, arc_bounds, point_bounds, union_bounds,
)

from ._binary import flag
from .checks import check, na
from .schlib_parser import _coord


_REVISION_HEADER = r"(?:(?<!\w)(?:revision|rev)(?!\w)|版\s*本|修\s*订|版次)"
_REVISION_MARKER = (
    r"(?:(?<!\w)(?:revision|revised|rev|version|ver)(?![a-z])|(?<!\w)v(?=\d)|版\s*本|修\s*订|版次)"
    r"\.?\s*[:：#-]?\s*"
)
_REVISION_END = r"(?!\w|\.\w)"
_CONTACT_COUNT = re.compile(r"(?<!n)n(?!n)|(?<!x)x{1,2}(?!x)")
_VISUAL_REVIEW = re.compile(
    r"\bvisual[ _-]+(?:cad|checks?|review|inspection|verification)\b"
    r"|\bvisually\s+(?:checked|reviewed|verified|inspected)\b"
    r"|(?:视觉|目视)(?:核对|复核|检查|确认|校验)", re.IGNORECASE
)
_TITLE_BLOCK = re.compile(r"\btitle[ _-]+block\b|标题栏|图签", re.IGNORECASE)
_SHX_MIN_DRAWINGS = 200
_UNSPECIFIED_FIGURES = {
    "", "fig", "figure", "figureno", "drawing", "drawingno", "caddrawing", "table", "tableno", "na", "none",
    "tbd", "unknown", "unspecified", "图", "图号", "表", "无",
}


def _identity(text):
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def datasheet_path(spec_path, spec):
    declared = Path(spec.metadata.datasheet_file)
    choices = dict.fromkeys((spec_path.parent / declared, WORKSPACE_ROOT / declared,
                             WORKSPACE_ROOT / "datasheets" / declared, WORKSPACE_ROOT / "Datasheet" / declared))
    matches = {path.resolve() for path in choices if path.is_file()}
    if len(matches) != 1:
        raise ValueError(f"datasheet path resolves to {len(matches)} files: {declared}")
    return next(iter(matches))


def _valid_mpn_match(mpn, declared):
    """Validate a base order code, fixed-width series mask, or one contact-count slot."""
    mpn, declared = mpn.casefold(), declared.casefold()
    if not declared:
        return False
    if "*" in declared:
        if not re.fullmatch(r"[a-z0-9][a-z0-9.,_/*-]*", declared):
            return False
        mask = re.escape(declared).replace(r"\*", "[a-z0-9]")
        return re.fullmatch(mask, mpn) is not None
    if (declared[0].isalnum() and declared[-1].isalnum()
            and re.fullmatch(re.escape(declared) + r"(?:[-,][a-z0-9]+|(?:\([a-z0-9]+\))+)?", mpn)):
        return True
    if declared == f"{mpn}-vb" or (mpn.endswith("-2812b") and declared == f"{mpn[:-5]}ws2812b"):
        return True
    for slot in _CONTACT_COUNT.finditer(declared):
        before, after = declared[:slot.start()], declared[slot.end():]
        if (len(re.findall(r"[a-z0-9]", before + after)) >= 4
                and re.fullmatch(re.escape(before) + r"[0-9]{1,2}" + re.escape(after), mpn)):
            return True
    return False


def _printed_order_code_range(pages, template, base_type):
    suffix = template.removeprefix("(Type Number)")
    if not suffix or suffix == template or not re.fullmatch(r"[A-Za-z0-9]+", base_type):
        return None
    # Require the standalone base type even if its text also occurs inside an order code.
    base_pattern = rf"(?<![\w-]){re.escape(base_type)}(?![\w-])"
    if not any(re.search(base_pattern, page, re.IGNORECASE) for page in pages):
        return None

    suffix = re.escape(suffix)
    pair = re.compile(rf"(?<![\w-])([A-Za-z0-9]+){suffix}\s+(?i:to|–|-)\s+"
                      rf"([A-Za-z0-9]+){suffix}(?![\w-])")
    for number, page in enumerate(pages, 1):
        for match in pair.finditer(page):
            low, high = (value.upper() for value in match.groups())
            types = (low, high, base_type.upper())
            # Leave at least one character for each member. A digit-led member keeps a
            # differing series letter (e.g. BZT52B vs. BZT52C) in the identity check.
            prefix = commonprefix([value[:-1] for value in types])
            if (len(prefix) >= 4 and low != high
                    and all(re.fullmatch(r"[0-9][A-Z0-9]*", value[len(prefix):]) for value in types)):
                return number, " ".join(match[0].split())
    return None


def _has_order_code_token(pages, token):
    """Find a literal ordering-table token, keeping decimal codes distinct."""
    before = r"(?<![A-Za-z0-9])" if token[0].isalnum() else ""
    after = r"(?![A-Za-z0-9])" if token[-1].isalnum() else ""
    if token.startswith("."):
        before = r"(?<![A-Za-z0-9.])"
    if token.endswith("."):
        after = r"(?![A-Za-z0-9.])"
    pattern = re.compile(before + re.escape(token) + after, re.IGNORECASE | re.ASCII)
    return any(pattern.search(page) for page in pages)


def _has_series_table_member(document_path, evidence):
    """Match a suffix column under the declared family header on the cited page."""
    with pymupdf.open(document_path) as document:
        if evidence.page > len(document):
            return False
        for table in document[evidence.page - 1].find_tables().tables:
            rows = [[(cell or "").strip().casefold() for cell in row] for row in table.extract()]
            for header, members in zip(rows, rows[1:]):
                for start, cell in enumerate(header):
                    if cell == evidence.prefix.casefold():
                        span = 1 + sum(1 for _ in takewhile(lambda value: not value, header[start + 1:]))
                        if evidence.suffix.casefold() in members[start:start + span]:
                            return True
    return False


def _matches_revision(pages, declared):
    revision = re.sub("^" + _REVISION_MARKER, "", declared, flags=re.IGNORECASE)
    if not _identity(revision):
        return False

    prefixed = _REVISION_MARKER + r"\s+".join(map(re.escape, revision.split()))
    exact = r"(?<![.\w])" + r"\s+".join(map(re.escape, declared.split()))
    pattern = "|".join((prefixed, exact)) if len(declared) >= 3 else prefixed
    # Some revision tables extract column headings followed by the first row.
    table = r"\brevision\s+specification\s+changes\s+date\s+" + re.escape(revision)
    pattern = f"{pattern}|{table}"
    return any(re.search("(?:" + pattern + ")" + _REVISION_END, page, re.IGNORECASE) for page in pages)


def _pdf_revision_date(path, declared):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", declared):
        return None
    try:
        date.fromisoformat(declared)
    except ValueError:
        return None
    day = declared.replace("-", "")
    with pymupdf.open(path) as document:
        for field in ("creationDate", "modDate"):
            value = document.metadata.get(field, "") or ""
            if re.fullmatch(rf"D:{day}(?:[0-9]{{2}}){{0,3}}(?:Z|[+-][0-9]{{2}}'?[0-9]{{2}}'?)?", value):
                return field
    return None


def _visual_review_refs(spec):
    return [ref for ref in spec.sources if _VISUAL_REVIEW.search(f"{ref.item} {ref.note}")]


def _valid_visual_ref(ref, page_count):
    return 1 <= ref.page <= page_count and _identity(ref.table_or_figure) not in _UNSPECIFIED_FIGURES


def _drawing_pages(path, refs):
    with pymupdf.open(path) as document:
        return {number for number in {ref.page for ref in refs}
                if (page := document[number - 1]).get_image_info() or page.get_drawings()}


def _visual_cad_identity(ctx, path, pages, detail):
    metadata = ctx.spec.metadata
    counts = [len("".join(page.split())) for page in pages]
    char_count = sum(counts)
    limit = ctx.standards.datasheet.visual_cad_text_limit
    detail += f"; visual_cad: {len(pages)} pages, {char_count} non-whitespace text characters"

    filename = _identity(path.stem)
    names = [_identity(metadata.mpn), _identity(metadata.datasheet_mpn_match or "")]
    if not any(name and name in filename for name in names):
        return check(False, f"{detail}; PDF filename lacks the MPN or declared match")

    refs = _visual_review_refs(ctx.spec)
    if not refs or not all(_valid_visual_ref(ref, len(pages)) for ref in refs):
        return check(False, f"{detail}; requires a visual review source with a valid PDF page and figure identifier")

    if char_count >= limit:
        dense_pages = {ref.page: counts[ref.page - 1] for ref in refs if counts[ref.page - 1] >= limit}
        if dense_pages:
            return check(False, f"{detail}; cited pages must have fewer than {limit} characters: {dense_pages}")
    drawings = _drawing_pages(path, refs)
    if missing := sorted({ref.page for ref in refs} - drawings):
        return check(False, f"{detail}; cited visual review pages lack vector paths or images: {missing}")
    evidence = "; ".join(f"PDF page {ref.page}, {ref.table_or_figure} ({counts[ref.page - 1]} characters)"
                         for ref in refs)
    return check(True, f"{detail}; visual review evidence on {evidence}")


def _hybrid_cad_identity(ctx, path, pages, detail, missing):
    if not any(re.search(_REVISION_HEADER, page, re.IGNORECASE) for page in pages):
        missing.append("revision header")
    refs = [ref for ref in _visual_review_refs(ctx.spec) if _valid_visual_ref(ref, len(pages))]
    drawings = _drawing_pages(path, refs) if refs else set()
    ref = next((ref for ref in refs if ref.page in drawings), None)
    if ref is None:
        missing.append("visual review source with valid PDF page, figure identifier, and vector paths or images")
    if missing and not ctx.spec.metadata.datasheet_manufacturer_logo:
        metadata = ctx.spec.metadata
        filename_names = {_identity(path.stem), _identity(path.stem.rpartition("_")[0])} - {""}
        names = {_identity(metadata.mpn), _identity(metadata.datasheet_mpn_match or "")}
        title_refs = [ref for ref in refs if _TITLE_BLOCK.search(f"{ref.table_or_figure} {ref.note}")]
        if title_refs and filename_names & names:
            with pymupdf.open(path) as document:
                for title_ref in title_refs:
                    count = len(document[title_ref.page - 1].get_drawings())
                    if count >= _SHX_MIN_DRAWINGS:
                        return check(True, f"{detail}; hybrid_cad vector title-block visual review on "
                                     f"PDF page {title_ref.page}, {title_ref.table_or_figure}; "
                                     f"{count} drawing paths, filename matched")
    if ref is not None:
        detail += f"; hybrid_cad visual review on PDF page {ref.page}, {ref.table_or_figure}"
    return check(not missing, detail + (f"; hybrid_cad evidence absent: {missing}" if missing else ""))


def _manufacturer_logo_matches(path, logo):
    with pymupdf.open(path) as doc:
        if logo.page > len(doc):
            return False
        for picture in doc[logo.page - 1].get_image_info(xrefs=True):
            image = doc.extract_image(picture["xref"]) if picture["xref"] else None
            if image and sha256(image["image"]).hexdigest() == logo.sha256:
                return True
    return False


def source_identity(ctx):
    m, package = ctx.spec.metadata, ctx.spec.package
    path, pages = ctx.datasheet
    variant = m.package_variant or package.footprint_name
    detail = f"{path.name}, {m.manufacturer} / {m.mpn} / {variant}, revision {m.datasheet_revision}"
    tokens = m.datasheet_mpn_tokens
    if tokens is not None:
        reconstructed = "".join(tokens)
        if reconstructed.casefold() != m.mpn.casefold():
            return check(False, f"{detail}; ordering tokens yield {reconstructed!r}")
        if absent := [token for token in tokens if not _has_order_code_token(pages, token)]:
            return check(False, f"{detail}; ordering tokens absent: {absent}")
        detail += f"; ordering tokens verified: {tokens}"
    equivalent_hybrid_alias = (m.datasheet_text_mode == "hybrid_cad"
                               and _identity(m.mpn) == _identity(m.datasheet_mpn_match or ""))
    template = m.datasheet_order_code_template
    if template:
        reconstructed = template.replace("(Type Number)", m.datasheet_mpn_match, 1)
        if reconstructed.casefold() != m.mpn.casefold():
            return check(False, f"{detail}; base type and ordering template yield {reconstructed}")
    elif (m.datasheet_mpn_match is not None and not equivalent_hybrid_alias
          and not _valid_mpn_match(m.mpn, m.datasheet_mpn_match)):
        return check(False, f"{detail}; unrelated datasheet_mpn_match {m.datasheet_mpn_match!r}")
    if m.datasheet_text_mode == "visual_cad":
        return _visual_cad_identity(ctx, path, pages, detail)

    text = _identity(" ".join(pages))
    hybrid = m.datasheet_text_mode == "hybrid_cad"
    manufacturer = m.datasheet_manufacturer_match or m.manufacturer
    logo = m.datasheet_manufacturer_logo
    expected = [] if logo else [manufacturer]
    if not hybrid:
        expected.append(variant)
    missing = [value for value in expected if not _identity(value) or _identity(value) not in text]
    if logo:
        reviewed = any(ref.page == logo.page and _valid_visual_ref(ref, len(pages))
                       and "logo" in ref.table_or_figure.casefold() for ref in _visual_review_refs(ctx.spec))
        if reviewed and _manufacturer_logo_matches(path, logo):
            detail += f"; visually identified manufacturer image SHA-256 verified on PDF page {logo.page}"
        else:
            missing.append(f"{manufacturer} logo image SHA-256 on PDF page {logo.page}")
    if series := m.datasheet_series_table:
        if (series.prefix + series.suffix).casefold() == m.mpn.casefold() and _has_series_table_member(path, series):
            detail += f"; series table on PDF page {series.page}: {series.prefix} + {series.suffix}"
        else:
            missing.append(f"series table on PDF page {series.page}: {series.prefix} + {series.suffix}")
    elif tokens is None:
        if m.datasheet_mpn_match is None and not hybrid:
            matched_mpn = bool(_identity(m.mpn) and _identity(m.mpn) in text)
        else:
            # The PDF must contain the declared designation, including literal series placeholders.
            pattern = r"(?<!\w)" + re.escape(m.datasheet_mpn_match or m.mpn) + r"(?!\w)"
            matched_mpn = any(re.search(pattern, page, re.IGNORECASE) for page in pages)
        if not matched_mpn:
            missing.append(m.datasheet_mpn_match or m.mpn)
        if template and not any(re.search(re.escape(template) + r"(?![\w-])", page) for page in pages):
            printed_range = _printed_order_code_range(pages, template, m.datasheet_mpn_match) if matched_mpn else None
            if printed_range:
                page, order_codes = printed_range
                detail += f"; ordering range on PDF page {page}: {order_codes}"
            else:
                missing.append(template)
    if hybrid:
        return _hybrid_cad_identity(ctx, path, pages, detail, missing)
    matched_revision = _matches_revision(pages, m.datasheet_revision)
    if not matched_revision and (field := _pdf_revision_date(path, m.datasheet_revision)):
        matched_revision = True
        detail += f"; exact revision date verified in PDF {field} metadata"
    return check(not missing and matched_revision, detail
                 + (f"; identities absent: {missing}" if missing else "")
                 + ("; revision evidence absent" if not matched_revision else ""))


def source_pages(ctx):
    _, pages = ctx.datasheet
    spec = ctx.spec
    land = spec.package.land_pattern
    missing = [pin.designator for pin in spec.symbol.pins if not 1 <= pin.source_page <= len(pages)]
    refs = spec.sources + ([spec.package.pin1_reference] if spec.package.pin1_reference else [])
    valid = all(ref.page <= len(pages) and (ref.table_or_figure or ref.note) for ref in refs)
    mechanical = any(re.search(r"package|mechanical|dimension|outline|\u5c01\u88c5|\u5c3a\u5bf8", ref.item, re.I)
                     for ref in spec.sources)
    pad_page = land.source_page
    return check(valid and mechanical and not missing and (pad_page is None or (
        pad_page <= len(pages) and any(ref.page == pad_page for ref in refs)
    )), f"{len(pages)} PDF pages; {len(refs)} figure/table references; invalid pin pages {missing}; "
        f"mechanical evidence {mechanical}; recommended lands page {pad_page}")


def land_source(ctx):
    land = ctx.spec.package.land_pattern
    if land.source == "datasheet_recommended":
        return check(bool(land.pads and land.source_page), f"manufacturer pattern, PDF page {land.source_page}")
    if ctx.spec.package.family == "custom":
        basis = [ref for ref in ctx.spec.sources if ref.page == land.source_page
                 and ref.item.casefold() == "ipc nominal calculation"
                 and "ipc-7351b" in ref.table_or_figure.casefold() and ref.note]
        return check(bool(land.no_recommended_pattern_reason and land.pads and basis),
                     f"explicit custom IPC lands, PDF page {land.source_page}; "
                     f"{land.no_recommended_pattern_reason}; calculation reference present: {bool(basis)}")
    return check(bool(land.no_recommended_pattern_reason and not land.source_page and not land.pads),
                 land.no_recommended_pattern_reason or "IPC calculation requires the reason manufacturer lands were unavailable")


def nominal(ctx):
    land = ctx.spec.package.land_pattern
    if land.source != "ipc_nominal":
        return na("explicit manufacturer land pattern")
    if ctx.spec.package.family == "custom":
        return na("manual custom land derivation recorded under R1-SPEC-004; no stock calculation")
    footprint = ctx.expected_fp
    ipc = ctx.standards.pcb.land_pattern.ipc_nominal
    if ctx.spec.package.family == "pin_header":
        dims = ctx.spec.package.dimensions
        limits = ctx.standards.pcb.process
        allowance = limits.tht_drill_allowance_mm
        hole = dims.tht_lead_diameter.high + (allowance.min + allowance.max)/2
        copper = hole + 2 * limits.min_tht_annular_ring_mm
        return check(all(abs(p.hole_mm-hole) <= 1e-9 and abs(p.width_mm-copper) <= 1e-9
                         and abs(p.height_mm-copper) <= 1e-9 for p in footprint.pads),
                     f"through-hole nominal drill {hole:.6g} mm, copper {copper:.6g} mm")
    data = [asdict(calc) for calc in footprint.ipc_calculations]
    return check(bool(data) and all(calc["table_ref"] and 0 <= calc["g_mm"] < calc["z_mm"] and calc["x_mm"] > 0
                                    and calc["density"] == land.ipc_density for calc in data),
                 f"{ipc.standard}; fabrication {ipc.fabrication_tolerance_mm:g} mm, "
                 f"placement {ipc.placement_tolerance_mm:g} mm; Z/G/X {data}")


def mapped_pads(spec, pin_names, pad_names):
    """Resolve explicit exceptions and reject unused, overlapping, or missing mappings."""
    mappings = spec.package.land_pattern.pin_mapping_exceptions
    mechanical, by_pin = set(), {}
    errors = []
    for exc in mappings:
        pin = exc.designator
        targets = set(exc.pad_designators)
        if len(targets) != len(exc.pad_designators):
            errors.append(f"duplicate targets for {pin}")
        if exc.kind == "mechanical":
            targets = targets or {pin}
            if pin in pin_names or mechanical & targets:
                errors.append(f"mechanical pad also assigned as a pin: {pin}")
            mechanical.update(targets)
        else:
            if pin in by_pin or pin not in pin_names:
                errors.append(f"duplicate or unknown pin exception: {pin}")
            if exc.kind == "no_pad":
                if targets:
                    errors.append(f"no_pad exception has targets: {pin}")
            else:
                targets = targets or {pin}
                if exc.kind == "multiple_pads" and len(targets) == 1 and pad_names.count(next(iter(targets))) < 2:
                    errors.append(f"multiple_pads has only one physical pad: {pin}")
            by_pin[pin] = (targets, exc.kind)
    target_owners = defaultdict(list)
    for pin in set(pin_names):
        targets, kind = by_pin.get(pin, ({pin}, None))
        for target in targets:
            target_owners[target].append((pin, kind))
    for target, users in target_owners.items():
        if len(users) > 1 and not any(kind == "shared" for _, kind in users):
            errors.append(f"pad {target} shared by undeclared pins {users}")
    expected = set(target_owners) | mechanical
    thermal = spec.package.dimensions.thermal_pad
    if thermal and thermal.designator not in target_owners:
        errors.append(f"exposed pad {thermal.designator} has no electrical pin mapping")
    if mechanical & target_owners.keys():
        errors.append(f"electrical/mechanical overlap: {sorted(mechanical & target_owners.keys())}")
    actual = set(pad_names)
    if expected != actual:
        errors.append(f"missing pads {sorted(expected-actual)}, excess pads {sorted(actual-expected)}")
    for pin, count in Counter(pin_names).items():
        if count > 1 and by_pin.get(pin, (None, None))[1] != "shared":
            errors.append(f"duplicate pin without shared exception: {pin}")
    for pad, count in Counter(pad_names).items():
        if count > 1 and not any(kind in {"shared", "multiple_pads"} for _, kind in target_owners.get(pad, ())):
            errors.append(f"duplicate pad without composite exception: {pad}")
    return errors


def spec_pins(ctx):
    pins = ctx.spec.symbol.pins
    errors = mapped_pads(ctx.spec, [p.designator for p in pins], [p.designator for p in ctx.expected_fp.pads])
    for pin in pins:
        normalized_name = pin.name.upper().replace(".", "").strip()
        nc = normalized_name in {"NC", "NO CONNECT", "RESERVED", "DNU", "DO NOT USE"}
        if nc and pin.electrical_type.casefold() not in {"nc", "no_connect", "passive"}:
            errors.append(f"pin {pin.designator} is {pin.name} but type is {pin.electrical_type}")
        if pin.hidden and not any(exc.designator == pin.designator for exc in
                                  ctx.spec.package.land_pattern.pin_mapping_exceptions):
            errors.append(f"hidden pin {pin.designator} needs a documented mapping exception")
    return check(not errors, "; ".join(errors) or f"{len(pins)} pin declarations and pad mappings")


def coordinates(ctx):
    package = ctx.spec.package
    standard = ctx.standards.pcb
    pin1_required = package.pin1_quadrant not in {"top_left", "left"}
    return check(package.units == standard.coordinates.units
                 and package.origin_convention in standard.coordinates.allowed_origins
                 and package.mounting_plane_z_mm == standard.model_3d.seating_plane_z_mm
                 and (not pin1_required or package.pin1_reference is not None),
                 f"{package.units}, {package.origin_convention}, {package.pin1_quadrant}, "
                 f"mounting Z {package.mounting_plane_z_mm:g} mm")


def spec_path(ctx):
    spec = ctx.spec
    expected = ("components", spec.category, spec.part_id, "spec.yaml")
    return check(ctx.spec_path.parts[-4:] == expected, f"Spec path {ctx.spec_path}")


def _symbol_body_bounds(symbol):
    rects = symbol["rectangles"]
    if rects:
        return union_bounds([
            point_bounds(((r["location_x_mil"], r["location_y_mil"]), (r["corner_x_mil"], r["corner_y_mil"])))
            for r in rects
        ])
    boxes = [point_bounds(((line["x1_mil"], line["y1_mil"]), (line["x2_mil"], line["y2_mil"])))
             for line in symbol.get("lines", ())]
    boxes.extend(arc_bounds(arc["cx_mil"], arc["cy_mil"], arc["radius_mil"], arc["start_deg"], arc["end_deg"])
                 for arc in symbol.get("arcs", ()))
    for ellipse in symbol.get("ellipses", ()):
        x, y, rx, ry = (ellipse[key] for key in ("cx_mil", "cy_mil", "rx_mil", "ry_mil"))
        boxes.append((x - rx, y - ry, x + rx, y + ry))
    boxes.extend(point_bounds(poly["points_mil"]) for poly in symbol.get("polygons", ()) if poly["points_mil"])
    return union_bounds(boxes) if boxes else None


def _mpn_layout_errors(ctx):
    """Check the saved model label against the saved symbol geometry."""
    symbol = ctx.symbol
    rules = ctx.standards.schematic
    bounds = _symbol_body_bounds(symbol)
    visible = {p["NAME"]: p for p in symbol["parameter_records"] if not flag(p.get("ISHIDDEN", ""))}
    mpn = visible.get("规格型号")
    if mpn is None or bounds is None:
        return []

    x, y = (_coord(mpn, axis) for axis in ("LOCATION.X", "LOCATION.Y"))
    left, bottom, _, _ = bounds
    pins = symbol["pins"]
    bottom_ends = [p["connection_y_mil"] for p in pins if p["orientation_deg"] == 270]
    expected_y = (min(bottom_ends) - rules.mpn_bottom_pin_gap_mil if bottom_ends
                  else bottom - rules.mpn_body_gap_mil)
    errors = []
    angle = mpn.get("ORIENTATION", "0")
    if (x, y) != (left, expected_y) or angle != "0":
        errors.append(f"规格型号 must be horizontal at ({left:g}, {expected_y:g}) mil, "
                      f"found ({x:g}, {y:g}) mil with ORIENTATION={angle}")

    def label_height(record):
        _, size = symbol["fonts"].get(int(record.get("FONTID", 1)), (None, rules.default_font.size_pt))
        return size * 1000 / 72

    label_top = y + label_height(mpn)
    if label_top >= bottom:
        errors.append("规格型号 has insufficient clearance from the symbol body")
    if any(label_top >= min(p["body_y_mil"], p["connection_y_mil"]) for p in pins):
        errors.append("规格型号 has insufficient clearance from pin lines")
    for name in ("Designator", "Comment"):
        if (label := visible.get(name)) and label_top >= _coord(label, "LOCATION.Y") - label_height(label):
            errors.append(f"规格型号 has insufficient clearance from {name}")
    return errors


def parameters(ctx):
    symbol = ctx.symbol
    actual = symbol["parameters"]
    expected = ctx.expected_symbol.parameters
    rules = ctx.standards.schematic
    required = set(rules.required_parameters)
    missing = sorted(required - actual.keys())
    unexpected = sorted(actual.keys() - required)
    empty = sorted(key for key in required & actual.keys()
                   if key not in rules.allow_empty_parameters and not actual[key].strip())
    mismatch = [(key, expected[key], actual[key]) for key in sorted(required & actual.keys())
                if expected[key] != actual[key]]
    errors = symbol_name_errors(ctx.spec, ctx.standards)
    for label, values in (("missing", missing), ("unexpected", unexpected), ("empty", empty),
                          ("differences from Spec", mismatch), ("duplicates", symbol["duplicate_parameters"])):
        if values:
            errors.append(f"{label} {values}")

    for record in symbol["parameter_records"]:
        name = record["NAME"]
        expected_record = "34" if name == "Designator" else "41"
        if name == "Description" or record["RECORD"] != expected_record:
            errors.append(f"unexpected RECORD={record['RECORD']} for {name}")
        if name in required and name != "Description":
            hidden = flag(record.get("ISHIDDEN", ""))
            should_be_hidden = name not in rules.visible_parameters
            if hidden != should_be_hidden:
                visibility = "hidden" if should_be_hidden else "visible"
                errors.append(f"{name} must be {visibility}")
    if symbol["description"] != expected["Description"]:
        errors.append("COMPONENTDESCRIPTION differs from Spec")

    kind = actual.get("类型")
    prefix = rules.component_types.get(kind)
    if prefix is None:
        errors.append(f"invalid 类型 {kind!r}")
    elif actual.get("Designator") != prefix + "?":
        errors.append(f"Designator {actual.get('Designator')!r} must be {prefix + '?'!r} for 类型 {kind!r}")
    detail_rule = rules.parameter_detail_rules.get(kind)
    if detail_rule and not detail_rule.matches(actual.get("参数", "")):
        errors.append(f"参数 for {kind!r} must match {detail_rule.template}, e.g. {detail_rule.examples[0]!r}")
    if actual.get("是否空贴") not in rules.dnp_values:
        errors.append(f"invalid 是否空贴 {actual.get('是否空贴')!r}")
    footprint = ctx.spec.package.footprint_name
    if actual.get("封装") != footprint:
        errors.append(f"封装 {actual.get('封装')!r} must equal {footprint!r}")
    errors.extend(_mpn_layout_errors(ctx))
    return check(not errors, "; ".join(errors) or f"{len(required)} schematic parameters match the Spec")


def _graphic_matches(saved, target):
    if (saved["owner_part_id"], saved["line_width"], saved["color"]) != (
        target.part_id, target.line_width, target.color_bgr
    ):
        return False
    if isinstance(target, (SymbolEllipse, SymbolPolygon)) and (
        saved["is_solid"] != target.is_solid
        or (target.is_solid and saved["area_color"] != target.area_color_bgr)
    ):
        return False

    def close(a, b):
        return abs(a - b) <= 0.05 + 1e-9

    def same_points(a, b):
        return all(close(x1, x2) and close(y1, y2) for (x1, y1), (x2, y2) in zip(a, b, strict=True))

    if isinstance(target, SymbolLine):
        a = ((saved["x1_mil"], saved["y1_mil"]), (saved["x2_mil"], saved["y2_mil"]))
        b = ((target.x1_mil, target.y1_mil), (target.x2_mil, target.y2_mil))
        return same_points(a, b) or same_points(a[::-1], b)
    if isinstance(target, SymbolPolygon):
        a, b = tuple(saved["points_mil"]), target.points_mil
        return len(a) == len(b) and any(
            same_points(points[i:] + points[:i], b) for points in (a, a[::-1]) for i in range(len(points))
        )
    if not close(saved["cx_mil"], target.cx_mil) or not close(saved["cy_mil"], target.cy_mil):
        return False
    if isinstance(target, SymbolEllipse):
        return close(saved["rx_mil"], target.rx_mil) and close(saved["ry_mil"], target.ry_mil)
    return close(saved["radius_mil"], target.radius_mil) and all(
        abs((saved[key] - getattr(target, key) + 180) % 360 - 180) <= 0.1 + 1e-9
        for key in ("start_deg", "end_deg")
    )


def _unmatched_graphics(saved, targets):
    # Find a one-to-one assignment even when tolerance windows overlap.
    candidates = [[i for i, item in enumerate(saved) if _graphic_matches(item, target)] for target in targets]
    assignments = {}

    def assign(target_index, seen):
        for i in candidates[target_index]:
            if i in seen:
                continue
            seen.add(i)
            if i not in assignments or assign(assignments[i], seen):
                assignments[i] = target_index
                return True
        return False

    missing = [target for i, target in enumerate(targets) if not assign(i, set())]
    return missing, [item for i, item in enumerate(saved) if i not in assignments]


def body_style(ctx):
    rectangles = ctx.symbol["rectangles"]
    if ctx.expected_symbol.graphics:
        errors = [f"unexpected RECORD=14 rectangles: {len(rectangles)}"] if rectangles else []
        counts = []
        for kind, primitive in (("lines", SymbolLine), ("arcs", SymbolArc),
                                ("ellipses", SymbolEllipse), ("polygons", SymbolPolygon)):
            saved = ctx.symbol.get(kind, ())
            targets = [item for item in ctx.expected_symbol.graphics if isinstance(item, primitive)]
            counts.append(f"{kind}: expected {len(targets)}, found {len(saved)}")
            missing, extra = _unmatched_graphics(saved, targets)
            if missing or extra:
                errors.append(f"{kind} missing {missing}, unexpected {extra}")
        return check(not errors, "; ".join(counts + errors))

    part_count = ctx.expected_symbol.part_count
    part_ids = [rect.get("owner_part_id", 1) for rect in rectangles]
    expected_ids = set(range(1, part_count + 1))
    style = ctx.standards.schematic.body_style
    expected = (style.is_solid, style.fill_color_bgr, style.line_color_bgr)
    actual = [(rect["is_solid"], rect["area_color"], rect["color"]) for rect in rectangles]
    return check(len(rectangles) == part_count and set(part_ids) == expected_ids
                 and all(values == expected for values in actual),
                 f"RECORD=14 parts: expected {sorted(expected_ids)}, found {part_ids}; "
                 f"(IsSolid, AreaColor, Color): expected {expected}, found {actual}")


def pin_attributes(ctx):
    def electrical(pin):
        return _ELECTRICAL[re.sub(r"[ -]+", "_", pin.electrical_type.casefold())]

    part_count = ctx.symbol.get("part_count", 1)
    expected_count = ctx.expected_symbol.part_count
    expected = Counter((p.part_id, p.designator, p.name, electrical(p), _ORIENTATION[p.side], p.hidden)
                       for p in ctx.expected_symbol.pins)
    actual = Counter((p["owner_part_id"], p["designator"], p["name"], p["electrical_type"],
                      p["orientation_deg"], p["is_hidden"])
                     for p in ctx.symbol["pins"])
    return check(part_count == expected_count and expected == actual,
                 f"part count: expected {expected_count}, found {part_count}; pins {sum(actual.values())}; "
                 f"missing {list((expected-actual).elements())}; unexpected {list((actual-expected).elements())}")


def pin_grid(ctx):
    grid = ctx.standards.schematic.grid_mil
    errors = [(p["designator"], p["connection_x_mil"], p["connection_y_mil"]) for p in ctx.symbol["pins"]
              if any(abs(p[k] - round(p[k] / grid) * grid) > 1e-8
                     for k in ("connection_x_mil", "connection_y_mil"))]
    return check(not errors and bool(ctx.symbol["pins"]), f"{grid:g} mil grid; off-grid electrical ends {errors}")


def pin_length(ctx):
    expected_lengths = {(p.part_id, p.designator): p.pin_length_mil for p in ctx.expected_symbol.pins}
    errors = []
    for pin in ctx.symbol["pins"]:
        key = pin["owner_part_id"], pin["designator"]
        actual, expected = pin["length_mil"], expected_lengths.get(key)
        if actual != expected:
            errors.append((key, expected, actual))
    return check(not errors, f"inconsistent lengths (part/pin, expected mil, saved mil) {errors}")


def font(ctx):
    symbol, expected = ctx.symbol, ctx.standards.schematic.default_font
    fonts = symbol["fonts"]
    labels = [(p["NAME"], int(p.get("FONTID", 1))) for p in symbol["parameter_records"]]
    for index, pin in enumerate(symbol["pins"]):
        if pin["is_hidden"]:
            continue
        settings = symbol["pin_text"].get(index, {})
        for label in ("name", "designator"):
            if pin[f"show_{label}"]:
                custom = settings.get(label, {}).get("font_id")
                labels.append((f"pin {pin['designator']} {label}", 1 if custom is None else custom))
    wrong_fonts = [(name, font_id, fonts.get(font_id)) for name, font_id in labels
                   if fonts.get(font_id) != (expected.family, expected.size_pt)]
    show_names = ctx.expected_symbol.show_pin_names
    pin_conflicts = [(p["owner_part_id"], p["designator"]) for p in symbol["pins"]
                     if not p["is_hidden"] and (not p["show_designator"] or p["show_name"] != show_names)]
    visible = [(p["owner_part_id"], p["body_x_mil"], p["body_y_mil"], p["orientation_deg"])
               for p in symbol["pins"] if not p["is_hidden"]]
    endpoints = [(p["owner_part_id"], p["connection_x_mil"], p["connection_y_mil"])
                 for p in symbol["pins"] if not p["is_hidden"]]
    duplicates = len(visible) != len(set(visible)) or len(endpoints) != len(set(endpoints))
    layout_errors = _mpn_layout_errors(ctx)
    return check(not wrong_fonts and not pin_conflicts and not duplicates and not layout_errors,
                 f"required {expected.family} {expected.size_pt:g} pt; wrong label fonts {wrong_fonts}; "
                 f"incorrect pin label visibility {pin_conflicts}; overlapping pins {duplicates}; "
                 f"model layout {layout_errors}")


def grouping(ctx):
    expected = ctx.expected_symbol.pins
    actual = ctx.symbol["pins"]
    groups = {(p.part_id, _ORIENTATION[p.side], p.designator): p.group for p in expected}
    sides = defaultdict(list)
    missing = []
    for pin in actual:
        part_id, angle, designator = pin["owner_part_id"], pin["orientation_deg"], pin["designator"]
        sides[part_id, angle].append(pin)
        if (part_id, angle, designator) not in groups:
            missing.append((part_id, angle, designator))
    broken = []
    for (part_id, angle), pins in sides.items():
        axis = "body_y_mil" if angle in (0, 180) else "body_x_mil"
        pins.sort(key=lambda p: p[axis])
        ordered = [groups.get((part_id, angle, p["designator"])) for p in pins]
        runs = [g for i, g in enumerate(ordered) if g and (i == 0 or g != ordered[i - 1])]
        if len(runs) != len(set(runs)):
            broken.append((part_id, angle, runs))
    return check(not missing and not broken, f"pins on other parts or sides {missing}; noncontiguous groups {broken}")


def read_datasheet(spec_path, spec):
    path = datasheet_path(spec_path, spec)
    with pymupdf.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass:
            raise ValueError(f"datasheet is not a readable PDF: {path}")
        return path, [page.get_text() for page in doc]


SPEC_AND_SYMBOL_CHECKS = {
    "R1-SPEC-001": spec_path, "R1-SPEC-002": source_identity, "R1-SPEC-003": source_pages,
    "R1-SPEC-004": land_source, "R1-SPEC-005": nominal, "R1-SPEC-006": spec_pins,
    "R1-SPEC-007": coordinates, "R2-SCH-001": parameters, "R2-SCH-002": pin_attributes,
    "R2-SCH-003": pin_grid, "R2-SCH-004": pin_length, "R2-SCH-005": font, "R2-SCH-006": grouping,
    "R2-SCH-007": body_style,
}
