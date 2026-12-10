"""ADR-019 regressions for native AD23 regions and PCB-only batch release."""

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import shutil
import struct
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from shapely.geometry import Polygon
import yaml

from test_phase3_auditor import (
    FIXTURE, TARGET, _close_pads, _edit_stream, _install_previous, _upgrade_schematic_fixture,
    staged_ad, workspace,
)
from tools.ad_builder import runner
from tools.ad_builder.job import parse_build_job, parse_pcb_batch_job, serialize_build_job, serialize_pcb_batch_job
from tools.auditor import model_rules, pcb_rules, publish, regression
from tools.auditor._binary import LibraryFormatError, Reader
from tools.auditor.overlay import render_overlay
from tools.auditor.pcb_geometry import copper_clearance, mask_windows, silk_clearance, thermal_paste
from tools.auditor.pcblib_parser import COORD_MM, _pad, _parse_primitives, _region, normalize_footprint, parse_pcblib
from tools.auditor.report import AuditReport
from tools.cli import main
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.model3d.render import render_footprint
from tools.spec import load_spec
from tools.spec.geometry import Bounds, resolve_footprint, resolve_symbol
from tools.spec.schema import PadDef, PhysicalTerminal, ThermalPad


OUTLINE = [(-2, 0), (-1, 0), (0, 0), (0, .5), (-.8, .5), (-.8, 1.5), (-1.85, 1.5), (-2, 1.35), (-2, 0)]
PASTE = [[(-1.9, .1), (-1.45, .1), (-1.45, 1.4), (-1.9, 1.4)],
         [(-1.35, .1), (-.9, .1), (-.9, 1.4), (-1.35, 1.4)]]
ANCHOR = dict(designator="1", x_mm=-1.6, y_mm=.3, width_mm=.3, height_mm=.2)


@pytest.mark.parametrize(("changes", "message"), [
    (dict(x_mm=.15), "cover the anchor"),
    (dict(custom_outline_mm=[(0, 0), (1, 1), (0, 1), (1, 0)]), "valid simple"),
    (dict(custom_outline_mm=[(-2, 0), (0, 0)]), "three vertices"),
    (dict(hole_mm=.1), "requires an SMD"),
    (dict(paste_polygons_mm=[[(0, .1), (1, .1), (1, .2)]]), "paste-expanded envelope"),
    (dict(paste_polygons_mm=[[(0, 0), (1, 1), (0, 1), (1, 0)]]), "valid simple"),
    (dict(custom_outline_mm=None), "requires custom_outline_mm"),
])
def test_schema_rejects_invalid_polygons(changes, message):
    with pytest.raises(ValidationError, match=message):
        PadDef.model_validate(ANCHOR | dict(custom_outline_mm=OUTLINE, paste_polygons_mm=PASTE) | changes)


def test_schema_accepts_explicit_paste_in_expanded_envelope():
    pad = PadDef(**ANCHOR, custom_outline_mm=OUTLINE, paste_mask_expansion_mm=.05,
                 paste_polygons_mm=[[(.01, .1), (.04, .1), (.04, .2), (.01, .2)]])
    assert pad.paste_polygons_mm[0][2] == (.04, .2)


@pytest.fixture
def custom():
    standards = load_design_standards()
    spec = load_spec(FIXTURE / "spec.yaml", standards=standards)
    package = spec.package
    package.family = "custom"
    package.land_pattern.source = "datasheet_recommended"
    package.land_pattern.source_page = 1
    package.land_pattern.pads = [
        PadDef(**ANCHOR, custom_outline_mm=OUTLINE, solder_mask_expansion_mm=.05, paste_polygons_mm=PASTE),
        PadDef(designator="2", x_mm=.4, y_mm=.25, width_mm=.3, height_mm=.2),
    ]
    package.land_pattern.include_reference_outline = False
    package.dimensions.thermal_pad = ThermalPad(designator="1", length=.3, width=.2)
    fp = resolve_footprint(spec, standards)
    return SimpleNamespace(spec=spec, standards=standards, expected_fp=fp, footprint=_saved_layout(fp))


