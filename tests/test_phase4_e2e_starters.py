"""Exercise the Phase 4 inputs through the CLI without writing production libraries."""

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
from PIL import Image
import pytest
import yaml

from tools.ad_builder import runner
from tools.ad_builder.job import parse_build_job
from tools.auditor import component_rules, publish
from tools.auditor.schlib_parser import _symbol, normalize_symbol, parse_schlib
from tools.cli import main
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.extractor.pdf_helper import scan_pdf
from tools.model3d import builder
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint


SAMPLES = [
    ("passive/RC0603_10K", "RESC1608X50N", 3, 2, (1.60, 0.80, 0.50)),
    ("ic/QFN16_3X3_EP_REF", "QFN50P300X300X80-17N", 4, 17, (3.00, 3.00, 0.80)),
    ("connector/HDR_1X04_254", "HDRV4W64P254_1X4_1016X254X850P", 3, 4, (10.16, 2.54, 8.50)),
]
AD23_FIXTURE = Path(__file__).parent / "fixtures" / "ad23_sot23_6"


@pytest.mark.parametrize(("sample", "footprint", "page_count", "contacts", "bbox"), SAMPLES)
def test_phase4_sample(sample, footprint, page_count, contacts, bbox, tmp_path, monkeypatch):
    original = WORKSPACE_ROOT / "components" / sample / "spec.yaml"
    data = yaml.safe_load(original.read_text(encoding="utf-8"))
    assert "audit_waivers" not in data
    spec = load_spec(original)
    pdf, pages = component_rules.read_datasheet(original, spec)
    summary = scan_pdf(pdf)
    assert summary["page_count"] == page_count == len(pages)
    assert not summary["pages_without_text"]
    assert 2 in summary["source_pages"]["pin"]
    assert 3 in summary["source_pages"]["mechanical"]
    assert 3 in summary["source_pages"]["outline"]
    source_page = spec.package.land_pattern.source_page
    assert source_page == {"chip": None, "qfn": 4, "pin_header": 3}[spec.package.family]
    assert (source_page or 3) in summary["source_pages"]["land pattern"]
    for pin in spec.symbol.pins:
        assert pin.source_page == 2
        fields = (pin.designator, pin.name, pin.electrical_type.title(), pin.group.title())
        assert " ".join(fields) in " ".join(pages[pin.source_page - 1].split())
    refs = [*spec.sources, spec.package.pin1_reference]
    assert {ref.page for ref in refs} == set(range(1, page_count + 1))
    for ref in refs:
        for citation in re.findall(r"(?:Figure|Table) [0-9]+", ref.table_or_figure):
            assert citation + "." in pages[ref.page - 1]
    if source_page is None:
        assert "No recommended land pattern is supplied" in pages[2]
    else:
        assert "Table 4. Recommended" in pages[source_page - 1]
    report_path = tmp_path / "pdf-scan.json"
    assert main(["pdf-scan", str(pdf), "--output", str(report_path)]) == 0
    assert json.loads(report_path.read_text(encoding="utf-8"))["source_pages"] == summary["source_pages"]

    standards = load_design_standards()
    context = SimpleNamespace(spec=spec, spec_path=original, datasheet=(pdf, pages), standards=standards,
                              expected_fp=resolve_footprint(spec, standards))
    assert context.expected_fp.reference_outline == []
    for rule_id, rule in component_rules.SPEC_AND_SYMBOL_CHECKS.items():
        if rule_id.startswith("R1-"):
            assert rule(context).status == ("NA" if rule_id == "R1-SPEC-005" and source_page else "PASS"), rule_id

    path = tmp_path / "components" / sample / "spec.yaml"
    path.parent.mkdir(parents=True)
    shutil.copyfile(original, path)
    monkeypatch.setattr(builder, "WORKSPACE_ROOT", tmp_path)
    monkeypatch.setattr(runner, "WORKSPACE_ROOT", tmp_path)
    assert main(["validate-spec", str(path)]) == 0
    assert main(["build-3d", str(path)]) == 0
    archive = tmp_path / "library" / "3d_models" / f"{footprint}.step"
    assert archive.read_bytes().startswith(b"ISO-10303-21")
    audit = path.parent / "audit"
    metrics = json.loads((audit / f"{footprint}.inspection.json").read_text(encoding="utf-8"))
    assert metrics["step_sha256"] == sha256(archive.read_bytes()).hexdigest()
    assert metrics["is_valid"] and metrics["solid_count"] == contacts + 1
    assert tuple(metrics["bbox_mm"][axis] for axis in ("length", "width", "height")) == pytest.approx(bbox)
    limits = standards.pcb.model_3d
    verification = metrics["verification"]
    assert verification["verified_terminal_count"] == contacts
    assert not verification["unresolved_terminals"]
    for axis, error in verification["envelope_errors_mm"].items():
        limit = limits.max_seating_plane_error_mm if axis == "zmin" else limits.max_bbox_error_mm
        assert abs(error) <= limit
    if spec.package.family == "chip":
        assert verification["body_plane_error_mm"] is None  # Seating uses the whole chip envelope.
    else:
        assert abs(verification["body_plane_error_mm"]) <= limits.max_seating_plane_error_mm
    for suffix in ("3d", "overlay"):
        with Image.open(audit / f"{footprint}.{suffix}.png") as image:
            assert image.format == "PNG" and min(image.size) > 300
            image.verify()

    assert main(["build-ad", str(path), "--dry-run"]) == 0
    job_path, = (tmp_path / "tmp" / "ad23_jobs").glob("*/job.txt")
    assert job_path.read_bytes().startswith(b"\xef\xbb\xbfMETA|")
    job_text = job_path.read_text(encoding="utf-8-sig")
    assert "Mechanical1|" not in job_text
    job = parse_build_job(job_text)
    params = {key: value for key, value, *_ in job.fields_for("SCH_PARAM")}
    assert list(params) == standards.schematic.required_parameters
    expected_type = {"chip": "R:普通电阻", "qfn": "U:集成电路", "pin_header": "P:连接器"}[spec.package.family]
    assert params["类型"] == expected_type and params["Designator"] == expected_type[0] + "?"
    assert params["物料编码"] == "" and params["是否空贴"] == "否"
    assert params["参数"] == ("10kΩ ±1% 1/10W" if spec.package.family == "chip" else "")
    assert "物料名称" not in job_text
    assert {key for key, _, visible, *_ in job.fields_for("SCH_PARAM") if visible} == {
        "Designator", "Comment", "规格型号",
    }
    assert params["规格型号"] == spec.metadata.mpn and params["厂家"] == spec.metadata.manufacturer
    assert params["封装"] == footprint and params["Datasheet"] == spec.metadata.datasheet_file
    assert job.fields_for("SCH_COMP")[0][-3:] == (True, 11599871, 128)
    assert job.fields_for("PCB_COMP")[0][0] == footprint
    assert len(job.fields_for("SCH_PIN")) == len(job.fields_for("PCB_PAD")) == contacts
    top_silk = [track for track in job.fields_for("PCB_TRACK") if track[0] == "TopOverlay"]
    if sample == "passive/RC0603_10K":
        assert not job.fields_for("PCB_ARC")
        assert len(top_silk) == 4
        assert sum(track[0] == "Mechanical13" for track in job.fields_for("PCB_TRACK")) == 4
    else:
        mark, = job.fields_for("PCB_ARC")
        assert mark[0] == "TopOverlay" and mark[5] - mark[4] == 360
    assert job.fields_for("PCB_3D_STEP")[0][0] == str(archive)
    script = job_path.with_name("ad23_builder.pas").read_text(encoding="ascii")
    assert "Frame.IsSolid := Fields[10] = '1'" in script
    assert "Frame.AreaColor := StrToInt(Fields[11])" in script
    assert "Frame.Color := StrToInt(Fields[12])" in script
    assert "SchServer.FontManager.GetFontID(10, 0, False, False, False, False, 'Arial')" in script
    assert "Param.FontID := FontID" in script
    assert "Param.IsHidden := not Visible" in script
    assert "Param.Location := Point(MilsToCoord(StrToInt(Fields[4])), MilsToCoord(StrToInt(Fields[5])))" in script
    for label in ("Designator", "Name"):
        assert f"Pin.{label}_CustomFontID := FontID" in script
        assert f"Pin.{label}_FontMode := ePinItemMode_Custom" in script
    assert not job_path.with_name("result.txt").exists()
    assert not list(tmp_path.rglob("*.SchLib"))
    assert not list(tmp_path.rglob("*.PcbLib"))
    assert not list(tmp_path.rglob("CATALOG.yaml"))

    fills = job.fields_for("PCB_FILL")
    pads = job.fields_for("PCB_PAD")
    if spec.package.family == "qfn":
        assert len(fills) == 4
        assert {fill[0] for fill in fills} == {"TopPaste"}
        area = sum((x2 - x1) * (y2 - y1) for _, x1, y1, x2, y2 in fills)
        ep, = (pad for pad in pads if pad[0] == "17")
        assert float(area / (ep[3] * ep[4])) == pytest.approx(0.60, abs=1e-4)
        assert job.fields_for("PCB_PAD_FLAGS")[-1][-1] is False
    else:
        assert not fills
    if spec.package.family == "pin_header":
        process = standards.pcb.process
        lead = spec.package.dimensions.tht_lead_diameter.high
        for _, _, _, width, height, _, layer, hole, *_ in pads:
            assert layer == "MultiLayer"
            assert (float(min(width, height)) - float(hole)) / 2 > process.min_tht_annular_ring_mm
            assert process.tht_drill_allowance_mm.min <= float(hole) - lead <= process.tht_drill_allowance_mm.max


