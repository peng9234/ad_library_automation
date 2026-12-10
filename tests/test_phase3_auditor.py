"""Saved AD23 fixtures, independent FreeCAD audit and publication fault injection."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
from types import SimpleNamespace
import zlib

import olefile
import pymupdf
import pytest
import yaml
from pydantic import ValidationError
from shapely.geometry import Point

from tools.ad_builder import runner
from tools.ad_builder.backup import create_backup, library_paths
from tools.auditor import engine, pcblib_parser, publish
from tools.auditor._binary import Reader
from tools.auditor.component_rules import SPEC_AND_SYMBOL_CHECKS, read_datasheet, source_identity
from tools.auditor.model_rules import _targets, direction
from tools.auditor.pcb_geometry import hole_shape, nearest
from tools.auditor.pcb_rules import pin_one_mark
from tools.auditor.pcblib_parser import COORD_MM, _pad, normalize_footprint, parse_pcblib
from tools.auditor.report import RULE_IDS
from tools.auditor.schlib_parser import _symbol, normalize_symbol, parse_schlib
from tools.catalog import register_catalog_entry
from tools.cli import main
from tools.config import load_audit_rules, load_design_standards
from tools.model3d.builder import build_3d
from tools.spec import ComponentSpec, load_spec
from tools.spec.naming import manufacturer_slug, sanitize_symbol_model
from tools.spec.geometry import ResolvedPad, resolve_footprint, resolve_symbol

FIXTURE = Path(__file__).parent / "fixtures" / "ad23_sot23_6"
STEP_SHA = "9398f4bc92c01546e724caff4d977a24c6d212f9d730c98ebdebd91d031a1a51"
TARGET = "SOT23_6"


def test_nearest_mask_opening_uses_contours_and_keeps_coincident_pairs():
    a = Point(0, 0).buffer(1)
    b = Point(1.9, 1.9).buffer(1)
    c = Point(5, 5).buffer(1)
    assert nearest([("a", a), ("b", b), ("c", c)]) == (a.distance(b), "a", "b")
    assert nearest([("a", a), ("b", b), ("c", c), ("d", c)]) == (0, "c", "d")


def test_declared_bga_pin1_overrides_first_symbol_pin():
    path = Path(__file__).resolve().parents[1] / "components/ic/ROCKCHIP_RK3576/spec.yaml"
    standards = load_design_standards()
    spec = load_spec(path, standards=standards)
    assert spec.symbol.pins[0].designator != "A1"
    expected = resolve_footprint(spec, standards)
    x, y = expected.pin1_marker.center_mm
    assert x < expected.body_bounds.xmin and y == 8.25

    dot = dict(layer="TopOverlay", cx_mm=x, cy_mm=-y, radius_mm=.075,
               start_deg=0, end_deg=360, width_mm=.15)
    expected = SimpleNamespace(body_bounds=expected.body_bounds,
                               pin1_marker=SimpleNamespace(center_mm=(x, -y), diameter_mm=.30))
    footprint = dict(arcs=[dot], pads=[], tracks=[], fills=[], other=[])
    ctx = SimpleNamespace(spec=spec, standards=standards, footprint=footprint, expected_fp=expected)
    assert pin_one_mark(ctx).status == "FAIL"


@pytest.mark.parametrize("part_id", ["DIODES_BZT52C16_7_F", "DIODES_BZT52C4V7SQ_7_F"])
def test_mpn_reconstructed_from_datasheet_ordering_template(part_id):
    path = Path(__file__).resolve().parents[1] / "components/discrete" / part_id / "spec.yaml"
    spec = load_spec(path)
    pdf, pages = read_datasheet(path, spec)
    ctx = SimpleNamespace(spec=spec, datasheet=(pdf, pages))
    assert source_identity(ctx).status == "PASS"

    wrong_suffix = spec.model_copy(deep=True)
    wrong_suffix.metadata.mpn = spec.metadata.mpn.replace("-7-F", "-13-F")
    assert source_identity(SimpleNamespace(spec=wrong_suffix, datasheet=ctx.datasheet)).status == "FAIL"

    without_template = [page.replace(spec.metadata.datasheet_order_code_template, "") for page in pages]
    assert source_identity(SimpleNamespace(spec=spec, datasheet=(pdf, without_template))).status == "FAIL"


def test_custom_cathode_band_round_trip(tmp_path):
    standards = load_design_standards()
    path = Path(__file__).resolve().parents[1] / "components/discrete/DIODES_1N4148WS_7_F/spec.yaml"
    spec = load_spec(path, standards=standards)
    result = build_3d(path, standards=standards, models_dir=tmp_path / "models", audit_dir=tmp_path / "audit")
    ctx = SimpleNamespace(spec=spec, standards=standards, expected_fp=resolve_footprint(spec, standards),
                          measurements=(result.metrics,))
    assert direction(ctx).status == "PASS"

    # Missing or mirrored STEP features cannot satisfy the printed cathode orientation.
    without_band = deepcopy(result.metrics)
    without_band["solids"] = [
        solid for solid in without_band["solids"] if solid["bbox_mm"]["zmin"] < 1.089
    ]
    ctx.measurements = (result.metrics, without_band)
    assert direction(ctx).status == "FAIL"

    ctx.measurements = (result.metrics,)
    band = (spec.package.model3d.polarity_band
            or next(part for part in spec.package.model3d.custom_primitives if part.polarity_band))
    x, y, z = band.origin_mm
    band.origin_mm = (-x - band.size_mm[0], y, z)
    assert direction(ctx).status == "FAIL"


@pytest.mark.parametrize(("pin_names", "band_side", "status"), [
    (("A", "K"), "right", "PASS"),
    (("A", "K"), "left", "FAIL"),
    (("Cathode", "A"), "left", "PASS"),
    (("Cathode", "A"), "right", "FAIL"),
    (("A", " c "), "right", "PASS"),
])
def test_diode_polarity_band_follows_cathode_pad(pin_names, band_side, status):
    path = Path(__file__).resolve().parents[1] / "components/discrete/VISHAY_BZT52C16_E3_08/spec.yaml"
    standards = load_design_standards()
    spec = load_spec(path, standards=standards)
    for pin, name in zip(spec.symbol.pins, pin_names, strict=True):
        pin.name = name
    band = spec.package.model3d.polarity_band
    x, y, z = band.origin_mm
    width, length, depth = band.size_mm
    if band_side == "left":
        x = -x - width
        band.origin_mm = (x, y, z)
    # Give each placement a matching solid so only the cathode side can decide the result.
    measured = {"solids": [
        {"bbox_mm": dict(xmin=x, xmax=x + width, ymin=y, ymax=y + length, zmin=z, zmax=z + depth),
         "volume_mm3": width * length * depth},
    ]}
    ctx = SimpleNamespace(spec=spec, standards=standards, expected_fp=resolve_footprint(spec, standards),
                          measurements=(measured,))
    result = engine.CHECKS["R4-3D-005"](ctx)
    expected_side = "left" if pin_names[0] == "Cathode" else "right"
    assert result.status == status, result.detail
    assert f"Pin 1 left; cathode band side {expected_side}" in result.detail


@pytest.mark.parametrize(("extra_pad_x", "status"), [(1.7, "PASS"), (0, "FAIL"), (-1.7, "FAIL")])
def test_diode_cathode_pads_must_agree_on_band_side(extra_pad_x, status):
    path = Path(__file__).resolve().parents[1] / "components/discrete/VISHAY_BZT52C16_E3_08/spec.yaml"
    standards = load_design_standards()
    spec = load_spec(path, standards=standards)
    fp = resolve_footprint(spec, standards)
    cathode_pad = next(pad for pad in fp.pads if pad.designator == "2")
    pads = [*fp.pads, cathode_pad.model_copy(update={"x_mm": extra_pad_x})]
    ctx = SimpleNamespace(
        spec=spec, standards=standards, expected_fp=SimpleNamespace(pads=pads, body_bounds=fp.body_bounds),
        measurements=({"solids": [{
            "bbox_mm": dict(xmin=0.94, xmax=1.11, ymin=-0.63, ymax=0.63, zmin=1.16, zmax=1.175),
            "volume_mm3": 0.17 * 1.26 * 0.015,
        }]},),
    )
    result = engine.CHECKS["R4-3D-005"](ctx)
    expected_side = "right" if status == "PASS" else "left"
    assert result.status == status, result.detail
    assert f"cathode band side {expected_side}" in result.detail


@pytest.fixture
def workspace(tmp_path):
    standards = load_design_standards()
    standards.library_files.schematic = str(tmp_path / "library" / "Common.SchLib")
    standards.library_files.pcb = str(tmp_path / "library" / "Common.PcbLib")
    standards.library_files.models_3d = str(tmp_path / "library" / "3d_models")
    standards.library_files.backups = str(tmp_path / "library" / "backups")
    spec_path = tmp_path / "components" / "ic" / TARGET / "spec.yaml"
    spec_path.parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE / "spec.yaml", spec_path)
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((60, 60), "Common Library Reference SOT23_6 Revision 1\nFigure 1. Package outline and pin numbering")
        document.save(spec_path.with_name("fixture.pdf"))
    archive = Path(standards.library_files.models_3d) / (TARGET + ".step")
    archive.parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE / archive.name, archive)
    batch = create_backup(TARGET, standards)
    sch, pcb = tmp_path / "Common.SchLib", tmp_path / "Common.PcbLib"
    shutil.copyfile(FIXTURE / sch.name, sch)
    shutil.copyfile(FIXTURE / pcb.name, pcb)
    _upgrade_schematic_fixture(sch)
    catalog = tmp_path / "CATALOG.yaml"
    catalog.write_text("schema_version: 1\ncomponents: []\n", encoding="utf-8")
    return SimpleNamespace(root=tmp_path, spec=spec_path, archive=archive, standards=standards,
                           backup=batch.batch_dir, sch=sch, pcb=pcb, catalog=catalog)


def _audit(w, **kwargs):
    args = dict(schlib=w.sch, pcblib=w.pcb, backup_dir=w.backup, standards=w.standards)
    return engine.audit_component(w.spec, **(args | kwargs))


def _result(report, rule_id):
    return next(item for item in report.rules if item.rule_id == rule_id)


def _blocked(report, *rule_ids):
    assert not report.passed and report.blocker_count > 0
    for rule_id in rule_ids:
        row = _result(report, rule_id)
        assert (row.status, row.severity) == ("FAIL", "BLOCKER"), row


@pytest.fixture
def datasheet_audit(tmp_path):
    spec_path = tmp_path / "spec.yaml"
    standards = load_design_standards()

    def audit(pages, *, filename="fixture.pdf", metadata=None, source=None, graphic=None, pdf_metadata=None):
        data = yaml.safe_load((FIXTURE / "spec.yaml").read_text(encoding="utf-8"))
        data["metadata"].update({"manufacturer": "Fixture", "datasheet_file": filename, **(metadata or {})})
        model = sanitize_symbol_model(data["metadata"]["mpn"])
        data["symbol"]["name"] = f"{model}_{manufacturer_slug(data['part_id'])}"
        if source is not None:
            data["sources"] = [source] if isinstance(source, dict) else source
        spec_path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
        with pymupdf.open() as document:
            for content in pages:
                page = document.new_page()
                if content:
                    page.insert_text((36, 60), content, fontsize=5,
                                     fontname="helv" if content.isascii() else "china-s")
            if graphic == "vector":
                document[0].draw_rect((36, 100, 200, 150))
            if isinstance(graphic, int):
                for i in range(graphic):
                    document[0].draw_line((36, 100 + i), (200, 100 + i))
            if graphic == "scan":
                pixmap = pymupdf.Pixmap(pymupdf.csGRAY, 1, 1, b"\x00", False)
                document[0].insert_image((36, 100, 200, 150), pixmap=pixmap)
            if pdf_metadata:
                document.set_metadata(pdf_metadata)
            document.save(tmp_path / filename)
        ctx = engine.AuditInputs(spec_path, standards, None, None, None, None, None)
        return engine.CHECKS["R1-SPEC-002"](ctx)

    return audit


@pytest.mark.parametrize(("ordering_text", "base_text", "mpn", "status"), [
    ("BZT52C2V2-E3-08 to BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "PASS"),
    ("BZT52C2V2-E3-08 – BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "PASS"),
    ("BZT52C2V2-E3-08 - BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "PASS"),
    ("BZT52C2V2-E3-08 to\nBZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "PASS"),
    ("BZT52C2V2-E8-08 to BZT52C75-E8-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08 to BZT52C75-E8-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZX84C2V2-E3-08 to BZX84C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52B2V2-E3-08 to BZT52B75-E3-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08 to BZT52C75-E3-08", "BZT52C160", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08 to BZT52C75-E3-08", "BZT52C16-E8-08", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08, BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08-BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C75-E3-08 to BZT52C75-E3-08", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08 to BZT52C75-E3-08-MORE", "BZT52C16", "BZT52C16-E3-08", "FAIL"),
    ("BZT52C2V2-E3-08 to BZT52C75-E3-08", "BZT52C16", "BZT52C16-E8-08", "FAIL"),
])
def test_mpn_reconstructed_from_printed_ordering_range(datasheet_audit, ordering_text, base_text, mpn, status):
    outcome = datasheet_audit(
        [f"Vishay Semiconductors SOD-123 Rev. 1.1\n{ordering_text}", base_text],
        metadata=dict(manufacturer="Vishay Semiconductors", package_variant="SOD-123",
                      datasheet_revision="Rev. 1.1", mpn=mpn, datasheet_mpn_match="BZT52C16",
                      datasheet_order_code_template="(Type Number)-E3-08"),
    )
    assert outcome.status == status, outcome.detail
    if status == "PASS":
        assert "ordering range on PDF page 1" in outcome.detail


@pytest.mark.parametrize(("revision", "printed", "status"), [
    ("1.3", "Nov. 2023 V1.3", "PASS"),
    ("V1.3", "Nov. 2023 V1.3", "PASS"),
    ("MARCH 2007", "SCES516I–DECEMBER 2003–REVISED MARCH 2007", "PASS"),
    ("SCES516I", "SCES516I–DECEMBER 2003–REVISED MARCH 2007", "PASS"),
    ("Rev.A.8", "Rev.A.8", "PASS"),
    ("A.8", "Rev.A.8", "PASS"),
    ("B", "Rev.B", "PASS"),
    ("A", "VER: A", "PASS"),
    ("A0", "版次：A0", "PASS"),
    ("A0", "修订：A0", "PASS"),
    ("2021.5", "2021.5", "PASS"),
    ("A0", "A0", "FAIL"),
    ("A", "Rev.A.8", "FAIL"),
    ("V1.3", "V1.30", "FAIL"),
    ("SCES516I", "XSCES516IX", "FAIL"),
    ("2021.5", "2021.50", "FAIL"),
    ("1.3", "V1.3.2", "FAIL"),
])
def test_datasheet_revision_tokens(datasheet_audit, revision, printed, status):
    result = datasheet_audit([f"Fixture SOT23_6\n{printed}"], metadata={"datasheet_revision": revision})
    assert result.status == status, result
    if status == "FAIL":
        assert "revision evidence absent" in result.detail


@pytest.mark.parametrize(("revision", "pdf_metadata", "evidence"), [
    ("2026-04-10", {"creationDate": "D:20260410122548+09'00'"}, "creationDate"),
    ("2026-04-10", {"creationDate": "D:20260409", "modDate": "D:20260410122548Z"}, "modDate"),
    ("2026-04-10", {"creationDate": "D:20260411"}, None),
    ("2026-04-10", {"title": "D:20260410"}, None),
    ("2026-04-10", {"creationDate": "D:202604100"}, None),
    ("2026-02-30", {"creationDate": "D:20260230"}, None),
    ("2026.4.10", {"creationDate": "D:20260410"}, None),
])
def test_datasheet_pdf_revision_date(datasheet_audit, revision, pdf_metadata, evidence):
    result = datasheet_audit(["Fixture SOT23_6 catalog"], metadata={"datasheet_revision": revision},
                             pdf_metadata=pdf_metadata)
    assert result.status == ("PASS" if evidence else "FAIL"), result
    assert (f"PDF {evidence} metadata" if evidence else "revision evidence absent") in result.detail


@pytest.mark.parametrize(("declared_mpn", "printed_mpn", "match", "status"), [
    ("74HC14D-653", "74HC14D", None, "FAIL"),
    ("74HC14D-653", "74HC14D", "74HC14D", "PASS"),
    ("74HC14D,653", "74HC14D,653", "74HC14D", "PASS"),
    ("74HC14D-653", "74HC14DX", "74HC14D", "FAIL"),
    ("74HC14D-653", "74HC14D", "74HC14", "FAIL"),
    ("74HC14D-653", "unrelated", "unrelated", "FAIL"),
    ("AOD2610", "AOD2610-VB", "AOD2610-VB", "PASS"),
    ("AOD2610", "AOD2610-VBX", "AOD2610-VB", "FAIL"),
    ("XL-2020RGBC-2812B", "XL-2020RGBC-WS2812B", "XL-2020RGBC-WS2812B", "PASS"),
    ("XL-2020RGBC-2812B", "XL-1010RGBC-WS2812B", "XL-1010RGBC-WS2812B", "FAIL"),
    ("BM02B-GHS-TBT(LF)(SN)", "BM02B-GHS-TBT", "BM02B-GHS-TBT", "PASS"),
    ("BM05B-GHS-TBT(LF)(SN)(N)", "BM05B-GHS-TBT", "BM05B-GHS-TBT", "PASS"),
    ("SM04B-GHS-TB(N)", "SM04B-GHS-TB", "SM04B-GHS-TB", "PASS"),
    ("BM02B-GHS-TBTLFSN", "BM02B-GHS-TBT", "BM02B-GHS-TBT", "FAIL"),
    ("BM02B-GHS-TBT-LF-SN", "BM02B-GHS-TBT", "BM02B-GHS-TBT", "FAIL"),
    ("BM02B-GHS-TBT(LF)(S-N)", "BM02B-GHS-TBT", "BM02B-GHS-TBT", "FAIL"),
    ("AFC24-S04FIA-00", "AFC24-S**F**-00", "AFC24-S**F**-00", "PASS"),
    ("AFC24-S04FIA-00", "AFC24-S08FIA-00", "AFC24-S**F**-00", "FAIL"),
    ("AFC24-S04FIA-00", "AFC24-S**X**-00", "AFC24-S**X**-00", "FAIL"),
    ("AFC24-S04FIA-00", "*", "*", "FAIL"),
    ("0.5K-A-60PBF", "0.5K-A-nPBF", "0.5K-A-nPBF", "PASS"),
    ("HC-FPC-05-10-30RLTAG", "HC-FPC-05-10-NRLTAG", "HC-FPC-05-10-NRLTAG", "PASS"),
    ("HC-1.25-2PWT", "HC-1.25-NPWT", "HC-1.25-NPWT", "PASS"),
    ("HC-1.25-6PWT", "HC-1.25-NPWT", "HC-1.25-NPWT", "PASS"),
    ("HC-1.25-4PLT", "HC-1.25-NPLT", "HC-1.25-NPLT", "PASS"),
    ("HC-1.25-5PLT", "HC-1.25-NPLT", "HC-1.25-NPLT", "PASS"),
    ("GH1.25-4PWB", "GH1.25-NPWB", "GH1.25-NPWB", "PASS"),
    ("ABCD-4", "ABCD-x", "ABCD-x", "PASS"),
    ("ABCD-12", "ABCD-XX", "ABCD-XX", "PASS"),
    ("ABCD-123", "ABCD-XX", "ABCD-XX", "FAIL"),
    ("ABCD-A", "ABCD-N", "ABCD-N", "FAIL"),
    ("ABCD-1", "ABCD-XXX", "ABCD-XXX", "FAIL"),
    ("ABC-1", "ABC-N", "ABC-N", "FAIL"),
    ("ABC-12", "ABC-XX", "ABC-XX", "FAIL"),
    ("ABCD-1-2", "ABCD-N-X", "ABCD-N-X", "FAIL"),
    ("0.5K-A-60PBF", "0.5K-A-8PBF", "0.5K-A-nPBF", "FAIL"),
])
def test_datasheet_mpn_match(datasheet_audit, declared_mpn, printed_mpn, match, status):
    result = datasheet_audit([f"Fixture {printed_mpn} SOT23_6 Rev. 1"],
                             metadata={"mpn": declared_mpn, "datasheet_mpn_match": match})
    assert result.status == status, result


@pytest.mark.parametrize("spec_path", [
    "passive/LITTELFUSE_0452_500MRL/spec.yaml",
    "passive/LITTELFUSE_0452002_MRL/spec.yaml",
    "ic/ST_STM32G473MEY6TR/spec.yaml",
    "ic/ST_STM32G473VEH6/spec.yaml",
    "ic/ST_STM32G473PEI6/spec.yaml",
])
def test_datasheet_mpn_tokens_from_manufacturer_tables(spec_path):
    path = Path(__file__).resolve().parents[1] / "components" / spec_path
    ctx = engine.AuditInputs(path, load_design_standards(), None, None, None, None, None)
    identity = engine.CHECKS["R1-SPEC-002"]
    outcome = identity(ctx)
    assert outcome.status == "PASS" and "ordering tokens verified" in outcome.detail, outcome

    ctx.spec.metadata.mpn += "ZZ"
    outcome = identity(ctx)
    assert outcome.status == "FAIL" and "ordering tokens yield" in outcome.detail, outcome


@pytest.mark.parametrize(("tokens", "printed", "absent"), [
    (["0452", ".500", "M", "R", "L"], "(0452)\n.500 / m, R - l", None),
    (["0452", "002.", "M", "R", "L"], "0452\n002. M R L", None),
    (["0452", ".999", "M", "R", "L"], "0452 .500 M R L", ".999"),
    (["0452", ".500", "M", "R", "ZZ"], "0452 .500 M R L", "ZZ"),
    (["0452", ".500"], "0452 0.500 ..500 .5000", ".500"),
    (["0452", "002."], "0452 1002. 002.0 002..", "002."),
    (["0452", "01.5"], "0452 01X5", "01.5"),
    (["0452", "M"], "10452 0452A M", "0452"),
    (["0452", "M"], "0452 0452M MR ARM", "M"),
])
def test_datasheet_mpn_tokens_require_literal_standalone_codes(datasheet_audit, tokens, printed, absent):
    result = datasheet_audit(["Fixture SOT23_6 Rev. 1", printed],
                             metadata={"mpn": "".join(tokens).lower(), "datasheet_mpn_tokens": tokens})
    if absent is None:
        assert result.status == "PASS" and "ordering tokens verified" in result.detail, result
    else:
        assert result.status == "FAIL" and f"ordering tokens absent: {[absent]}" in result.detail, result


@pytest.mark.parametrize(("prefix", "suffix", "page", "status"), [
    ("ES2", "DF", 1, "PASS"),
    ("ES2", "BF", 1, "PASS"),
    ("ES2", "X", 1, "FAIL"),
    ("ES2", "200", 1, "FAIL"),
    ("ES2", "DF", 3, "FAIL"),
    ("ES2", "DF", 5, "FAIL"),
    ("ITEM", "DF", 1, "FAIL"),
])
def test_datasheet_series_table_checks_the_cited_family_columns(prefix, suffix, page, status):
    path = Path(__file__).resolve().parents[1] / "components/discrete/JSCJ_ES2DF/spec.yaml"
    ctx = engine.AuditInputs(path, load_design_standards(), None, None, None, None, None)
    ctx.spec.metadata.mpn = prefix + suffix
    ctx.spec.metadata.datasheet_series_table.prefix = prefix
    ctx.spec.metadata.datasheet_series_table.suffix = suffix
    ctx.spec.metadata.datasheet_series_table.page = page
    result = source_identity(ctx)
    assert result.status == status and f"{prefix} + {suffix}" in result.detail, result


@pytest.mark.parametrize(("match", "status"), [(None, "FAIL"), ("Texas Instruments", "PASS")])
def test_datasheet_manufacturer_match(datasheet_audit, match, status):
    result = datasheet_audit(["Texas Instruments SOT23_6 Rev. 1"],
                             metadata={"manufacturer": "TI", "datasheet_manufacturer_match": match})
    assert result.status == status, result


def test_datasheet_manufacturer_logo_requires_review_and_matching_image():
    root = Path(__file__).resolve().parents[1]
    spec_path = root / "components/discrete/XINGLIGHT_XL_1010RGBC_WS2812B/spec.yaml"
    ctx = engine.AuditInputs(spec_path, load_design_standards(), None, None, None, None, None)
    check_identity = engine.CHECKS["R1-SPEC-002"]
    assert check_identity(ctx).status == "PASS"
    ctx.spec.metadata.datasheet_manufacturer_logo.sha256 = "0" * 64
    assert check_identity(ctx).status == "FAIL"
    ctx.spec.metadata.datasheet_manufacturer_logo = load_spec(spec_path).metadata.datasheet_manufacturer_logo
    ctx.spec.sources.pop(0)
    assert check_identity(ctx).status == "FAIL"


def test_custom_ipc_land_source_and_thermal_contacts():
    root = Path(__file__).resolve().parents[1]
    spec_path = root / "components/discrete/VBSEMI_AOD2610/spec.yaml"
    ctx = engine.AuditInputs(spec_path, load_design_standards(), None, None, None, None, None)
    check_source = engine.CHECKS["R1-SPEC-004"]
    assert check_source(ctx).status == "PASS"
    pads = ctx.expected_fp.pads
    assert [(p.designator, p.x_mm, p.y_mm, p.width_mm, p.height_mm) for p in pads] == [
        ("1", -2.28, -3.95, 1.50, 2.80), ("2", 0, 1.95, 6.40, 6.20), ("3", 2.28, -3.95, 1.50, 2.80),
    ]
    assert _targets(ctx) == {"1": (-2.28, -3.95, None, None), "2": (0, 1.95, 4.32, 6.00),
                             "3": (2.28, -3.95, None, None)}
    ctx.spec.sources.pop()
    assert check_source(ctx).status == "FAIL"
    invalid = ctx.spec.model_dump()
    invalid["package"].update(family="sot23", body_center_mm=None, component_center_mm=None)
    invalid["package"]["model3d"]["custom_primitives"] = []
    with pytest.raises(ValidationError, match="explicit IPC lands require package family custom"):
        ComponentSpec.model_validate(invalid)


@pytest.mark.parametrize(("variant", "printed", "status"), [
    ("SOT23-6", "SOT23-6", "PASS"),
    ("DFN-6", "SOT23-6", "FAIL"),
])
def test_datasheet_text_still_checks_package_variant(datasheet_audit, variant, printed, status):
    result = datasheet_audit([f"Fixture DEVICE-1 {printed} Rev. 1"],
                             metadata={"mpn": "DEVICE-1", "package_variant": variant})
    assert result.status == status, result


_TEXT_LIMIT_PAGE = ("X " * 50 + "\n") * 4


@pytest.mark.parametrize(("filename", "graphic", "source", "pages", "status", "detail"), [
    ("SOT23-6_Fixture.pdf", "vector", {}, [""], "PASS", "PDF page 1, drawing DWG-01"),
    ("SOT23-6_Fixture.pdf", "scan", {"note": "目视核对"}, [""], "PASS", "PDF page 1"),
    ("SOT23-6_Fixture.pdf", "vector", {}, ["X " * 100, "X " * 99], "PASS", "199 non-whitespace"),
    ("SOT23-6_Fixture.pdf", "vector", {}, ["", _TEXT_LIMIT_PAGE], "PASS", "200 non-whitespace"),
    ("SOT23-6_Fixture.pdf", "vector", {}, [_TEXT_LIMIT_PAGE.rstrip()[:-1], "X " * 100], "PASS", "199 characters"),
    ("SOT23-6_Fixture.pdf", "vector", {}, [_TEXT_LIMIT_PAGE, ""], "FAIL", "fewer than 200"),
    ("Other_Fixture.pdf", "vector", {}, [""], "FAIL", "filename lacks"),
    ("SOT23-6_Fixture.pdf", "vector", {"note": ""}, [""], "FAIL", "requires a visual review source"),
    ("SOT23-6_Fixture.pdf", "vector", {"table_or_figure": ""}, [""], "FAIL", "figure identifier"),
    ("SOT23-6_Fixture.pdf", "vector", {"table_or_figure": "Fig. ?"}, [""], "FAIL", "figure identifier"),
    ("SOT23-6_Fixture.pdf", "vector", {"page": 2}, [""], "FAIL", "valid PDF page"),
    ("SOT23-6_Fixture.pdf", "vector", {"page": 2}, ["", ""], "FAIL", "cited visual review pages lack"),
    ("SOT23-6_Fixture.pdf", None, {}, [""], "FAIL", "lack vector paths or images"),
])
def test_visual_cad_identity(datasheet_audit, filename, graphic, source, pages, status, detail):
    result = datasheet_audit(pages, filename=filename, graphic=graphic,
                             metadata={"datasheet_text_mode": "visual_cad"},
                             source={"item": "mechanical outline", "page": 1, "table_or_figure": "drawing DWG-01",
                                     "note": "Visually verified against the title block", **source})
    assert result.status == status, result
    assert detail in result.detail


@pytest.mark.parametrize(("match", "status"), [("74HC14D", "PASS"), ("unrelated", "FAIL")])
def test_visual_cad_validates_filename_alias(datasheet_audit, match, status):
    result = datasheet_audit([""], filename=f"{match}_Fixture.pdf", graphic="vector",
                             metadata={"mpn": "74HC14D-653", "datasheet_text_mode": "visual_cad",
                                       "datasheet_mpn_match": match},
                             source={"item": "visual CAD mechanical outline", "page": 1, "table_or_figure": "A-1"})
    assert result.status == status, result


@pytest.mark.parametrize(("second_page", "detail"), [
    ("", "lack vector paths or images"), (_TEXT_LIMIT_PAGE, "fewer than 200"),
])
def test_visual_cad_requires_evidence_for_every_review_page(datasheet_audit, second_page, detail):
    refs = [{"item": "visual review", "page": page, "table_or_figure": f"DWG-{page}"} for page in (1, 2)]
    result = datasheet_audit(["", second_page], filename="SOT23-6_Fixture.pdf", graphic="vector",
                             metadata={"datasheet_text_mode": "visual_cad"}, source=refs)
    assert result.status == "FAIL" and detail in result.detail, result


@pytest.mark.parametrize(("printed", "graphic", "source", "status", "detail"), [
    ("Fixture SOT23_6 REV.", "vector", {}, "PASS", "PDF page 1"),
    ("Fixture SOT23_6 版 本", "scan", {}, "PASS", "PDF page 1"),
    ("Fixture SOT23_6 修\n订", "vector", {}, "PASS", "PDF page 1"),
    ("Fixture SOT23_6 PREVIEW", "vector", {}, "FAIL", "revision header"),
    ("Fixture SOT23_6", "vector", {}, "FAIL", "revision header"),
    ("Other SOT23_6 REVISION", "vector", {}, "FAIL", "Fixture"),
    ("Fixture SOT23_60 REV", "vector", {}, "FAIL", "SOT23_6"),
    ("Fixture SOT23_6 REV", None, {}, "FAIL", "vector paths or images"),
    ("Fixture SOT23_6 REV", "vector", {"page": 2}, "FAIL", "valid PDF page"),
    ("Fixture SOT23_6 REV", "vector", {"table_or_figure": "Drawing"}, "FAIL", "figure identifier"),
    ("Fixture SOT23_6 REV", "vector", {"note": ""}, "FAIL", "visual review source"),
])
def test_hybrid_cad_requires_text_identity_and_visual_evidence(datasheet_audit, printed, graphic, source, status, detail):
    result = datasheet_audit([printed], graphic=graphic,
                             metadata={"datasheet_text_mode": "hybrid_cad", "datasheet_revision": "A0"},
                             source={"item": "package outline", "page": 1, "table_or_figure": "DWG-01",
                                     "note": "Visual review of Rev A0 in the title block", **source})
    assert result.status == status and detail in result.detail, result


@pytest.mark.parametrize(("mode", "filename", "drawings", "review", "figure", "status"), [
    ("hybrid_cad", "SOT23_6_Fixture.pdf", 200, "Visual review", "DWG-01 title block", "PASS"),
    ("hybrid_cad", "SOT23_6_Fixture.pdf", 199, "Visual review", "DWG-01 title block", "FAIL"),
    ("hybrid_cad", "SOT23_60_Fixture.pdf", 200, "Visual review", "DWG-01 title block", "FAIL"),
    ("hybrid_cad", "SOT23_6_Fixture.pdf", 200, "Drawing supplied", "DWG-01 title block", "FAIL"),
    ("hybrid_cad", "SOT23_6_Fixture.pdf", 200, "Visual review", "DWG-01 PCB layout", "FAIL"),
    ("text", "SOT23_6_Fixture.pdf", 200, "Visual review", "DWG-01 title block", "FAIL"),
])
def test_hybrid_cad_vector_title_block(datasheet_audit, mode, filename, drawings, review, figure, status):
    result = datasheet_audit(
        ["Electrical and mechanical notes " * 20],
        filename=filename, graphic=drawings,
        metadata={"datasheet_text_mode": mode, "datasheet_revision": "A0"},
        source={"item": "Package outline", "page": 1, "table_or_figure": figure, "note": review},
    )
    assert result.status == status, result
    if status == "PASS":
        assert "200 drawing paths" in result.detail


def _edit_stream(path, key, mutate):
    with olefile.OleFileIO(path, write_mode=True) as ole:
        data = bytearray(ole.openstream(key).read())
        size = len(data)
        mutate(data)
        assert len(data) == size
        ole.write_stream(key, bytes(data))


def _upgrade_schematic_fixture(path, *, kind="U:集成电路", detail="", symbol_name=TARGET):
    """Derive a candidate that covers the new wire records from the historical AD23 stream."""
    def rewrite(data):
        reader = Reader(data)
        records = []
        while reader:
            size = reader.integer()
            payload = reader.take(size & 0xFFFFFF)
            if size >> 24:
                records.append((size, payload))
                continue
            if payload.startswith(b"|RECORD=41|") and b"|IsHidden=T|" in payload:
                continue
            if b"|Name=Designator|" in payload or b"|Name=Comment|" in payload:
                # Free space for variable-length BOM samples in the fixed-size OLE stream.
                payload = re.sub(rb"\|(?:UniqueID|ReadOnlyState)=[^|\x00]+", b"", payload)
            payload = payload.replace(b"|Text=X?|Name=Designator", f"|Text={kind[0]}?|Name=Designator".encode())
            if payload.startswith(b"|RECORD=14|"):
                payload = payload.replace(b"|Color=128", b"|IsSolid=T|Color=128")
            if payload.startswith(b"|RECORD=45|"):
                payload = payload.replace(b"|OwnerIndex=16", b"|OwnerIndex=18")
            if payload.startswith((b"|RECORD=46|", b"|RECORD=48|")):
                payload = payload.replace(b"|OwnerIndex=17", b"|OwnerIndex=19")
            records.append((len(payload), payload))
        # Use the AD23 UTF-8/GBK dual fields and omit Text for empty parameters.
        params = {
            "类型": kind, "物料编码": "", "参数": detail,
            "规格型号": TARGET, "封装": TARGET, "厂家": "Common Library Reference", "是否空贴": "否",
            "Datasheet": "fixture.pdf",
        }
        new_records = []
        for name, value in params.items():
            if name == "规格型号":
                payload = b"|RECORD=41|IsHidden=F|Location.X=-90|Location.Y=-146"
            else:
                payload = b"|RECORD=41|IsHidden=T"
            for key, field in (("Text", value), ("Name", name)):
                if not field:
                    continue
                if not field.isascii():
                    payload += f"|%UTF8%{key}={field}||".encode("utf-8")
                payload += f"|{key}={field}".encode("gbk")
            new_records.append(payload + b"\0")
        # olefile requires a same-size stream. NUL padding belongs to the last parameter record.
        padding = len(data) - sum(4 + len(p) for _, p in records) - sum(4 + len(p) for p in new_records)
        assert padding >= 0
        new_records[-1] += b"\0" * padding
        records[2:2] = [(len(p), p) for p in new_records]
        data[:] = b"".join(struct.pack("<I", size) + payload for size, payload in records)

    def header_weight(data):
        count = next(field for field in data.split(b"|") if field.startswith(b"Weight="))
        _replace(data, count, f"Weight={int(count[7:])+2}".encode())

    _edit_stream(path, f"{symbol_name}/Data", rewrite)
    _edit_stream(path, "FileHeader", header_weight)


def _records(data):
    i = 4 + struct.unpack_from("<I", data)[0]
    while i < len(data):
        start, tag = i, data[i]
        i += 1
        blocks = []
        for _ in range({2: 6, 5: 2}.get(tag, 1)):
            size = struct.unpack_from("<I", data, i)[0]
            i += 4
            blocks.append((i, size))
            i += size
        yield tag, start, blocks


def _pad_offsets(data):
    for tag, _, blocks in _records(data):
        if tag == 2:
            label, size = blocks[0]
            yield data[label+1:label+size].decode(), blocks[4][0]


def _edit_spec(path, mutate):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def _replace(data, old, new):
    assert len(old) == len(new) and old in data
    data[:] = data.replace(old, new)


def test_parse_saved_ad23_libraries():
    sch = parse_schlib(FIXTURE / "Common.SchLib")
    pcb = parse_pcblib(FIXTURE / "Common.PcbLib")
    assert sch["names"] == pcb["names"] == {TARGET}
    assert sch["issues"] == pcb["issues"] == []
    assert sch["fonts"][1] == ("Times New Roman", 10)
    sym = sch["symbols"][TARGET]
    assert sym["parameters"] == {
        "Designator": "X?", "Comment": TARGET, "Description": "Geometry test fixture",
        "Manufacturer": "Fixture", "MPN": TARGET, "Footprint": TARGET,
        "Datasheet": "fixture.pdf", "Category": "ic",
    }
    assert sym["part_count"] == 1
    assert len(sym["pins"]) == 6 and len(sym["rectangles"]) == 1
    assert sym["rectangles"][0]["owner_part_id"] == 1
    first = next(p for p in sym["pins"] if p["designator"] == "1")
    assert (first["body_x_mil"], first["body_y_mil"]) == (-900, 100)
    assert (first["connection_x_mil"], first["connection_y_mil"]) == (-1100, 100)
    assert (first["electrical_type"], first["orientation_deg"], first["length_mil"]) == ("passive", 180, 200)
    assert all(p[k] % 100 == 0 for p in sym["pins"] for k in ("connection_x_mil", "connection_y_mil"))
    assert sym["implementations"] == [
        {"model_type": "PCBLIB", "model_name": TARGET, "is_current": True,
         "data_file_links": [{"file": "Common.PcbLib", "entity": TARGET, "kind": "PCBLIB"}]},
    ]
    fp = pcb["footprints"][TARGET]
    assert [len(fp[k]) for k in ("pads", "tracks", "arcs", "fills", "bodies")] == [6, 15, 1, 0, 1]
    pad = next(p for p in fp["pads"] if p["designator"] == "1")
    assert pad["x_mm"] == pytest.approx(-1.225, abs=2e-6)
    assert pad["y_mm"] == pytest.approx(0.95, abs=2e-6)
    assert pad["layer"] == "TopLayer" and pad["shape"] == "rounded_rect" and pad["corner_radius_pct"] == 25
    assert {(p["top"], p["bottom"], p["kind_verified"]) for p in pcb["layer_pairs"]} == {
        ("Mechanical13", "Mechanical12", True), ("Mechanical15", "Mechanical14", True),
    }
    model = fp["bodies"][0]["model"]
    assert model["embed"] and model["sha256"] == STEP_SHA and not pcb["models_no_embed"]
    assert model["step_bytes"] == (FIXTURE / (TARGET + ".step")).read_bytes()
    assert len(model["step_bytes"]) == 112034 and model["step_bytes"].startswith(b"ISO-10303-21;")
    assert normalize_footprint(fp)["bodies"][0]["model"]["sha256"] == STEP_SHA
    copy = deepcopy(sym)
    copy["records"][0]["UNIQUEID"] = "NEWUID"
    assert normalize_symbol(sym) == normalize_symbol(copy)


@pytest.fixture
def multipart_schematic(tmp_path):
    """Place native record blocks into a copy of the reference OLE library."""
    standards = load_design_standards()
    data = yaml.safe_load((FIXTURE / "spec.yaml").read_text(encoding="utf-8"))
    data["symbol"]["part_count"] = 2
    for index, pin in enumerate(data["symbol"]["pins"]):
        part_id = index // 3 + 1
        pin.update(part_id=part_id, side="left", group=f"group {part_id}.{index % 3 // 2}")
    spec = ComponentSpec.model_validate(data)
    expected = resolve_symbol(spec, standards)
    path = tmp_path / "Multipart.SchLib"
    shutil.copyfile(FIXTURE / "Common.SchLib", path)

    records = []

    def text_record(kind, fields):
        content = f"|RECORD={kind}" + "".join(f"|{key}={value}" for key, value in fields.items())
        records.append((0, content.encode("utf-8") + b"\0"))

    text_record(1, dict(LIBREFERENCE=TARGET, COMPONENTDESCRIPTION=expected.parameters["Description"],
                        PARTCOUNT=3, ALLPINCOUNT=6, UNIQUEID="OLDUID"))
    for part in expected.parts:
        x, y = int(part.body_width_mil / 20), int(part.body_height_mil / 20)
        text_record(14, {"OWNERPARTID": part.part_id, "LOCATION.X": -x, "LOCATION.Y": -y,
                         "CORNER.X": x, "CORNER.Y": y, "ISSOLID": "T", "AREACOLOR": 11599871, "COLOR": 128})
    for pin in expected.pins:
        x, y, length = (int(value / 10) for value in (pin.body_x_mil, pin.body_y_mil, pin.pin_length_mil))
        if pin.designator == "4":
            payload = struct.pack("<Ibh", 2, 0, pin.part_id) + bytes(7)
            payload += struct.pack("<BBhhhI", 4, 26, length, x, y, 0)
            for label in (pin.name, pin.designator):
                payload += bytes([len(label)]) + label.encode("ascii")
            records.append((1, payload))
        else:
            text_record(2, {"DESIGNATOR": pin.designator, "NAME": pin.name, "OWNERPARTID": pin.part_id,
                            "LOCATION.X": x, "LOCATION.Y": y, "PINLENGTH": length,
                            "ELECTRICAL": 4, "PINCONGLOMERATE": 26})
    for name, value in expected.parameters.items():
        if name == "Description":
            continue
        fields = {"NAME": name, "TEXT": value}
        if name in expected.parameter_locations_mil:
            x, y = expected.parameter_locations_mil[name]
            fields.update({"LOCATION.X": int(x / 10), "LOCATION.Y": int(y / 10)})
        else:
            fields["ISHIDDEN"] = "T"
        text_record(34 if name == "Designator" else 41, fields)

    def write_data(data):
        flags, last = records[-1]
        padding = len(data) - sum(4 + len(payload) for _, payload in records)
        assert padding >= 0
        records[-1] = flags, last + b"\0" * padding
        data[:] = b"".join(struct.pack("<I", (flags << 24) | len(payload)) + payload
                           for flags, payload in records)

    def write_header(data):
        header = data[4:].replace(b"Weight=21", f"Weight={len(records) + 1}".encode("ascii"))
        header = header.replace(b"FontName1=Times New Roman", b"FontName1=Arial")
        header = header.replace(b"PartCount0=2", b"PartCount0=3")
        data[4:] = header.ljust(len(data) - 4, b"\0")

    _edit_stream(path, f"{TARGET}/Data", write_data)
    _edit_stream(path, "FileHeader", write_header)
    return path, SimpleNamespace(spec=spec, expected_symbol=expected, standards=standards)


def test_parse_saved_multipart_schlib(multipart_schematic):
    path, _ = multipart_schematic
    library = parse_schlib(path)
    assert not library["issues"]
    symbol = library["symbols"][TARGET]
    assert symbol["part_count"] == 2
    assert [r["owner_part_id"] for r in symbol["rectangles"]] == [1, 2]
    assert [p["owner_part_id"] for p in symbol["pins"]] == [1, 1, 1, 2, 2, 2]
    assert len(symbol["binary_pins"]) == 1

    def resave(data):
        _replace(data, b"UNIQUEID=OLDUID", b"UNIQUEID=NEWUID")

    _edit_stream(path, f"{TARGET}/Data", resave)
    assert normalize_symbol(symbol) == normalize_symbol(parse_schlib(path)["symbols"][TARGET])
    _edit_stream(path, f"{TARGET}/Data", lambda data: _replace(data, b"PARTCOUNT=3", b"PARTCOUNT=4"))
    assert normalize_symbol(symbol) != normalize_symbol(parse_schlib(path)["symbols"][TARGET])


@pytest.mark.parametrize(("fault", "failed_rules"), [
    (None, set()),
    ("missing_rectangle", {"R2-SCH-007"}),
    ("duplicate_rectangle_owner", {"R2-SCH-007"}),
    ("wrong_part_count", {"R2-SCH-002"}),
    ("wrong_pin_owner", {"R2-SCH-002", "R2-SCH-004", "R2-SCH-005", "R2-SCH-006"}),
    ("pin_overlap", {"R2-SCH-005"}),
    ("split_group", {"R2-SCH-006"}),
])
def test_r2_saved_multipart_symbol(multipart_schematic, fault, failed_rules):
    path, ctx = multipart_schematic
    ctx.symbol = parse_schlib(path)["symbols"][TARGET]
    pins = ctx.symbol["pins"]
    coordinates = ("body_x_mil", "body_y_mil", "connection_x_mil", "connection_y_mil")
    assert all(pins[0][axis] == pins[3][axis] for axis in coordinates)
    if fault == "missing_rectangle":
        ctx.symbol["rectangles"].pop()
    elif fault == "duplicate_rectangle_owner":
        ctx.symbol["rectangles"][1]["owner_part_id"] = 1
    elif fault == "wrong_part_count":
        ctx.symbol["part_count"] = 3
    elif fault == "wrong_pin_owner":
        pins[3]["owner_part_id"] = 1
    elif fault == "pin_overlap":
        pins[1].update({axis: pins[0][axis] for axis in coordinates})
    elif fault == "split_group":
        for axis in coordinates:
            pins[1][axis], pins[2][axis] = pins[2][axis], pins[1][axis]

    for number in range(1, 8):
        rule = f"R2-SCH-{number:03d}"
        result = SPEC_AND_SYMBOL_CHECKS[rule](ctx)
        assert result.status == ("FAIL" if rule in failed_rules else "PASS"), (rule, result.detail)


@pytest.mark.parametrize("valid_name", [True, False])
def test_parse_saved_pcblib_toc_unicode_continuation(monkeypatch, valid_name):
    read_stream = pcblib_parser.stream

    def stream_with_unicode_toc(ole, path):
        data = read_stream(ole, path)
        if path == ["Library", "ComponentParamsTOC", "Data"]:
            record = Reader(data).block().rstrip(b"\0")
            if not valid_name:
                record = record.replace(b"Name=", b"Unknown=")
            record += b"|UNICODE__DESCRIPTION=36825,8211,20013|UNICODE=EXISTS\r\n\0"
            return struct.pack("<I", len(record)) + record
        return data

    monkeypatch.setattr(pcblib_parser, "stream", stream_with_unicode_toc)
    parsed = parse_pcblib(FIXTURE / "Common.PcbLib")
    assert parsed["names"] == {TARGET}
    assert len(parsed["toc"]) == 1
    assert parsed["toc"][0]["UNICODE__DESCRIPTION"] == "36825,8211,20013"
    assert parsed["toc"][0]["UNICODE"] == "EXISTS"
    if valid_name:
        assert parsed["toc"][0]["NAME"] == TARGET
        assert parsed["issues"] == []
    else:
        assert "ComponentParamsTOC disagrees with Library/Data" in parsed["issues"]


@pytest.mark.parametrize(("source", "hole_mm", "status"), [
    ("datasheet_recommended", 0.95, "PASS"),
    ("datasheet_recommended", 1.20, "PASS"),
    ("datasheet_recommended", 0.800001, "FAIL"),
    ("datasheet_recommended", 0.80, "FAIL"),
    ("datasheet_recommended", 0.79, "FAIL"),
    ("ipc_nominal", 0.95, "FAIL"),
    ("ipc_nominal", 1.00, "PASS"),
    ("ipc_nominal", 1.10, "PASS"),
    ("ipc_nominal", 1.20, "FAIL"),
])
def test_drill_allowance_by_land_pattern_source(source, hole_mm, status):
    standards = load_design_standards()
    diameter = SimpleNamespace(high=0.80)
    package = SimpleNamespace(dimensions=SimpleNamespace(tht_lead_diameter=diameter),
                              land_pattern=SimpleNamespace(source=source, tht_lead_diameters={}))
    pads = [
        {"designator": "1", "hole_mm": hole_mm, "plated": True},
        {"designator": "1", "hole_mm": 1.05, "plated": True},
    ]
    ctx = SimpleNamespace(spec=SimpleNamespace(package=package), standards=standards, footprint={"pads": pads})
    rule_id = "R3-PCB-009"
    assert next(rule for rule in load_audit_rules().rules if rule.id == rule_id).severity == "BLOCKER"
    result = engine.CHECKS[rule_id](ctx)
    assert result.status == status, result
    if source == "datasheet_recommended":
        assert "manufacturer recommended finished hole clearances" in result.detail
        assert "(positive clearance > 0 required)" in result.detail


def test_drill_allowance_checks_mixed_lead_insertion_diameters():
    standards = load_design_standards()
    path = Path(__file__).resolve().parents[1] / "components/connector/AMASS_XT30_2_2_PB_M_G_B/spec.yaml"
    spec = load_spec(path, standards=standards)
    pads = [
        dict(designator=pad.designator, hole_mm=pad.hole_mm, plated=pad.plated)
        for pad in spec.package.land_pattern.pads
    ]
    ctx = SimpleNamespace(spec=spec, standards=standards, footprint={"pads": pads})
    rule = engine.CHECKS["R3-PCB-009"]
    assert rule(ctx).status == "PASS"
    pads[2]["hole_mm"] = 0.84
    assert rule(ctx).status == "FAIL"
    pads[2]["hole_mm"] = 1.10
    pads[0]["hole_mm"] = 1.59
    assert rule(ctx).status == "FAIL"

    data = spec.model_dump()
    data["package"]["land_pattern"]["tht_lead_diameters"]["UNKNOWN"] = {"nom": 0.8}
    with pytest.raises(ValidationError, match="declared plated through-hole pads"):
        ComponentSpec.model_validate(data, context={"standards": standards})


def test_parse_ad23_chinese_probe():
    probe = parse_schlib(FIXTURE / "ProbeCn2.SchLib")["symbols"]["CN_PROBE2"]
    assert {name: value for name, value in probe["parameters"].items() if name.startswith("U8_")} == {
        "U8_类型": "U:集成电路", "U8_物料编码": "", "U8_是否空贴": "否",
    }
    code = next(record for record in probe["parameter_records"] if record["NAME"] == "U8_物料编码")
    assert code["RECORD"] == "41" and "TEXT" not in code


def test_utf8_fields_override_ansi_in_either_order():
    fields = b"".join([
        b"|RECORD=41|NAME=wrong|||",
        "%uTf8%Name=类型|||%UTF8%Text=U:集成电路|||".encode("utf-8"),
        "TEXT=U:集成电路".encode("gbk"),
        b"\0",
    ])
    component = b"|RECORD=1|LIBREFERENCE=Probe\0"
    payload = struct.pack("<I", len(component)) + component + struct.pack("<I", len(fields)) + fields
    assert _symbol(payload, {}, {})["parameters"] == {"类型": "U:集成电路"}


def test_fractional_pin_and_unicode_name_take_precedence():
    def block(payload):
        return struct.pack("<I", len(payload)) + payload

    def aux(name, payload):
        entry = b"\xd0\x010" + block(zlib.compress(payload))
        return (block(f"|HEADER={name}|Weight=1\0".encode())
                + struct.pack("<I", len(entry) | 0x01000000) + entry)

    with olefile.OleFileIO(FIXTURE / "Common.SchLib") as ole:
        data = ole.openstream(f"{TARGET}/Data").read()
    pin = _symbol(data, {"PinFrac": aux("PinFrac", struct.pack("<3i", 1, -2, 0)),
                         "PinWideText": aux("PinWideText", block("|NAME=\u4fe1\u53f7".encode("utf-16-le")))},
                  {1: ("Arial", 10)})["pins"][0]
    assert pin["name"] == "\u4fe1\u53f7"
    assert pin["connection_x_mil"] == pytest.approx(-1099.9999, abs=1e-9)
    assert pin["connection_y_mil"] == pytest.approx(99.9998, abs=1e-9)


def test_component_description_and_resaved_parameter_indices():
    def symbol(children, stored_part_count=2):
        records = [f"RECORD=1|LIBREFERENCE=REF|COMPONENTDESCRIPTION=Sample|PARTCOUNT={stored_part_count}", *children]
        stream = b"".join(struct.pack("<I", len(record) + 2) + f"|{record}\0".encode("ascii")
                          for record in records)
        return _symbol(stream, {}, {1: ("Arial", 10), 2: ("Courier New", 10)}) | {"font_styles": {}}

    parameter = "RECORD=41|NAME=Manufacturer|TEXT=Reference|ISHIDDEN=T|FONTID=1"
    old = symbol([
        "RECORD=14|CORNER.X=40",
        "RECORD=41|NAME=Description|TEXT=Sample|ISHIDDEN=T|FONTID=1|INDEXINSHEET=1",
        parameter + "|INDEXINSHEET=2",
        "RECORD=44", "RECORD=45|OWNERINDEX=4|MODELTYPE=PCBLIB|MODELNAME=REF|ISCURRENT=T",
        "RECORD=48|OWNERINDEX=5|DATAFILELINK=Common.PcbLib|MODELDATAFILEENTITY=REF",
    ], stored_part_count=1)
    resaved = [
        parameter, "RECORD=14|CORNER.X=40|INDEXINSHEET=1",
        "RECORD=44", "RECORD=45|OWNERINDEX=3|MODELTYPE=PCBLIB|MODELNAME=REF|ISCURRENT=T",
        "RECORD=48|OWNERINDEX=4|DATAFILELINK=Common.PcbLib|MODELDATAFILEENTITY=REF",
    ]
    actual = symbol(resaved)
    assert actual["parameters"]["Description"] == actual["description"] == "Sample"
    assert [p["NAME"] for p in actual["parameter_records"]] == ["Manufacturer"]
    assert normalize_symbol(old) == normalize_symbol(actual)
    assert normalize_symbol(actual) != normalize_symbol(symbol(resaved, stored_part_count=3))
    second_unit = ["RECORD=14|CORNER.X=40|OWNERPARTID=2"]
    assert normalize_symbol(symbol(second_unit, 1)) != normalize_symbol(symbol(second_unit, 2))
    for token, replacement in (("NAME=Manufacturer", "NAME=Supplier"), ("TEXT=Reference", "TEXT=Changed"),
                               ("ISHIDDEN=T", "ISHIDDEN=F"), ("FONTID=1", "FONTID=2")):
        changed = symbol([resaved[0].replace(token, replacement), *resaved[1:]])
        assert normalize_symbol(actual) != normalize_symbol(changed)
    for index, token, new in ((1, "CORNER.X=40", "CORNER.X=41"),
                              (4, "OWNERINDEX=4", "OWNERINDEX=3"),
                              (4, "DATAFILELINK=Common.PcbLib", "DATAFILELINK=Wrong.PcbLib")):
        changed = resaved.copy()
        changed[index] = changed[index].replace(token, new)
        assert normalize_symbol(actual) != normalize_symbol(symbol(changed))
    conflicting_description = "RECORD=41|NAME=Description|TEXT=Different|ISHIDDEN=T|FONTID=1"
    assert normalize_symbol(actual) != normalize_symbol(symbol([*resaved, conflicting_description]))


def test_ad23_paste_disable_sentinel_keeps_regular_negative_expansion():
    entry = parse_pcblib(FIXTURE / "Common.PcbLib")["footprints"][TARGET]
    _, blocks = next(raw for raw in entry["raw_primitives"] if raw[0] == 2)
    blocks = [bytes.fromhex(block) for block in blocks]
    data = bytearray(blocks[4])
    data[184:186] = b"\x01\x03"

    struct.pack_into("<i", data, 86, round(-0.0254 / COORD_MM))
    blocks[4] = data
    enabled = _pad(blocks)
    assert enabled["paste_enabled"] and enabled["paste_enabled_bottom"]
    assert enabled["paste_mask_exp_mm"] == pytest.approx(-0.0254)

    struct.pack_into("<i", data, 86, -999_990_000)
    disabled = _pad(blocks)
    assert not disabled["paste_enabled"] and not disabled["paste_enabled_bottom"]
    assert disabled["paste_mask_exp_mm"] == 0.0
    assert disabled["paste_mode"] == enabled["paste_mode"] == 2


def _slot_record(hole_type=2, hole_length=1.4, angle=90, width=1.0, height=1.8, plated=True, offset=0):
    data, stack = bytearray(186), bytearray(651)
    data[0], data[49], data[60], data[101], data[102] = 74, 1, int(plated), 2, 2
    struct.pack_into("<9i", data, 13, *(round(v / COORD_MM) for v in (0, 0, *([width, height] * 3), 0.6)))
    struct.pack_into("<Bidi", stack, 262, hole_type, round(hole_length / COORD_MM), angle, offset)
    return _pad((b"\x03MP1", b"", b"", b"", data, stack))


def test_decode_ad23_pad_slot_stack():
    slotted = _slot_record(offset=123)
    assert slotted["hole_shape"] == 2
    assert slotted["hole_mm"] == pytest.approx(0.6, abs=COORD_MM)
    assert slotted["slot_length_mm"] == pytest.approx(1.4, abs=COORD_MM)
    assert slotted["slot_rotation_deg"] == 90.0
    assert slotted["hole_offset_mm"] == pytest.approx((123 * COORD_MM, 0))
    assert hole_shape(slotted).bounds == pytest.approx(
        (-0.3 - 123 * COORD_MM, -0.7, 0.3 - 123 * COORD_MM, 0.7), abs=COORD_MM
    )
    for other_type in (0, 1):
        other = _slot_record(hole_type=other_type)
        assert other["hole_shape"] == other_type
        assert other["slot_length_mm"] == other["slot_rotation_deg"] == 0


@pytest.mark.parametrize(("hole_type", "length", "angle", "expected_slot", "status"), [
    (2, 1.4, 90, True, "PASS"),
    (2, 1.405, 270.49, True, "PASS"),
    (2, 1.42, 90, True, "FAIL"),
    (2, 1.4, 90.51, True, "FAIL"),
    (0, 1.4, 90, True, "FAIL"),
    (1, 1.4, 90, False, "FAIL"),
    (2, 1.4, 90, False, "FAIL"),
    (0, 1.4, 90, False, "PASS"),
])
def test_r3_pad_slot_matches_spec(hole_type, length, angle, expected_slot, status):
    target = ResolvedPad(designator="MP1", x_mm=0, y_mm=0, width_mm=1.0, height_mm=1.8,
                         layer="MultiLayer", shape="oval", corner_radius_pct=0, hole_mm=0.6,
                         slot_length_mm=1.4 if expected_slot else None, slot_rotation_deg=90,
                         paste_mask_enabled=False)
    ctx = SimpleNamespace(expected_fp=SimpleNamespace(pads=[target]),
                          footprint={"pads": [_slot_record(hole_type, length, angle)]})
    assert engine.CHECKS["R3-PCB-001"](ctx).status == status


@pytest.mark.parametrize(("width", "height", "plated", "status"), [
    (1.00, 1.80, True, "PASS"),
    (0.90, 1.70, True, "PASS"),
    (0.88, 1.80, True, "FAIL"),
    (1.00, 1.68, True, "FAIL"),
    (0.60, 1.40, False, "NA"),
])
def test_r3_slot_annular_ring_checks_both_axes(width, height, plated, status):
    pad = _slot_record(width=width, height=height, plated=plated)
    ctx = SimpleNamespace(footprint={"pads": [pad]}, standards=load_design_standards())
    assert engine.CHECKS["R3-PCB-008"](ctx).status == status


def test_r3_recommended_mechanical_slot_uses_its_own_drawing_dimensions():
    path = FIXTURE.parents[2] / "components/connector/HANBO_MC_107DMS/spec.yaml"
    spec = load_spec(path)
    diameter = SimpleNamespace(high=0.8)
    spec.package.dimensions.tht_lead_diameter = diameter
    ctx = SimpleNamespace(spec=spec, standards=load_design_standards(), footprint={"pads": [_slot_record()]})
    rule = engine.CHECKS["R3-PCB-009"]
    assert rule(ctx).status == "PASS"
    spec.package.land_pattern.tht_lead_diameters["MP1"] = diameter
    assert rule(ctx).status == "FAIL"


def test_all_rules_and_catalog(workspace, monkeypatch):
    w = workspace
    monkeypatch.setattr(engine, "load_design_standards", lambda: w.standards)
    output = w.root / "cli-audit"
    assert main(["audit", str(w.spec), "--schlib", str(w.sch), "--pcblib", str(w.pcb),
                 "--backup-dir", str(w.backup), "--output-dir", str(output)]) == 0
    saved = json.loads((output / "audit_report.json").read_text(encoding="utf-8"))
    assert saved["passed"] and saved["blocker_count"] == 0
    assert [row["rule_id"] for row in saved["rules"]] == list(RULE_IDS)
    assert saved["statuses"] == {"PASS": 37, "WAIVED": 1, "NA": 6}
    sym = parse_schlib(w.sch)["symbols"][TARGET]
    assert sym["parameters"]["物料编码"] == ""
    assert sym["parameters"]["参数"] == ""
    detail, = (p for p in sym["parameter_records"] if p["NAME"] == "参数")
    assert "TEXT" not in detail and detail["ISHIDDEN"] == "T"
    assert [(r["is_solid"], r["area_color"], r["color"]) for r in sym["rectangles"]] == [(True, 11599871, 128)]
    assert (output / "overlay.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert "overlay.png" in (output / "audit_report.md").read_text(encoding="utf-8")

    report = _audit(w)
    spec = load_spec(w.spec, standards=w.standards)
    register_catalog_entry(spec, report, w.standards, catalog_path=w.catalog)
    register_catalog_entry(spec, report, w.standards, catalog_path=w.catalog)
    entry, = yaml.safe_load(w.catalog.read_text(encoding="utf-8"))["components"]
    assert entry["part_id"] == TARGET and entry["blocker_count"] == 0
    assert report.evidence["embedded_step"]["sha256"] == STEP_SHA


@pytest.mark.parametrize("kind", [None, "tracks", "arcs", "fills", "bodies", "pads", "other"])
def test_mechanical_one_default_gate(workspace, monkeypatch, kind):
    def use_default(data):
        land = data["package"]["land_pattern"]
        del land["include_reference_outline"], land["reference_outline_reason"]

    _edit_spec(workspace.spec, use_default)
    pcb = parse_pcblib(workspace.pcb)
    fp = pcb["footprints"][TARGET]
    reference = [track for track in fp["tracks"] if track["layer"] == "Mechanical1"]
    assert len(reference) == 4
    fp["tracks"] = [track for track in fp["tracks"] if track["layer"] != "Mechanical1"]
    if kind:
        fill = dict(x1_mm=0, y1_mm=0, x2_mm=1, y2_mm=1, rotation_deg=0)
        example = {"tracks": reference[0], "arcs": fp["arcs"][0], "fills": fill,
                   "bodies": fp["bodies"][0], "pads": fp["pads"][0], "other": {"type": 3}}
        fp[kind].append(example[kind] | {"layer": "Mechanical1"})
    monkeypatch.setattr(engine, "parse_pcblib", lambda _: pcb)

    report = _audit(workspace)
    row = _result(report, "R3-PCB-011")
    if kind:
        _blocked(report, "R3-PCB-011")
        assert f"Mechanical1: 1 primitives ({kind}=1)" in row.detail
    else:
        assert report.passed and row.status == "PASS"
        assert "Mechanical1: 0 primitives" in row.detail


@pytest.mark.parametrize("fault", ["blank reason", "arc", "extra track", "geometry", "width"])
def test_mechanical_one_exception_validates_reference(workspace, fault):
    pcb = parse_pcblib(workspace.pcb)
    fp = pcb["footprints"][TARGET]
    spec = load_spec(workspace.spec, standards=workspace.standards)
    context = SimpleNamespace(standards=workspace.standards, spec=spec, pcb_lib=pcb, footprint=fp,
                              expected_fp=resolve_footprint(spec, workspace.standards))
    rule = engine.CHECKS["R3-PCB-011"]
    assert rule(context).status == "PASS"
    reference = [track for track in fp["tracks"] if track["layer"] == "Mechanical1"]
    if fault == "blank reason":
        spec.package.land_pattern.reference_outline_reason = "  "
        expected_detail = "reference_outline_reason required"
    elif fault == "arc":
        fp["arcs"].append(fp["arcs"][0] | {"layer": "Mechanical1"})
        expected_detail = "reference outline permits tracks only"
    elif fault == "extra track":
        fp["tracks"].append(reference[0].copy())
        expected_detail = "expected 4 reference tracks"
    else:
        if fault == "geometry":
            edge = reference[0]
            axis = "x" if edge["x1_mm"] == edge["x2_mm"] else "y"
            coordinates = [track[f"{axis}{end}_mm"] for track in reference for end in (1, 2)]
            endpoint = f"{axis}2_mm"
            edge[endpoint] = min(coordinates) + max(coordinates) - edge[endpoint]
        else:
            reference[0]["width_mm"] += 0.03
        expected_detail = "reference outline delta"
    result = rule(context)
    assert result.status == "FAIL" and expected_detail in result.detail


def test_mechanical_one_custom_slot(workspace):
    def add_slot(data):
        data["package"]["land_pattern"]["reference_outline_segments"] = [
            {"start_mm": [-2, -1], "end_mm": [-2, 2]},
            {"start_mm": [-2, 2], "end_mm": [2, 2], "width_mm": 0.2},
            {"start_mm": [2, 2], "end_mm": [2, -1]},
        ]

    _edit_spec(workspace.spec, add_slot)
    spec = load_spec(workspace.spec, standards=workspace.standards)
    expected = resolve_footprint(spec, workspace.standards)
    default_width = workspace.standards.pcb.process.min_silkscreen_line_width_mm
    coordinates = [((-2, -1), (-2, 2), default_width),
                   ((-2, 2), (2, 2), 0.2),
                   ((2, 2), (2, -1), default_width)]
    assert [(line.layer, line.start_mm, line.end_mm, line.width_mm) for line in expected.reference_outline] == [
        ("Mechanical 1", start, end, width) for start, end, width in coordinates
    ]

    pcb = parse_pcblib(workspace.pcb)
    footprint = pcb["footprints"][TARGET]
    other_tracks = [track for track in footprint["tracks"] if track["layer"] != "Mechanical1"]
    slot = [dict(layer="Mechanical1", x1_mm=end[0], y1_mm=end[1],
                 x2_mm=start[0], y2_mm=start[1], width_mm=width)
            for start, end, width in reversed(coordinates)]
    ctx = SimpleNamespace(standards=workspace.standards, spec=spec, pcb_lib=pcb, footprint=footprint,
                          expected_fp=expected)
    rule = engine.CHECKS["R3-PCB-011"]
    footprint["tracks"] = other_tracks + slot
    assert rule(ctx).status == "PASS"

    footprint["tracks"] = other_tracks + slot[:-1]
    result = rule(ctx)
    assert result.status == "FAIL" and "expected 3 reference tracks" in result.detail

    footprint["tracks"] = other_tracks + slot
    slot[0]["x1_mm"] += 0.03
    slot[0]["x2_mm"] += 0.03
    result = rule(ctx)
    assert result.status == "FAIL" and "reference outline delta" in result.detail


def _off_grid(data):
    i = 0
    while i < len(data):
        header = struct.unpack_from("<I", data, i)[0]
        if header >> 24 == 1:
            offset = i + 4 + 17
            original = struct.unpack_from("<h", data, offset)[0]
            struct.pack_into("<h", data, offset, original + 1)
            return
        i += 4 + (header & 0xffffff)
    raise AssertionError("no binary pin")


def _close_pads(data):
    pads = dict(_pad_offsets(data))
    y = struct.unpack_from("<i", data, pads["1"] + 17)[0]
    struct.pack_into("<i", data, pads["2"] + 17, y - round(0.62 / COORD_MM))


def _silk_on_pad(data):
    pad = dict(_pad_offsets(data))["1"]
    x, y = struct.unpack_from("<ii", data, pad + 13)
    arc = next(blocks[0][0] for tag, _, blocks in _records(data) if tag == 1)
    struct.pack_into("<ii", data, arc + 13, x, y)


def _large_mask(data):
    for _, pad in _pad_offsets(data):
        struct.pack_into("<i", data, pad + 90, round(0.20 / COORD_MM))


def _shift_z(data):
    _replace(data, b"MODEL.3D.DZ=0mil", b"MODEL.3D.DZ=8mil")


def _bad_pin_mapping(data):
    _replace(data, b"\x05Pin 1\x011\x00", b"\x05Pin 1\x01E\x00")


@pytest.mark.parametrize(("library", "mutate", "blocked"), [
    ("sch", _off_grid, ("R2-SCH-003",)),
    ("pcb", _close_pads, ("R3-PCB-003",)),
    ("pcb", _silk_on_pad, ("R3-PCB-007", "R3-PCB-013")),
    ("pcb", _large_mask, ("R3-PCB-005", "R3-PCB-007")),
    ("pcb", _shift_z, ("R4-3D-002", "R4-3D-003", "R5-XREF-004")),
    ("sch", _bad_pin_mapping, ("R5-XREF-002",)),
    ("pcb", lambda data: _replace(data, b"MODEL.EMBED=TRUE", b"MODEL.EMBED=FALS"), ("R5-XREF-003",)),
])
def test_saved_library_faults(workspace, library, mutate, blocked):
    _edit_stream(getattr(workspace, library), f"{TARGET}/Data", mutate)
    report = _audit(workspace)
    _blocked(report, *blocked)
    assert len(report.rules) == 44


@pytest.mark.parametrize(("old", "new", "rule", "detail"), [
    ("U:集成电路", "U:未知类型", "R2-SCH-001", "invalid 类型"),
    ("Text=U?|", "Text=J?|", "R2-SCH-001", "must be 'U?'"),
    ("物料编码", "无关参数", "R2-SCH-001", "missing ['物料编码']"),
    ("%UTF8%Name=参数", "%UTF8%Name=旧参", "R2-SCH-001", "missing ['参数']"),
    ("是否空贴", "物料名称", "R2-SCH-001", "unexpected ['物料名称']"),
    ("IsHidden=F|Location.X=-90|Location.Y=-146", "IsHidden=T|Location.X=-90|Location.Y=-146",
     "R2-SCH-001", "规格型号 must be visible"),
    ("|RECORD=41|IsHidden=T|%UTF8%Name=参数", "|RECORD=41|IsHidden=F|%UTF8%Name=参数",
     "R2-SCH-001", "参数 must be hidden"),
    ("Text=否", "Text=无", "R2-SCH-001", "invalid 是否空贴"),
    ("Text=SOT23_6|%UTF8%Name=封装", "Text=BAD23_6|%UTF8%Name=封装", "R2-SCH-001", "封装 'BAD23_6'"),
    ("IsSolid=T", "IsSolid=F", "R2-SCH-007", "(False, 11599871, 128)"),
    ("|IsSolid=T|Color=128", "|IsSolid=T|Color=129", "R2-SCH-007", "(True, 11599871, 129)"),
    ("|Color=128|AreaColor=11599871|UniqueID=BQWFHCVS",
     "|Color=128|AreaColor=11599870|UniqueID=BQWFHCVS", "R2-SCH-007", "(True, 11599870, 128)"),
])
def test_saved_schematic_bom_and_body_faults(workspace, old, new, rule, detail):
    _edit_stream(workspace.sch, f"{TARGET}/Data",
                 lambda data: _replace(data, old.encode("utf-8"), new.encode("utf-8")))
    report = _audit(workspace)
    _blocked(report, rule)
    assert detail in _result(report, rule).detail


@pytest.mark.parametrize(("position", "obstacle"), [
    ("0000", "the symbol body"), ("-120", "pin lines"), ("0126", "Comment"), ("0140", "Designator"),
])
def test_saved_mpn_position_conflicts(workspace, position, obstacle):
    _edit_stream(workspace.sch, f"{TARGET}/Data", lambda data: _replace(
        data, b"|Location.X=-90|Location.Y=-146|", f"|Location.X=-90|Location.Y={position}|".encode()))
    report = _audit(workspace)
    _blocked(report, "R2-SCH-001")
    for rule in ("R2-SCH-001", "R2-SCH-005"):
        assert f"clearance from {obstacle}" in _result(report, rule).detail


def _check_saved_parameter_detail(w, spec, detail):
    shutil.copyfile(FIXTURE / "Common.SchLib", w.sch)
    _upgrade_schematic_fixture(w.sch, kind=spec.metadata.component_type, detail=detail)
    symbol = parse_schlib(w.sch)["symbols"][TARGET]
    assert symbol["parameters"]["参数"] == detail
    ctx = SimpleNamespace(spec=spec, standards=w.standards, symbol=symbol,
                          expected_symbol=resolve_symbol(spec, w.standards))
    return engine.CHECKS["R2-SCH-001"](ctx)


@pytest.mark.parametrize(("kind", "malformed"), [
    ("R:普通电阻", "10k"), ("R:检流电阻", "10mΩ ±1% 1W"), ("R:NTC电阻", "10kΩ ±1% 3950"),
    ("C:贴片电容", "100nF ±10%"), ("C:铝电解电容", "100uF 35V ±20% 105C"),
    ("C:钽电容", "10uF 16V ±10%"), ("L:电感", "4.7uH ±20% 3.5A"),
    ("L:磁珠", "600Ω@10MHz ±25% 2A 80mΩ"), ("F:保险丝", "2A 慢断 32V"),
    ("X:晶振", "25MHz ±10% 18pF"),
])
def test_mandatory_parameter_detail_in_spec_and_schlib(workspace, kind, malformed):
    data = yaml.safe_load(workspace.spec.read_text(encoding="utf-8"))
    metadata = data["metadata"]
    metadata.update(component_type=kind, designator_prefix=kind[0])
    context = {"standards": workspace.standards}
    rule = workspace.standards.schematic.parameter_detail_rules[kind]
    definition = next(r for r in load_audit_rules(standards=workspace.standards).rules if r.id == "R2-SCH-001")
    assert definition.severity == "BLOCKER"
    for example in rule.examples:
        metadata["parameter_detail"] = example
        spec = ComponentSpec.model_validate(data, context=context)
        result = _check_saved_parameter_detail(workspace, spec, example)
        assert result.status == "PASS", result.detail
    for invalid in ("", malformed, rule.examples[0].replace(" ", "  ", 1)):
        metadata["parameter_detail"] = invalid
        with pytest.raises(ValidationError, match="parameter_detail"):
            ComponentSpec.model_validate(data, context=context)
        result = _check_saved_parameter_detail(workspace, spec, invalid)
        assert result.status == "FAIL" and f"参数 for {kind!r} must match" in result.detail
    del metadata["parameter_detail"]
    with pytest.raises(ValidationError, match="parameter_detail"):
        ComponentSpec.model_validate(data, context=context)


@pytest.mark.parametrize("kind", ["D:二极管", "Q:三极管", "Q:场效应管", "U:集成电路", "P:连接器", "S:开关"])
def test_optional_parameter_detail_retains_empty_record_or_supplied_text(workspace, kind):
    data = yaml.safe_load(workspace.spec.read_text(encoding="utf-8"))
    metadata = data["metadata"]
    metadata.update(component_type=kind, designator_prefix=kind[0])
    del metadata["parameter_detail"]
    for detail in ("", "保留自定义明细"):
        spec = ComponentSpec.model_validate(data, context={"standards": workspace.standards})
        assert spec.metadata.parameter_detail == detail
        result = _check_saved_parameter_detail(workspace, spec, detail)
        assert result.status == "PASS", result.detail
        metadata["parameter_detail"] = "保留自定义明细"


def test_archived_step_mismatch(workspace):
    work = workspace
    work.archive.write_bytes(work.archive.read_bytes() + b"\n")
    report = _audit(work)
    _blocked(report, "R5-XREF-003")
    assert _result(report, "R4-3D-001").status == "PASS"


@pytest.mark.parametrize(("coverage", "status"), [(0.30, "FAIL"), (0.60, "PASS"), (0.90, "FAIL")])
def test_actual_paste_union_from_binary_fills(workspace, coverage, status):
    w = workspace
    _edit_spec(w.spec, lambda data: data["package"]["dimensions"].update(
        thermal_pad=dict(designator="6", width=0.52, length=1.16, paste_coverage=60)))

    def windows(data):
        pad = dict(_pad_offsets(data))["6"]
        x, y, width, height = struct.unpack_from("<4i", data, pad + 13)
        # A native disabled pad can retain enabled bits and a manual expansion mode.
        struct.pack_into("<i", data, pad + 86, -999_990_000)
        # Two identical windows deliberately overlap. Summing areas would double the result.
        for _, start, blocks in [record for record in _records(data) if record[0] == 4][:2]:
            begin, length = blocks[0]
            fill = bytearray(length)
            fill[:13] = data[begin:begin+13]
            fill[0] = 35
            struct.pack_into("<4id", fill, 13, x-round(width*coverage/2), y-height//2,
                             x+round(width*coverage/2), y+height//2, 0)
            struct.pack_into("<I", fill, 42, 0x01030008)
            data[start] = 6
            data[begin:begin+length] = fill

    _edit_stream(w.pcb, f"{TARGET}/Data", windows)
    parsed = parse_pcblib(w.pcb)["footprints"][TARGET]
    assert len(parsed["fills"]) == 2 and {f["layer"] for f in parsed["fills"]} == {"TopPaste"}
    report = _audit(w)
    assert _result(report, "R3-PCB-010").status == status
    if status == "FAIL":
        _blocked(report, "R3-PCB-010")


@pytest.mark.parametrize(("measured", "floor", "waived", "copper_status", "margin_status"), [
    (0.120, 0.12, True, "PASS", "WAIVED"),
    (0.120, 0.12, False, "PASS", "FAIL"),
    (0.120 - COORD_MM, 0.12, False, "PASS", "FAIL"),
    (0.115, 0.12, True, "FAIL", "NA"),
    (0.120, None, True, "FAIL", "NA"),
    (0.10 - COORD_MM, 0.10, True, "FAIL", "NA"),
])
def test_fine_pitch_copper_clearance(workspace, monkeypatch, measured, floor, waived,
                                     copper_status, margin_status):
    def declare(data):
        if floor is not None:
            data["package"]["land_pattern"].update(
                source="datasheet_recommended", source_page=1,
                pads=[dict(designator="1", x_mm=0, y_mm=0, width_mm=0.23, height_mm=0.75)],
                fine_pitch_copper_clearance_mm=floor,
                fine_pitch_clearance_reason="User approved retaining Figure 1 on PDF page 1.",
            )
        if waived:
            data["audit_waivers"].append(
                dict(rule_id="R3-PCB-004", reason="Retain Figure 1 lands.", approved_by="user"))

    _edit_spec(workspace.spec, declare)
    monkeypatch.setattr(engine, "copper_clearance", lambda fp: (measured, "1", "2", "TopLayer"))
    report = _audit(workspace)
    copper = _result(report, "R3-PCB-003")
    margin = _result(report, "R3-PCB-004")
    assert (copper.status, copper.severity) == (copper_status, "BLOCKER")
    assert (margin.status, margin.severity) == (margin_status, "WARNING")
    if floor is not None:
        assert f"user-approved fine-pitch manufacturer land floor {floor:g} mm" in copper.detail
    if margin_status == "WAIVED":
        assert margin.waiver["approved_by"] == "user"
    elif margin_status == "FAIL":
        assert report.warning_count >= 1


def test_reject_blocker_waiver_and_catalog(workspace):
    w = workspace
    _edit_spec(w.spec, lambda data: data["audit_waivers"].append(
        {"rule_id": "R2-SCH-003", "reason": "intentional fault", "approved_by": "fixture"}))
    _edit_stream(w.sch, f"{TARGET}/Data", _off_grid)
    report = _audit(w)
    _blocked(report, "R2-SCH-003")
    assert any("waiver rejected for R2-SCH-003 (BLOCKER)" in msg for msg in report.errors)
    with pytest.raises(ValueError, match="zero blockers"):
        register_catalog_entry(load_spec(w.spec), report, w.standards, catalog_path=w.catalog)


def test_missing_or_throwing_rule_becomes_blocker(workspace, monkeypatch):
    monkeypatch.delitem(engine.CHECKS, "R2-SCH-004")

    def crash(ctx):
        raise RuntimeError("injected exception")

    monkeypatch.setitem(engine.CHECKS, "R2-SCH-006", crash)
    report = _audit(workspace)
    _blocked(report, "R2-SCH-004", "R2-SCH-006")
    assert len(report.rules) == 44 and "injected exception" in _result(report, "R2-SCH-006").detail


def test_manifest_digest_and_cli_nonzero(workspace, monkeypatch):
    w = workspace
    manifest = w.backup / "manifest.json"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["empty_baseline"] = False
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(engine, "load_design_standards", lambda: w.standards)
    assert main(["audit", str(w.spec), "--schlib", str(w.sch), "--pcblib", str(w.pcb),
                 "--backup-dir", str(w.backup)]) == 1
    path = w.spec.parent / "audit" / "audit_report.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    row = next(r for r in report["rules"] if r["rule_id"] == "R6-REG-001")
    assert row["status"] == "FAIL"


def _install_previous(w, rename=False, with_existing=False):
    targets = library_paths(w.standards)
    for target in targets.values():
        fixtures = FIXTURE / "with_existing" if with_existing else FIXTURE
        data = bytearray((fixtures / target.name).read_bytes())
        if rename:
            _replace(data, TARGET.encode(), b"OLD23_6")
            _replace(data, TARGET.encode("utf-16le"), "OLD23_6".encode("utf-16le"))
        target.write_bytes(data)
    if with_existing:
        _upgrade_schematic_fixture(targets["schematic"])
    return targets


def test_existing_untouched_target_and_links(workspace):
    w = workspace
    targets = _install_previous(w, with_existing=True)
    batch = create_backup(TARGET, w.standards)
    shutil.copyfile(targets["schematic"], w.sch)
    shutil.copyfile(targets["pcb"], w.pcb)
    _edit_stream(w.sch, f"{TARGET}/Data", _rename_unique_id)
    report = _audit(w, backup_dir=batch.batch_dir)
    assert report.passed
    assert all(_result(report, f"R6-REG-{i:03d}").status == "PASS" for i in range(1, 7))
    assert "1 undeclared" in _result(report, "R6-REG-004").detail
    assert "1 undeclared" in _result(report, "R6-REG-005").detail


def test_r6_footprint_resave_order_and_track_direction(workspace):
    w = workspace
    targets = _install_previous(w, with_existing=True)
    batch = create_backup(TARGET, w.standards)
    shutil.copyfile(targets["schematic"], w.sch)
    shutil.copyfile(targets["pcb"], w.pcb)

    def resave(data):
        primitives = list(_records(data))
        for tag, _, blocks in primitives:
            if tag == 4:
                offset = blocks[0][0] + 13
                x1, y1, x2, y2 = struct.unpack_from("<4i", data, offset)
                struct.pack_into("<4i", data, offset, x2, y2, x1, y1)
            elif tag == 2:
                offset = blocks[4][0]
                data[offset + 103] ^= 1
                data[offset + 126:offset + 158] = bytes(32)
        starts = [start for _, start, _ in primitives]
        entries = [data[start:end] for start, end in zip(starts, [*starts[1:], len(data)], strict=True)]
        data[starts[0]:] = b"".join(reversed(entries))

    _edit_stream(w.pcb, "OLD23_6/Data", resave)
    report = _audit(w, backup_dir=batch.batch_dir)
    assert report.passed
    assert _result(report, "R6-REG-005").status == "PASS"

    def shift_endpoint(data):
        track = next(blocks[0][0] for tag, _, blocks in _records(data) if tag == 4)
        x, = struct.unpack_from("<i", data, track + 13)
        struct.pack_into("<i", data, track + 13, x + 1)

    _edit_stream(w.pcb, "OLD23_6/Data", shift_endpoint)
    _blocked(_audit(w, backup_dir=batch.batch_dir), "R6-REG-005")


def test_r6_pad_bottom_mask_mirror_resave(workspace):
    w = workspace
    targets = _install_previous(w, with_existing=True)

    def set_manual_mask(data):
        for tag, _, blocks in _records(data):
            if tag == 2:
                offset = blocks[4][0]
                data[offset + 102] = 2
                struct.pack_into("<i", data, offset + 90, 15748)
                struct.pack_into("<i", data, offset + 121, 0)

    _edit_stream(targets["pcb"], "OLD23_6/Data", set_manual_mask)
    batch = create_backup(TARGET, w.standards)
    shutil.copyfile(targets["schematic"], w.sch)
    shutil.copyfile(targets["pcb"], w.pcb)

    def mirror_bottom_mask(data):
        for tag, _, blocks in _records(data):
            if tag == 2:
                offset = blocks[4][0]
                struct.pack_into("<i", data, offset + 121, 15748)

    _edit_stream(w.pcb, "OLD23_6/Data", mirror_bottom_mask)
    report = _audit(w, backup_dir=batch.batch_dir)
    assert report.passed
    assert _result(report, "R6-REG-005").status == "PASS"

    def corrupt_bottom_mask(data):
        for tag, _, blocks in _records(data):
            if tag == 2:
                offset = blocks[4][0]
                struct.pack_into("<i", data, offset + 121, 99999)

    _edit_stream(w.pcb, "OLD23_6/Data", corrupt_bottom_mask)
    _blocked(_audit(w, backup_dir=batch.batch_dir), "R6-REG-005")


def test_undeclared_saved_content_changes(workspace):
    w = workspace
    targets = _install_previous(w, with_existing=True)
    batch = create_backup(TARGET, w.standards)
    shutil.copyfile(targets["schematic"], w.sch)
    shutil.copyfile(targets["pcb"], w.pcb)
    _edit_stream(w.sch, "OLD23_6/Data", lambda data: _replace(
        data, b"|Color=128|AreaColor=11599871|UniqueID=BQWFHCVS",
        b"|Color=128|AreaColor=11599870|UniqueID=BQWFHCVS"))
    _edit_stream(w.pcb, "OLD23_6/Data", _close_pads)
    report = _audit(w, backup_dir=batch.batch_dir)
    _blocked(report, "R6-REG-004", "R6-REG-005")
    assert _result(report, "R6-REG-003").status == "PASS"  # Same names, different saved contents.


@pytest.fixture
def staged_ad(workspace, monkeypatch):
    w = workspace
    monkeypatch.setattr(runner, "WORKSPACE_ROOT", w.root)
    exe = w.root / "X2.EXE"
    exe.touch()
    monkeypatch.setenv(w.standards.tools.ad23.env_var, str(exe))
    monkeypatch.setattr(runner, "_check_outputs", lambda *args: None)

    def save_candidates(executable, job, timeout_sec):
        shutil.copyfile(w.sch, job.schlib_path)
        shutil.copyfile(w.pcb, job.pcblib_path)
        return {}

    def stage_existing_step(spec_path, *, models_dir, **kwargs):
        step = models_dir / w.archive.name
        shutil.copyfile(FIXTURE / step.name, step)
        return SimpleNamespace(step_path=step)

    monkeypatch.setattr(runner, "_run_ad23", save_candidates)
    monkeypatch.setattr(publish, "build_3d", stage_existing_step)
    return w


def test_paired_release_and_catalog_gate(staged_ad):
    w = staged_ad
    result, path = publish.publish_component(w.spec, standards=w.standards, catalog_path=w.catalog)
    assert result.published and path.is_file()
    final = library_paths(w.standards)
    assert final["schematic"].read_bytes() == w.sch.read_bytes()
    assert final["pcb"].read_bytes() == w.pcb.read_bytes()
    assert sha256(w.archive.read_bytes()).hexdigest() == STEP_SHA
    assert yaml.safe_load(w.catalog.read_text(encoding="utf-8"))["components"][0]["part_id"] == TARGET


def test_non_target_deletion_cannot_replace_live_pair(staged_ad):
    w = staged_ad
    targets = _install_previous(w, rename=True)
    prior = {p: p.read_bytes() for p in (*targets.values(), w.archive, w.catalog)}
    with pytest.raises(runner.BuildError, match="independent release audit did not pass"):
        publish.publish_component(w.spec, standards=w.standards, catalog_path=w.catalog)
    path, = (w.spec.parent / "audit").glob("publish-*/audit_report.json")
    report = json.loads(path.read_text(encoding="utf-8"))
    failures = {r["rule_id"] for r in report["rules"] if r["severity"] == "BLOCKER" and r["status"] == "FAIL"}
    assert {"R6-REG-003", "R6-REG-004", "R6-REG-005", "R6-REG-006"} <= failures
    assert {path: path.read_bytes() for path in prior} == prior


def _rename_unique_id(data):
    _replace(data, b"TDDZSQNA", b"NEWUIDAA")


def test_commit_error_restores_pair_step_and_catalog(staged_ad, monkeypatch):
    w = staged_ad
    targets = _install_previous(w)
    # A nonsemantic save ID gives the second SchLib different bytes with the same contents.
    _edit_stream(w.sch, f"{TARGET}/Data", _rename_unique_id)
    w.archive.write_bytes(b"old archive, to be replaced by staged build")
    prior = {p: p.read_bytes() for p in (*targets.values(), w.archive, w.catalog)}
    replace = Path.replace

    def fail_catalog_once(source, destination):
        if destination == w.catalog and source.name == "new":
            raise OSError("injected commit failure")
        return replace(source, destination)

    monkeypatch.setattr(Path, "replace", fail_catalog_once)
    with pytest.raises(runner.BuildError, match="injected commit failure"):
        publish.publish_component(w.spec, standards=w.standards, catalog_path=w.catalog)
    assert {path: path.read_bytes() for path in prior} == prior
    evidence, = (w.spec.parent / "audit").glob("publish-*/publish_failure.json")
    assert "injected commit failure" in evidence.read_text(encoding="utf-8")