def _saved_layout(fp):
    pads = [
        p.model_dump() | dict(hole_mm=p.hole_mm or 0, rotation_deg=0, stack_mode=0, hole_shape=0,
                              hole_offset_mm=(0, 0), tenting_top=not p.solder_mask_enabled,
                              paste_enabled=p.paste_mask_enabled, mask_mode=2, paste_mode=2,
                              solder_mask_exp_mm=p.solder_mask_expansion_mm,
                              paste_mask_exp_mm=p.paste_mask_expansion_mm)
        for p in fp.pads
    ]
    tracks = [dict(layer=line.layer.replace(" ", ""), width_mm=line.width_mm,
                   x1_mm=line.start_mm[0], y1_mm=line.start_mm[1], x2_mm=line.end_mm[0], y2_mm=line.end_mm[1])
              for line in fp.silkscreen + fp.assembly + fp.courtyard]
    arcs = []
    if (marker := fp.pin1_marker) is not None:
        r = marker.diameter_mm / 4
        x, y = marker.center_mm
        arcs.append(dict(layer=marker.layer, cx_mm=x, cy_mm=y, radius_mm=r, width_mm=r * 2,
                         start_deg=0, end_deg=360))
    region_layers = {"TopLayer": "TOP", "TopSolder": "TOPSOLDER", "TopPaste": "TOPPASTE"}
    regions = [_region(_region_bytes(region.points_mm, region_layers[region.layer])) for region in fp.regions]
    return dict(name=fp.name, pads=pads, tracks=tracks, arcs=arcs, fills=[], other=[], regions=regions,
                bodies=[dict(layer="Mechanical13")])


def test_custom_resolution_and_rendering(custom, tmp_path):
    fp = custom.expected_fp
    assert [r.layer for r in fp.regions] == ["TopLayer", "TopSolder", "TopPaste", "TopPaste"]
    assert {r.pad_designator for r in fp.regions} == {"1"}
    assert len(fp.pads) == 2 and not fp.paste_windows
    assert not fp.pads[0].solder_mask_enabled and not fp.pads[0].paste_mask_enabled
    copper, mask, *_ = fp.regions
    assert len(copper.points_mm) == len(mask.points_mm) == 7
    assert Polygon(copper.points_mm).exterior.is_ccw
    assert Polygon(mask.points_mm).exterior.is_ccw
    assert Polygon(copper.points_mm).equals(Polygon(OUTLINE))
    assert copper.bounds == Bounds(-2, 0, 0, 1.5)
    assert mask.bounds == Bounds(-2.05, .05, -.05, 1.55)
    assert (-1.8707, 1.55) in mask.points_mm
    assert fp.component_bounds == Bounds(-2, 1.4, -1.45, 1.5)
    assert fp.model_bounds == Bounds(-1.4, 1.4, -1.45, 1.45)
    assert fp.courtyard_bounds == fp.component_bounds.expand(fp.courtyard_excess_mm)
    assert fp.pin1_marker.center_mm[0] == pytest.approx(-2.4)
    assert silk_clearance(custom.footprint)[0] == pytest.approx(.2)
    inspection = dict(mesh=dict(solids=[]), seating_slice=dict(pieces=[]), cylindrical_faces=[],
                      bottom_slice=dict(pieces=[]), lead_contact_boxes_z0=[])
    for renderer, footprint in ((render_overlay, custom.footprint), (render_footprint, fp)):
        image = tmp_path / (renderer.__name__ + ".png")
        renderer(footprint, inspection, image)
        assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_mask_and_paste_offsets_without_explicit_apertures(custom):
    pad = PadDef(**ANCHOR, custom_outline_mm=OUTLINE, solder_mask_expansion_mm=0,
                 paste_mask_expansion_mm=-.05)
    custom.spec.package.land_pattern.pads[0] = pad
    fp = resolve_footprint(custom.spec, custom.standards)
    copper, mask, paste = fp.regions
    assert mask.points_mm == copper.points_mm
    assert paste.bounds == Bounds(-1.95, -.05, .05, 1.45)
    assert len(paste.points_mm) == 7
    pad.solder_mask_enabled = pad.paste_mask_enabled = False
    assert resolve_footprint(custom.spec, custom.standards).regions == [copper]