def test_publish_rejects_excess_stencil_coverage_before_build(tmp_path, monkeypatch, capsys):
    original = WORKSPACE_ROOT / "components" / SAMPLES[1][0] / "spec.yaml"
    previous = original.read_bytes()
    data = yaml.safe_load(previous)
    data["package"]["dimensions"]["thermal_pad"]["paste_coverage"] = 90
    path = tmp_path / "components" / SAMPLES[1][0] / "spec.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    monkeypatch.setattr(publish, "WORKSPACE_ROOT", tmp_path)
    library = tmp_path / "library"
    library.mkdir()
    for filename in ("Common.SchLib", "Common.PcbLib"):
        shutil.copyfile(AD23_FIXTURE / filename, library / filename)
    catalog = tmp_path / "memory" / "CATALOG.yaml"
    catalog.parent.mkdir()
    catalog.write_text("schema_version: 1\ncomponents: []\n", encoding="utf-8")

    def unexpected_build(*args, **kwargs):
        pytest.fail("invalid stencil coverage reached a build stage")

    for name in ("build_3d", "build_ad_component"):
        monkeypatch.setattr(publish, name, unexpected_build)
    before = {file: file.read_bytes() for file in tmp_path.rglob("*") if file.is_file()}
    assert main(["publish", str(path)]) == 1
    assert "thermal paste_coverage" in capsys.readouterr().err
    failure, = (path.parent / "audit").glob("publish-*/publish_failure.json")
    assert json.loads(failure.read_text(encoding="utf-8"))["phase"] == "validate-spec"
    after = {file: file.read_bytes() for file in tmp_path.rglob("*") if file.is_file() and file != failure}
    assert before == after
    assert original.read_bytes() == previous