def _job_kwargs(standards):
    return dict(standards=standards, schlib_path=Path("E:/adr019/Common.SchLib"),
                pcblib_path=Path("E:/adr019/Common.PcbLib"), result_path=Path("E:/adr019/result.txt"))


def test_single_and_pcb_batch_wire_round_trip(custom):
    spec, fp, standards = custom.spec, custom.expected_fp, custom.standards
    kwargs = _job_kwargs(standards)
    step = Path("E:/adr019/Component.step")
    payload = serialize_build_job(spec, resolve_symbol(spec, standards), fp, step, **kwargs)
    single = parse_build_job(payload)
    assert single.to_text() == payload
    copper = single.fields_for("PCB_REGION")[0]
    assert copper == ("TopLayer", "-2.0000,0.0000;0.0000,0.0000;0.0000,0.5000;-0.8000,0.5000;"
                      "-0.8000,1.5000;-1.8500,1.5000;-2.0000,1.3500")
    assert single.fields_for("PCB_PAD_FLAGS")[0] == (1, True, False, False)
    entries = [(spec, fp, step), (spec, replace(fp, name="SECOND"), step)]
    kwargs.pop("schlib_path")
    batch = serialize_pcb_batch_job(entries, **kwargs, close_docs_after_save=False)
    parsed = parse_pcb_batch_job(batch)
    assert parsed.to_text() == batch
    assert parsed.records[0].fields == (2, str(kwargs["pcblib_path"]), str(kwargs["result_path"]), False)
    assert parsed.records[1:len(parsed.records) // 2 + 1] == tuple(
        record for record in single.records if record.key.startswith("PCB_"))
    with pytest.raises(ValueError, match="duplicate batch footprint"):
        parse_pcb_batch_job(serialize_pcb_batch_job(entries[:1] * 2, **kwargs))
    with pytest.raises(ValueError, match="count differs"):
        parse_pcb_batch_job(batch.replace("META_PCB_BATCH|2", "META_PCB_BATCH|3", 1))
    for invalid in ("1.0000,2.0000;3.0000,4.0000", "nan,0.0000;1.0000,0.0000;0.0000,1.0000"):
        with pytest.raises(ValueError, match="PCB_REGION"):
            parse_build_job(payload.replace(copper[1], invalid))
        with pytest.raises(ValueError, match="PCB_REGION"):
            parse_pcb_batch_job(batch.replace(copper[1], invalid))


def _block(data):
    return struct.pack("<I", len(data)) + data


@pytest.mark.parametrize(("expansion", "disabled"), [
    (-999_990_000, True),  # AD23 writes -99,999 mil for a disabled opening.
    (-990_000_000, True),
    (-989_999_999, False),
    (-10_000, False),
])
def test_saved_pad_solder_mask_disable_sentinel(expansion, disabled):
    record = bytearray(186)
    record[0] = 1  # Top copper; the top tenting bit remains clear.
    record[49] = 2  # Rectangular SMD pad.
    struct.pack_into("<ii", record, 21, 100_000, 80_000)
    struct.pack_into("<i", record, 90, expansion)
    pad = _pad((b"\x011", b"", b"", b"", record, b""))
    assert pad["tenting_top"] is disabled
    assert pad["solder_mask_exp_mm"] == (0.0 if disabled else expansion * COORD_MM)


def _region_bytes(points, v7="TOP", legacy=1):
    props = f"|V7_LAYER={v7}|KIND=0|".encode() + b"\0"
    return (bytes([legacy]) + bytes(17) + _block(props) + struct.pack("<I", len(points))
            + b"".join(struct.pack("<dd", x / COORD_MM, y / COORD_MM) for x, y in points))


@pytest.mark.parametrize(("v7", "layer"), [
    ("TOP", "TopLayer"), ("BOTTOM", "BottomLayer"), ("TOPSOLDER", "TopSolder"),
    ("BOTTOMSOLDER", "BottomSolder"), ("TOPPASTE", "TopPaste"), ("BOTTOMPASTE", "BottomPaste"),
    ("UNKNOWN", "TopPaste"),
])
def test_decode_saved_region(v7, layer):
    points = [(-.123456789, .33), (1.0, 0), (-1.1, 2.34567)]
    data = _region_bytes(points, v7, legacy=35)
    assert _region(data) == dict(layer=layer, kind=0, points_mm=[pytest.approx(p) for p in points],
                                 properties={"V7_LAYER": v7, "KIND": "0"})
    parsed = _parse_primitives(Reader(b"\x0b" + _block(data)), 1, {})
    assert parsed["regions"] == [_region(data)] and parsed["other"] == []
    for invalid in (b"", data[:-1], data + b"\0", data.replace(b"KIND=0", b"KIND=X"),
                    _region_bytes([(0, 0), (1, 1)]), _region_bytes([(float("nan"), 0), *points])):
        with pytest.raises(LibraryFormatError):
            _region(invalid)


def test_r3_audits_region_geometry_and_ownership(custom):
    custom.copper = copper_clearance(custom.footprint)
    assert custom.copper[0] == pytest.approx(.25)
    assert set(custom.copper[1:3]) == {"1", "2"}
    assert {name for name, _ in mask_windows(custom.footprint)} == {"1", "2"}
    ratio = 100 * 1.17 / Polygon(OUTLINE).area
    assert thermal_paste(custom.footprint, "1") == pytest.approx(ratio)
    for number in (1, 2, 3, 4, 5, 6, 7, 10, 12, 14):
        assert pcb_rules.PCB_CHECKS[f"R3-PCB-{number:03d}"](custom).status == "PASS"

    copper, mask, *_ = custom.footprint["regions"]
    outline = copper["points_mm"]
    copper["points_mm"] = [(x + .12, y) for x, y in outline]
    custom.copper = copper_clearance(custom.footprint)
    assert custom.copper[0] == pytest.approx(.13)
    assert pcb_rules.copper(custom).status == "PASS"
    assert pcb_rules.copper_margin(custom).status == "FAIL"
    assert pcb_rules.pads(custom).status == "FAIL"
    copper["points_mm"] = outline
    mask["points_mm"] = [(x + .15, y) for x, y in mask["points_mm"]]
    assert pcb_rules.mask_web(custom).status == "FAIL"
    custom.footprint["tracks"].append(dict(layer="TopOverlay", width_mm=.15, x1_mm=-1.7, y1_mm=1.1,
                                           x2_mm=-.9, y2_mm=1.1))
    assert pcb_rules.silk_gap(custom).status == "FAIL"
    copper["points_mm"] = [(x - .04, y) for x, y in copper["points_mm"]]
    assert pcb_rules.courtyard_bounds(custom).status == "FAIL"


def test_layer_pair_gate_checks_regions_on_reserved_outline_layers(custom):
    custom.pcb_lib = {"layer_pairs": [
        dict(top="Mechanical13", bottom="Mechanical12", kind="Assembly", kind_verified=True),
        dict(top="Mechanical15", bottom="Mechanical14", kind="Courtyard", kind_verified=True),
    ]}
    assert pcb_rules.layer_pairs(custom).status == "PASS"
    original = custom.footprint["regions"][0]
    for layer in ("Mechanical1", "Mechanical13", "Mechanical15"):
        custom.footprint["regions"].append(original | {"layer": layer})
        assert pcb_rules.layer_pairs(custom).status == "FAIL"
        custom.footprint["regions"].pop()


@pytest.mark.parametrize(("distance", "status"), [(.7, "PASS"), (.3, "FAIL"), (.299, "FAIL"), (.30005, "FAIL")])
def test_gate_allows_separate_pads_and_blocks_overlapping_or_abutting(custom, distance, status):
    gate = pcb_rules.PCB_CHECKS["R3-PCB-014"]
    saved = custom.footprint["pads"]
    original = saved[1]
    saved.append(original | {"x_mm": original["x_mm"] + distance})
    result = gate(custom)
    assert result.status == status
    if status == "FAIL":
        assert "pad '2': 2 pads on TopLayer" in result.detail