def test_r2_native_pin_text_and_r6_unused_font_table_entry():
    lib = AD23_FIXTURE / "Common.SchLib"
    original = parse_schlib(lib)["symbols"]["SOT23_6"]
    fonts = original["fonts"] | {2: ("Arial", 10)}
    styles = original["font_styles"] | {2: (0, False, False, False, False)}
    assert normalize_symbol(original) == normalize_symbol(original | {"fonts": fonts, "font_styles": styles})
    changed = original | {"fonts": {1: ("Courier New", 10)}}
    assert normalize_symbol(original) != normalize_symbol(changed)

    # Exercise the compressed PinTextData blocks with both custom-font labels in file order.
    payload = struct.pack("<BhIBhI", 0x10, 2, 0, 0x10, 2, 0)
    compressed = zlib.compress(payload)
    header = f"|HEADER=PinTextData|Weight={len(original['pins'])}\0".encode("ascii")
    pin_text = struct.pack("<I", len(header)) + header
    for index in range(len(original["pins"])):
        entry = bytes((0xD0, 1)) + str(index).encode("ascii") + struct.pack("<I", len(compressed)) + compressed
        pin_text += struct.pack("<I", (1 << 24) | len(entry)) + entry
    with olefile.OleFileIO(lib) as ole:
        raw = ole.openstream("SOT23_6/Data").read()
    styled = _symbol(raw, {"PinTextData": pin_text}, fonts)
    styled["font_styles"] = styles
    for record in styled["parameter_records"]:
        record["FONTID"] = "2"
    context = SimpleNamespace(symbol=styled, standards=load_design_standards(),
                              expected_symbol=SimpleNamespace(show_pin_names=True))
    assert component_rules.font(context).status == "PASS"
    changed = deepcopy(styled)
    changed["pin_text"][0]["name"]["font_id"] = None
    context.symbol = changed
    assert component_rules.font(context).status == "FAIL"
    assert "pin 1 name" in component_rules.font(context).detail
    assert normalize_symbol(styled) != normalize_symbol(changed)