@pytest.mark.parametrize("fault", ["not_tented", "paste_enabled", "missing_region", "partially_covered"])
def test_gate_checks_saved_anchor_flags_and_full_coverage(custom, fault):
    anchor = custom.footprint["pads"][0]
    regions = custom.footprint["regions"]
    if fault == "not_tented":
        anchor["tenting_top"] = False
    elif fault == "paste_enabled":
        anchor["paste_enabled"] = True
    elif fault == "missing_region":
        regions.pop(0)
    else:
        regions[0]["points_mm"] = [(-1.70, 0), (0, 0), (0, .5), (-1.70, .5)]
    result = pcb_rules.no_overlapping_same_designator_pads(custom)
    assert result.status == "FAIL" and "fully covered" in result.detail


def _contact(x, y):
    vertices = [(x + dx, y + dy, 0) for dx, dy in [(-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05)]]
    return dict(solid_index=0, bbox_mm=dict(xmin=x-.05, ymin=y-.05, xmax=x+.05, ymax=y+.05, length=.1, width=.1),
                vertices_mm=vertices, triangles=[(0, 1, 2), (0, 2, 3)])


def test_r4_contact_overlaps_copper_outside_anchor(custom):
    custom.spec.package.dimensions.thermal_pad = None
    custom.spec.package.dimensions.physical_terminals = {
        "1": PhysicalTerminal(x_mm=-1.25, y_mm=1.1, width_mm=.1, height_mm=.1),
    }
    custom.expected_fp = resolve_footprint(custom.spec, custom.standards)
    measurement = dict(seating_slice=dict(pieces=[_contact(-1.25, 1.1), _contact(.4, .25)]))
    custom.measurements = (measurement, measurement)
    assert model_rules.terminal_projection(custom).status == "PASS"
    custom.footprint["regions"].clear()
    assert model_rules.terminal_projection(custom).status == "FAIL"


def test_r6_region_normalization_preserves_geometry_and_mechanical_layer_use():
    points = [(0, 0), (1, 0), (.5, 1)]

    def saved(pts):
        base = dict(tracks=[], arcs=[], fills=[], pads=[], bodies=[], other=[], name="pad")
        return base | _parse_primitives(Reader(b"\x0b" + _block(_region_bytes(pts, "unknown", 69))), 1, {})

    expected = saved(points)
    reordered = saved([points[1], points[0], points[2], points[1]])
    changed = saved([(0, 0), (1, 0), (.51, 1)])
    assert normalize_footprint(expected) == normalize_footprint(reordered)
    assert normalize_footprint(expected) != normalize_footprint(changed)
    assert regression._used_layers(expected) == {"Mechanical13"}
    empty = parse_pcblib(FIXTURE / "Common.PcbLib")["footprints"][TARGET]
    legacy = {k: v for k, v in empty.items() if k != "regions"}
    assert normalize_footprint(empty) == normalize_footprint(legacy)


def test_repository_specs_have_no_overlapping_or_abutting_same_designator_pads():
    standards = load_design_standards()
    paths = sorted((WORKSPACE_ROOT / "components").glob("*/*/spec.yaml"), key=lambda path: path.as_posix())
    assert paths
    errors = []
    for path in paths:
        spec = load_spec(path, standards=standards)
        fp = resolve_footprint(spec, standards)
        result = pcb_rules.no_overlapping_same_designator_pads(
            SimpleNamespace(spec=spec, footprint=_saved_layout(fp)))
        if result.status != "PASS":
            errors.append(f"{spec.part_id}: {result.detail}")
    assert not errors, "\n".join(errors)


def test_native_script_ascii_and_batch_reopen():
    data = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_bytes()
    assert data.isascii()
    script = data.decode("ascii").replace("\r\n", "\n")
    assert "Reg := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);" in script
    assert "Contour := PCBServer.PCBContourFactory;" in script
    assert "Contour.AddPoint(Comp.X + JobMM(Xs), Comp.Y + JobMM(Ys));" in script
    assert "Reg.SetOutlineContour(Contour);" in script
    assert "Comp.GetPrimitiveCount(MkSet(eRegionObject)) = Regions" in script
    batch = script.split("procedure ExecutePcbBatchJob(", 1)[1].split("procedure ExecuteBuildJob(", 1)[0]
    for call in ("OpenBuildLibrary(", "PCBServer.PreProcess;", "PCBServer.PostProcess;",
                 "SaveBuildLibrary(", "ReopenPcbLibrary(", "VerifySavedFootprint("):
        assert batch.count(call) == 1


@pytest.mark.parametrize("fault", [None, "undeclared_footprint", "shared_user", "audit",
                                  "unwaived_warning", "catalog_replace"])
def test_pcb_batch_atomic_release_and_r6(staged_ad, monkeypatch, fault):
    w = staged_ad
    targets = _install_previous(w, with_existing=True)
    _upgrade_schematic_fixture(targets["schematic"], symbol_name="OLD23_6")
    _edit_stream(targets["pcb"], f"{TARGET}/Data", _close_pads)
    if fault != "shared_user":
        spec_doc = yaml.safe_load(w.spec.read_bytes())
        spec_doc["package"]["shared_footprint_users"] = ["OLD23_6"]
        if fault is None:
            spec_doc["package"]["model3d"] = {"filename": "vendor.step"}
        w.spec.write_text(yaml.safe_dump(spec_doc, allow_unicode=True), encoding="utf-8")
    catalog = w.root / "memory" / "CATALOG.yaml"
    catalog.parent.mkdir()
    shutil.copyfile(w.catalog, catalog)
    latest = w.spec.parent / "audit" / "audit_report.json"
    latest.parent.mkdir()
    latest.write_bytes(b"previous audit")
    prior = {path: path.read_bytes() for path in (*targets.values(), catalog, latest)}
    sch_timestamp = targets["schematic"].stat().st_mtime_ns
    calls = []

    def native(executable, job, timeout_sec):
        assert job.pcblib_path.read_bytes() == prior[targets["pcb"]]
        assert not job.schlib_path.exists()
        assert job.job_path.read_text(encoding="utf-8-sig").startswith("META_PCB_BATCH|1|")
        calls.append(job)
        shutil.copyfile(FIXTURE / "with_existing" / w.pcb.name, job.pcblib_path)
        if fault in {"undeclared_footprint", "audit"}:
            name = "OLD23_6" if fault == "undeclared_footprint" else TARGET
            _edit_stream(job.pcblib_path, f"{name}/Data", _close_pads)
        return {"PCB_BATCH_COUNT": "1"}

    monkeypatch.setattr(publish, "WORKSPACE_ROOT", w.root)
    monkeypatch.setattr(publish, "load_design_standards", lambda: w.standards)
    monkeypatch.setattr(runner, "_run_ad23", native)
    if fault == "unwaived_warning":
        from tools.auditor.engine import CHECKS
        from tools.auditor.checks import check

        monkeypatch.setitem(CHECKS, "R3-PCB-004", lambda ctx: check(False, "injected clearance warning"))
    if fault == "catalog_replace":
        original_replace = Path.replace

        def fail_catalog_replace(source, target):
            if target == catalog and source.name == "new":
                raise OSError("injected catalog replacement failure")
            return original_replace(source, target)

        monkeypatch.setattr(Path, "replace", fail_catalog_replace)
    if fault:
        message = {"undeclared_footprint": "R6-REG-005", "shared_user": "R6-REG-006",
                   "audit": "R3-PCB-001", "unwaived_warning": "R3-PCB-004",
                   "catalog_replace": "injected catalog replacement failure"}[fault]
        with pytest.raises(publish.PublishError, match=message):
            publish.publish_pcb_batch([w.spec])
        assert {path: path.read_bytes() for path in prior} == prior
    else:
        batch, reports = publish.publish_pcb_batch([w.spec])
        assert batch.part_id == "batch_pcb_update"
        assert reports == [latest]
        report = json.loads(latest.read_bytes())
        assert report["passed"] and len(report["rules"]) == 44
        r6 = {rule["rule_id"]: rule for rule in report["rules"] if rule["rule_id"].startswith("R6-")}
        assert all(rule["status"] == "PASS" for rule in r6.values())
        assert "1 undeclared footprints" in r6["R6-REG-005"]["detail"]
        entry, = yaml.safe_load(catalog.read_bytes())["components"]
        assert entry["part_id"] == TARGET
        assert WORKSPACE_ROOT / entry["step"] == w.archive
        assert (batch.batch_dir / w.pcb.name).read_bytes() == prior[targets["pcb"]]
        assert (batch.batch_dir / w.sch.name).read_bytes() == prior[targets["schematic"]]
        assert targets["pcb"].read_bytes() != prior[targets["pcb"]]
    assert len(calls) == 1
    assert targets["schematic"].read_bytes() == prior[targets["schematic"]]
    assert targets["schematic"].stat().st_mtime_ns == sch_timestamp


def test_pcb_batch_validates_duplicates_and_step_before_opening_libraries(staged_ad, monkeypatch):
    w = staged_ad
    monkeypatch.setattr(publish, "WORKSPACE_ROOT", w.root)
    monkeypatch.setattr(publish, "load_design_standards", lambda: w.standards)
    monkeypatch.setattr(publish, "_write_batch", lambda *args: pytest.fail("backup before batch validation"))
    with pytest.raises(publish.PublishError, match="duplicate batch part ID"):
        publish.publish_pcb_batch([w.spec, w.spec])
    second = w.spec.parents[1] / "SECOND" / "spec.yaml"
    second.parent.mkdir()
    second.write_text(w.spec.read_text(encoding="utf-8").replace("part_id: SOT23_6", "part_id: SECOND"),
                      encoding="utf-8")
    with pytest.raises(publish.PublishError, match="duplicate batch footprint"):
        publish.publish_pcb_batch([w.spec, second])
    w.archive.unlink()
    with pytest.raises(publish.PublishError, match="archived STEP not found"):
        publish.publish_pcb_batch([w.spec])


def test_pcb_batch_audits_every_entry_against_the_same_parses(staged_ad, monkeypatch):
    w = staged_ad
    targets = _install_previous(w, with_existing=True)
    old_pcb = targets["pcb"].read_bytes()
    second = w.spec.parents[1] / "OLD23_6" / "spec.yaml"
    second.parent.mkdir()
    second.write_text(w.spec.read_text(encoding="utf-8").replace(TARGET, "OLD23_6"), encoding="utf-8")
    shutil.copyfile(w.archive, w.archive.with_name("OLD23_6.step"))
    seen = []

    def native(executable, job, timeout):
        assert parse_pcb_batch_job(job.job_path.read_text(encoding="utf-8-sig")).records[0].fields[0] == 2
        return {"PCB_BATCH_COUNT": "2"}

    def audit(path, **kwargs):
        assert kwargs["allowed_changed_symbols"] == set()
        assert kwargs["allowed_changed_footprints"] == {TARGET, "OLD23_6"}
        assert kwargs["schlib"] == targets["schematic"]
        assert kwargs["pcblib"] != targets["pcb"]
        seen.append((path, kwargs))
        return AuditReport(path, kwargs["output_dir"], 1, errors=["injected incomplete audit"])

    monkeypatch.setattr(publish, "WORKSPACE_ROOT", w.root)
    monkeypatch.setattr(publish, "load_design_standards", lambda: w.standards)
    monkeypatch.setattr(runner, "_run_ad23", native)
    monkeypatch.setattr(publish, "audit_component", audit)
    with pytest.raises(publish.PublishError, match="injected incomplete audit"):
        publish.publish_pcb_batch([w.spec, second])
    assert [path for path, _ in seen] == [w.spec, second]
    for key in ("parsed_schlib", "parsed_pcblib", "parsed_baseline_pair"):
        assert seen[0][1][key] is seen[1][1][key]
    assert targets["pcb"].read_bytes() == old_pcb


def test_publish_pcb_cli_combines_paths_and_list(tmp_path, monkeypatch):
    spec_list = tmp_path / "specs.txt"
    spec_list.write_text("# ADR-019\n\nfolder with spaces/spec.yaml\n", encoding="utf-8-sig")
    called = []

    def publish_batch(paths, *, timeout_sec):
        called.append((paths, timeout_sec))
        return SimpleNamespace(batch_dir=tmp_path / "backup"), [tmp_path / "audit_report.json"]

    monkeypatch.setattr(publish, "publish_pcb_batch", publish_batch)
    assert main(["publish-pcb", "direct/spec.yaml", "--spec-list", str(spec_list), "--timeout", "45"]) == 0
    assert called == [([Path("direct/spec.yaml"), tmp_path / "folder with spaces/spec.yaml"], 45)]
