"""Verify Phase 1 against real FreeCAD STEP round trips."""

import json
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from math import hypot
from types import SimpleNamespace

import pymupdf
import pytest
import yaml
from PIL import Image
from pydantic import ValidationError

from tools.ad_builder.job import parse_build_job, serialize_build_job
from tools.auditor.model_rules import direction
from tools.auditor.pcb_geometry import silk_clearance
from tools.auditor.pcb_rules import origin, pin_one_mark, silk_gap
from tools.cli import main
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.extractor.pdf_helper import render_page, scan_pdf
from tools.model3d.builder import build_3d, inspect_step
from tools.spec import ComponentSpec, dump_spec_schema_json, load_spec
from tools.spec.geometry import centered_bounds, resolve_footprint, resolve_symbol
from tools.spec.schema import LandPattern, PadDef, Symbol


@pytest.mark.parametrize(("changes", "error"), [
    ({}, None),
    ({"fine_pitch_copper_clearance_mm": 0.10}, None),
    ({"fine_pitch_copper_clearance_mm": 0.099}, "at least 0.10"),
    ({"fine_pitch_copper_clearance_mm": 0.127}, "below 0.127"),
    ({"fine_pitch_copper_clearance_mm": 0.15}, "below 0.127"),
    ({"fine_pitch_clearance_reason": None}, "cite the datasheet"),
    ({"fine_pitch_clearance_reason": "  "}, "fine_pitch_clearance_reason"),
    ({"fine_pitch_copper_clearance_mm": None}, "requires fine_pitch_copper_clearance_mm"),
    ({"source": "ipc_nominal"}, "requires datasheet_recommended"),
])
def test_fine_pitch_land_pattern_clearance(changes, error):
    data = dict(
        source="datasheet_recommended", source_page=2,
        pads=[dict(designator="1", x_mm=0, y_mm=0, width_mm=0.23, height_mm=0.75)],
        fine_pitch_copper_clearance_mm=0.12,
        fine_pitch_clearance_reason="User approved retaining Figure 2 on PDF page 2.",
    ) | changes
    if error:
        with pytest.raises(ValidationError, match=error):
            LandPattern.model_validate(data)
    else:
        pattern = LandPattern.model_validate(data)
        assert pattern.fine_pitch_copper_clearance_mm == data["fine_pitch_copper_clearance_mm"]


def test_custom_physical_terminals_are_independent_of_lands():
    standards = load_design_standards()
    path = WORKSPACE_ROOT / "components" / "sensor" / "MDT_TMR4101" / "spec.yaml"
    spec = load_spec(path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    first = next(terminal for terminal in footprint.terminals if terminal.designator == "1")
    land = next(pad for pad in footprint.pads if pad.designator == "1")
    assert (first.x_mm, first.y_mm, first.length_mm, first.width_mm) == (-0.41, -0.1825, 0.20, 0.225)
    assert (land.x_mm, land.y_mm) == (-0.41, -0.245)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    terminals = data["package"]["dimensions"]["physical_terminals"]
    terminals["EP"] = terminals.pop("1")
    with pytest.raises(ValidationError, match="explicit non-thermal SMD pads"):
        ComponentSpec.model_validate(data)


@pytest.mark.parametrize(("changes", "valid"), [
    ({}, True),
    ({"width_mm": 1.8, "height_mm": 1.0, "slot_rotation_deg": 0}, True),
    ({"slot_rotation_deg": 270}, True),
    ({"slot_rotation_deg": 0}, False),
    ({"hole_mm": None}, False),
    ({"slot_length_mm": 0.6}, False),
    ({"slot_length_mm": 1.8}, False),
    ({"hole_mm": 1.0}, False),
    ({"width_mm": 0.6, "height_mm": 1.4, "plated": False}, True),
    ({"width_mm": 0.59, "height_mm": 1.4, "plated": False}, False),
    ({"width_mm": 0.6, "height_mm": 1.39, "plated": False}, False),
])
def test_slotted_pad_geometry(changes, valid):
    data = dict(designator="MP1", x_mm=0, y_mm=0, width_mm=1.0, height_mm=1.8, shape="oval",
                hole_mm=0.6, slot_length_mm=1.4, slot_rotation_deg=90) | changes
    if valid:
        assert PadDef.model_validate(data).slot_length_mm == data["slot_length_mm"]
    else:
        with pytest.raises(ValidationError, match="slot"):
            PadDef.model_validate(data)


@pytest.mark.parametrize(("part", "name", "length", "angle", "plated"), [
    ("HANBO_MC_107DMS", "MP1", "1.7000", "90.0000", True),
    ("XUNPU_TYPEC_501S_ACP24H92", "MH2", "1.0000", "0.0000", False),
])
def test_slotted_footprint_job_round_trip(tmp_path, standards, part, name, length, angle, plated):
    spec = load_spec(WORKSPACE_ROOT / "components" / "connector" / part / "spec.yaml", standards=standards)
    payload = serialize_build_job(
        spec, resolve_symbol(spec, standards), resolve_footprint(spec, standards), tmp_path / "model.step",
        standards=standards, schlib_path=tmp_path / "test.SchLib", pcblib_path=tmp_path / "test.PcbLib",
        result_path=tmp_path / "result.txt",
    )
    job = parse_build_job(payload)
    pads = job.fields_for("PCB_PAD")
    index = next(i for i, fields in enumerate(pads) if fields[0] == name)
    assert pads[index][7:9] == (Decimal("0.6000"), Decimal("0.0000"))
    assert pads[index][-2:] == (Decimal(length), Decimal(angle))
    assert job.fields_for("PCB_PAD_FLAGS")[index] == (index + 1, plated, True, False)
    assert parse_build_job(job.to_text()) == job

    old = "\n".join(line.rsplit("|", 2)[0] if line.startswith("PCB_PAD|") else line
                    for line in payload.splitlines())
    assert all(fields[-2:] == (0, 0) for fields in parse_build_job(old).fields_for("PCB_PAD"))


@pytest.mark.parametrize(("part", "body_y", "overall_y"), [
    ("XUNPU_PCIE_52P52H", (-3.70, 4.50), (-4.58, 4.50)),
    ("XUNPU_SMN_303", (-6.86, 6.86), (-6.86, 7.64)),
])
def test_custom_connector_envelopes_use_the_pcb_datum(part, body_y, overall_y):
    standards = load_design_standards()
    path = WORKSPACE_ROOT / "components" / "connector" / part / "spec.yaml"
    spec = load_spec(path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    assert (footprint.body_bounds.ymin, footprint.body_bounds.ymax) == pytest.approx(body_y)
    assert (footprint.component_bounds.ymin, footprint.component_bounds.ymax) == pytest.approx(overall_y)
    spec.package.component_center_mm = (0.0, 20.0)
    with pytest.raises(ValueError, match="component envelope must enclose the body"):
        resolve_footprint(spec, standards)


def _dims(**nominal):
    return {key: {"nom": value} for key, value in nominal.items()}


CASES = {
    "chip": {
        "name": "CHIP_0603", "category": "passive",
        "dimensions": {"pin_count": 2, **_dims(body_length=1.6, body_width=0.8, body_height=0.5, lead_length=0.3)},
        "bbox": (1.6, 0.8, 0.5), "zmin": 0, "contacts": 2,
    },
    "sot23": {
        "name": "SOT23_6", "category": "ic",
        "dimensions": {"pin_count": 6, **_dims(body_length=1.6, body_width=2.9, body_height=1.15,
                       lead_span_x=2.8, lead_width=0.35, lead_length=0.35, pitch=0.95, standoff=0.1)},
        "bbox": (2.8, 2.9, 1.15), "zmin": 0, "contacts": 6,
    },
    "qfn": {
        "name": "QFN16_EP", "category": "ic",
        "dimensions": {"pin_count": 16, **_dims(body_length=3, body_width=3, body_height=0.8,
                       lead_width=0.23, lead_length=0.35, pitch=0.5, standoff=0.035),
                       "thermal_pad": {"length": 1.6, "width": 1.6, "designator": "EP", "paste_coverage": 60}},
        "bbox": (3.0, 3.0, 0.8), "zmin": 0, "contacts": 17,
    },
    "pin_header": {
        "name": "PIN_HEADER_1X4", "category": "connector",
        "dimensions": {"pin_count": 4, "rows": 1, "cols": 4, **_dims(body_length=10.16,
                       body_width=2.54, body_height=2.5, pitch=2.54, tht_lead_diameter=0.90509668,
                       tht_pin_tail_length=3.0, tht_pin_above_body_length=3.0)},
        "bbox": (10.16, 2.54, 8.5), "zmin": -3.0, "contacts": 4,
    },
}


def _spec_data(family):
    case = CASES[family]
    kind = {"passive": "R:普通电阻", "ic": "U:集成电路", "connector": "P:连接器"}[case["category"]]
    # Use synthetic source references for engine tests independently of any catalog entry.
    pins = [str(i) for i in range(1, case["dimensions"]["pin_count"] + 1)]
    thermal = case["dimensions"].get("thermal_pad")
    if thermal:
        pins.append(thermal["designator"])
    return {
        "part_id": case["name"], "category": case["category"],
        "metadata": {"designator_prefix": kind[0], "component_type": kind,
                     "parameter_detail": "10kΩ ±1% 1/10W" if family == "chip" else "",
                     "comment": case["name"], "description": "Geometry test fixture",
                     "manufacturer": "Common Library Reference", "mpn": case["name"], "datasheet_file": "fixture.pdf",
                     "datasheet_revision": "1"},
        "sources": [{"item": "package outline", "page": 1, "table_or_figure": "Figure 1"}],
        "symbol": {"name": case["name"], "style": "two_pin_passive" if family == "chip" else "ic_box",
                   "pins": [{"designator": pin, "name": f"Pin {pin}", "electrical_type": "passive",
                             "side": ("left", "right", "top", "bottom")[i % 4],
                             "group": f"group {i % 3}", "source_page": 1} for i, pin in enumerate(pins)]},
        "package": {"family": family, "footprint_name": case["name"], "dimensions": deepcopy(case["dimensions"]),
                    "mount_type": "tht" if family == "pin_header" else "smd",
                    "origin_convention": "tht_pin_1" if family == "pin_header" else "geometric_center",
                    "land_pattern": {"source": "ipc_nominal"}},
    }


def _multipart_spec_data():
    data = _spec_data("sot23")
    symbol = data["symbol"]
    symbol.update(part_count=2, part_names={"1": "Control", "2": "Power"})
    for index, pin in enumerate(symbol["pins"]):
        pin.update(part_id=1 if index == 0 else 2, side="bottom" if index == 5 else "left")
    symbol["pins"][1]["name"] = "LONG_POWER_SIGNAL"
    return data


def _write_spec(tmp_path, data):
    path = tmp_path / "components" / data["category"] / data["part_id"] / "spec.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


@pytest.fixture
def standards():
    return load_design_standards()


@pytest.mark.parametrize(("changes", "error"), [
    ({"part_count": 3}, "every symbol part must have at least one pin"),
    ({"part_count": 1, "part_names": {}}, "pin 2 part_id 2 is outside 1..1"),
    ({"part_names": {0: "Invalid"}}, "part_names key 0 is outside 1..2"),
    ({"part_names": {3: "Invalid"}}, "part_names key 3 is outside 1..2"),
])
def test_symbol_rejects_invalid_parts(changes, error):
    with pytest.raises(ValidationError, match=error):
        Symbol.model_validate(_multipart_spec_data()["symbol"] | changes)


@pytest.mark.parametrize("with_bottom_pin", [True, False])
def test_multipart_symbol_layout(standards, with_bottom_pin):
    data = _multipart_spec_data()
    if not with_bottom_pin:
        data["symbol"]["pins"][-1]["side"] = "right"
    spec = ComponentSpec.model_validate(data)
    symbol = resolve_symbol(spec, standards)

    assert symbol.part_count == 2
    assert [(p.part_id, p.name) for p in symbol.parts] == [(1, "Control"), (2, "Power")]
    first, second = symbol.parts
    assert first.body_width_mil == symbol.body_width_mil == 1000
    assert first.body_height_mil == symbol.body_height_mil == 400
    assert second.body_width_mil > first.body_width_mil
    assert second.body_height_mil > first.body_height_mil
    for part in symbol.parts:
        pins = [pin for pin in symbol.pins if pin.part_id == part.part_id]
        for pin in pins:
            if pin.side == "bottom":
                assert pin.body_y_mil == -part.body_height_mil / 2
            else:
                sign = -1 if pin.side == "left" else 1
                assert pin.body_x_mil == sign * part.body_width_mil / 2
            assert (pin.x_mil % 100, pin.y_mil % 100) == (0, 0)
    assert [p.part_id for p in symbol.pins] == [1, 2, 2, 2, 2, 2]
    x, y = -second.body_width_mil / 2, second.body_height_mil / 2
    mpn_y = -y - standards.schematic.mpn_body_gap_mil
    if with_bottom_pin:
        pin = next(pin for pin in symbol.pins if pin.side == "bottom")
        mpn_y = pin.y_mil - standards.schematic.mpn_bottom_pin_gap_mil
    assert symbol.parameter_locations_mil == {
        "Designator": (x, y + 300), "Comment": (x, y + 160), "规格型号": (x, mpn_y),
    }


def test_single_part_symbol_retains_legacy_geometry(standards):
    data = _spec_data("chip")
    implicit = resolve_symbol(ComponentSpec.model_validate(data), standards)
    data["symbol"]["part_count"] = 1
    for pin in data["symbol"]["pins"]:
        pin["part_id"] = 1
    assert resolve_symbol(ComponentSpec.model_validate(data), standards) == implicit
    assert implicit.part_count == 1
    assert (implicit.body_width_mil, implicit.body_height_mil) == (1800, 400)
    assert [(p.part_id, p.x_mil, p.y_mil, p.body_x_mil, p.body_y_mil) for p in implicit.pins] == [
        (1, -1100, 0, -900, 0), (1, 1100, 0, 900, 0),
    ]
    assert implicit.parameter_locations_mil == {
        "Designator": (-900, 500), "Comment": (-900, 360), "规格型号": (-900, -380),
    }


def test_switch_category_accepts_switch_bom_type(tmp_path, standards):
    data = _spec_data("pin_header")
    data["category"] = "switch"
    data["metadata"].update(component_type="S:开关", designator_prefix="S")
    spec = load_spec(_write_spec(tmp_path, data), standards=standards)
    assert spec.category == "switch"
    assert spec.metadata.designator_prefix == "S"

    data["category"] = "switches"
    with pytest.raises(ValueError, match="category"):
        load_spec(_write_spec(tmp_path, data), standards=standards)


@pytest.mark.parametrize(("field", "value"), [
    ("component_type", "P:非标准连接器"),
    ("component_type", "P：连接器"),
    ("component_type", " P:连接器"),
    ("designator_prefix", "J"),
    ("designator_prefix", "P?"),
    ("designator_prefix", "p"),
    ("material_name", "旧字段"),
    ("do_not_populate", "未知"),
])
def test_bom_metadata_rejects_invalid_values(field, value):
    data = _spec_data("pin_header")
    data["metadata"][field] = value
    with pytest.raises(ValidationError, match=field):
        ComponentSpec.model_validate(data)


@pytest.mark.parametrize(("tokens", "extra", "error"), [
    (["stm32g473me", "y", "6", "tr"], {}, None),
    ([], {}, "at least two tokens"),
    (["STM32G473MEY6TR"], {}, "at least two tokens"),
    (["STM32G473ME", "Y", "6", "ZZ"], {}, "concatenate"),
    (["ST", "M32G473MEY6TR"], {}, "four alphanumeric characters"),
    (["STM32G473ME", "Y6TR"], {"datasheet_mpn_match": "STM32G473ME"}, "mutually exclusive"),
    (["STM32G473ME", "Y6TR"], {"datasheet_order_code_template": "(Type Number)Y6TR"}, "mutually exclusive"),
])
def test_datasheet_mpn_tokens_schema(tokens, extra, error):
    data = _spec_data("sot23")
    data["metadata"].update(mpn="STM32G473MEY6TR", datasheet_mpn_tokens=tokens, **extra)
    if error:
        with pytest.raises(ValidationError, match=error):
            ComponentSpec.model_validate(data)
    else:
        assert ComponentSpec.model_validate(data).metadata.datasheet_mpn_tokens == tokens


@pytest.mark.parametrize("reason", [None, "", " \t\n"])
def test_reference_outline_requires_engineering_reason(reason):
    data = _spec_data("pin_header")
    land = data["package"]["land_pattern"]
    land["include_reference_outline"] = True
    if reason is not None:
        land["reference_outline_reason"] = reason
    with pytest.raises(ValidationError, match="reference_outline_reason"):
        ComponentSpec.model_validate(data)


def test_reference_outline_explicit_exception(standards):
    data = _spec_data("pin_header")
    land = data["package"]["land_pattern"]
    land["reference_outline_reason"] = "  Align a test connector with the board edge in Figure 1.  "
    spec = ComponentSpec.model_validate(data)
    assert spec.package.land_pattern.reference_outline_reason is None
    assert resolve_footprint(spec, standards).reference_outline == []

    land["include_reference_outline"] = True
    spec = ComponentSpec.model_validate(data)
    assert spec.package.land_pattern.reference_outline_reason == land["reference_outline_reason"].strip()
    footprint = resolve_footprint(spec, standards)
    reference = footprint.reference_outline
    assert {line.layer for line in reference} == {"Mechanical 1"}
    assert [(line.start_mm, line.end_mm, line.width_mm) for line in reference] == [
        (line.start_mm, line.end_mm, line.width_mm) for line in footprint.assembly[:4]
    ]


@pytest.mark.parametrize(("enabled", "end", "error"), [
    (False, [1, 0], "reference_outline_segments requires include_reference_outline: true"),
    (True, [0, 0], "reference segment endpoints must differ"),
])
def test_reference_outline_rejects_invalid_segments(enabled, end, error):
    data = _spec_data("pin_header")
    data["package"]["land_pattern"].update(
        include_reference_outline=enabled,
        reference_outline_reason="Board slot according to Figure 1.",
        reference_outline_segments=[{"start_mm": [0, 0], "end_mm": end}],
    )
    with pytest.raises(ValidationError, match=error):
        ComponentSpec.model_validate(data)


@pytest.mark.parametrize("family", CASES)
def test_spec_ipc_and_real_step_round_trip(family, standards, tmp_path, capsys):
    case = CASES[family]
    path = _write_spec(tmp_path, _spec_data(family))
    assert main(["validate-spec", str(path)]) == 0
    assert "[OK]" in capsys.readouterr().out
    spec = load_spec(path)
    assert spec.package.model3d.filename == f"{case['name']}.step"
    symbol = resolve_symbol(spec, standards.model_dump())
    assert set(symbol.parameters) == set(standards.schematic.required_parameters)
    for pin in symbol.pins:
        assert pin.pin_length_mil == 200
        assert all(value % 100 == 0 for value in (pin.x_mil, pin.y_mil, pin.body_x_mil, pin.body_y_mil))
    assert len({(pin.x_mil, pin.y_mil) for pin in symbol.pins}) == len(symbol.pins)

    pcb = resolve_footprint(spec, standards)
    assert len(pcb.pads) == case["contacts"]
    assert pcb.reference_outline == []
    assert pcb.assembly[-1].layer == "Mechanical 13"
    assert pcb.courtyard[0].layer == "Mechanical 15"
    assert pcb.courtyard[0].start_mm == pcb.courtyard[-1].end_mm
    assert pcb.courtyard_excess_mm == 0.25
    for pad in pcb.pads:
        for box in (pad.bounds, pcb.component_bounds):
            assert box.expand(0.25).union(pcb.courtyard_bounds) == pcb.courtyard_bounds
        px, py = pcb.pin1_marker.center_mm
        box = pad.bounds
        dx = max(box.xmin - px, 0, px - box.xmax)
        dy = max(box.ymin - py, 0, py - box.ymax)
        assert hypot(dx, dy) - pcb.pin1_marker.diameter_mm / 2 >= 0.2 - 1e-9
        for line in pcb.silkscreen:
            stroke = centered_bounds((line.start_mm[0] + line.end_mm[0]) / 2,
                                     (line.start_mm[1] + line.end_mm[1]) / 2,
                                     abs(line.start_mm[0] - line.end_mm[0]),
                                     abs(line.start_mm[1] - line.end_mm[1])).expand(line.width_mm / 2)
            gap_x = max(box.xmin - stroke.xmax, stroke.xmin - box.xmax, 0)
            gap_y = max(box.ymin - stroke.ymax, stroke.ymin - box.ymax, 0)
            assert hypot(gap_x, gap_y) >= 0.2 - 1e-9
    if family == "chip":
        ipc = pcb.ipc_calculations[0]
        contribution = hypot(0.10, 0.05)
        assert ipc.z_mm == pytest.approx(1.6 + 2 * 0.35 + contribution)
        assert ipc.g_mm == pytest.approx(1.6 - 2 * 0.3 - contribution)
        assert ipc.x_mm == pytest.approx(0.8 + contribution)
    elif family == "qfn":
        ep = next(pad for pad in pcb.pads if pad.designator == "EP")
        assert not ep.paste_mask_enabled
        assert len(pcb.paste_windows) == 4
        area = sum((fill.bounds.xmax - fill.bounds.xmin) * (fill.bounds.ymax - fill.bounds.ymin)
                   for fill in pcb.paste_windows)
        assert area / (ep.width_mm * ep.height_mm) == pytest.approx(0.60)
    elif family == "pin_header":
        assert [(p.x_mm, p.y_mm) for p in pcb.pads] == [(0, 0), (2.54, 0), (5.08, 0), (7.62, 0)]
        assert all(p.layer == "MultiLayer" and p.hole_mm == pytest.approx(1.15509668) for p in pcb.pads)

    result = build_3d(path, standards=standards, models_dir=tmp_path / "library" / "3d_models")
    assert result.step_path.read_bytes().startswith(b"ISO-10303-21")
    report = json.loads(result.metrics_path.read_text(encoding="utf-8"))
    assert report["is_valid"]
    assert report["step_sha256"] == sha256(result.step_path.read_bytes()).hexdigest()
    assert report["solid_count"] == case["contacts"] + 1
    assert report["volume_mm3"] > 0
    assert report["verification"]["verified_terminal_count"] == case["contacts"]
    assert report["bottom_slice"]["z_range_mm"] == [-0.05, 0.15]
    assert report["bottom_slice"]["pieces"]
    bbox = report["bbox_mm"]
    for key, expected in zip(("length", "width", "height"), case["bbox"], strict=True):
        assert bbox[key] == pytest.approx(expected, abs=0.05)
    assert bbox["zmin"] == pytest.approx(case["zmin"], abs=0.02)
    if family == "pin_header":
        body = next(solid for solid, role in zip(report["solids"], report["part_roles"])
                    if role["designator"] is None)["bbox_mm"]
        assert body["zmin"] == pytest.approx(0, abs=0.02)
        assert body["height"] == pytest.approx(2.5, abs=0.05)
    for contact in report["lead_contact_boxes_z0"]:
        assert contact["nominal_xy_error_mm"] <= 0.05
    mesh = json.loads(result.mesh_path.read_text(encoding="utf-8"))
    assert len(mesh["solids"]) == report["solid_count"]
    assert all(solid["triangles"] and solid["vertices_mm"] for solid in mesh["solids"])
    for preview in (result.preview_path, result.overlay_path):
        with Image.open(preview) as png:
            assert png.format == "PNG"
            assert png.width > 1000 and png.height > 800
            png.verify()


def test_pin_header_step_recess_marks_pin_one_without_changing_envelope(standards, tmp_path):
    source = WORKSPACE_ROOT / "components" / "connector" / "HDR_1X04_254" / "spec.yaml"
    path = _write_spec(tmp_path, yaml.safe_load(source.read_text(encoding="utf-8")))
    spec = load_spec(path, standards=standards)
    report = build_3d(path, standards=standards, models_dir=tmp_path / "models").metrics
    face, = report["cylindrical_faces"]
    solids = {role["designator"]: solid["bbox_mm"]
              for solid, role in zip(report["solids"], report["part_roles"], strict=True)}
    body, recess = solids.pop(None), face["bbox_mm"]
    x, y, _ = face["center_mm"]
    assert spec.package.polarity_mark_required and spec.package.pin1_quadrant == "left"
    assert body["xmin"] < recess["xmin"] < x < recess["xmax"] < solids["1"]["xmin"]
    assert recess["xmax"] < min(pin["xmin"] for pin in solids.values())
    assert y == pytest.approx((body["ymin"] + body["ymax"]) / 2, abs=1e-9)
    assert body["ymin"] < recess["ymin"] < recess["ymax"] < body["ymax"]
    assert body["zmin"] < recess["zmin"] < recess["zmax"] == pytest.approx(body["zmax"], abs=1e-9)
    assert abs(face["axis"][2]) == pytest.approx(1, abs=1e-9)
    for key, nominal in (("length", 10.16), ("width", 2.54), ("height", 2.50)):
        assert body[key] == pytest.approx(nominal, abs=1e-9)
    assert max(report["verification"]["envelope_errors_mm"].values()) <= 1e-9
    assert report["verification"]["verified_terminal_count"] == 4


@pytest.mark.parametrize(("quadrant", "vertical"), [("top_right", 1), ("bottom_right", -1), ("right", 0)])
def test_right_side_pin_one_geometry_and_audit(standards, tmp_path, quadrant, vertical):
    data = _spec_data("sot23")
    data["package"]["pin1_quadrant"] = quadrant
    data["package"]["pin1_reference"] = data["sources"][0]
    path = _write_spec(tmp_path, data)
    spec = load_spec(path, standards=standards)
    expected = resolve_footprint(spec, standards)
    bounds = expected.body_bounds
    pin = next(pad for pad in expected.pads if pad.designator == "1")
    assert pin.x_mm > 0 and (not vertical or vertical * pin.y_mm > 0)
    dot = expected.pin1_marker
    x, y = dot.center_mm
    assert x > bounds.xmax
    assert y == {1: bounds.ymax, -1: bounds.ymin, 0: 0}[vertical]

    keys = expected.assembly[4:]
    assert len(keys) == (1 if vertical else 2)
    for key in keys:
        assert key.start_mm[0] == bounds.xmax and 0 < key.end_mm[0] < bounds.xmax
        assert key.end_mm[1] == y
    if not vertical:
        assert keys[0].start_mm[1] == -keys[1].start_mm[1] < 0

    pads = [dict(pad.model_dump(), rotation_deg=0, tenting_top=not pad.solder_mask_enabled,
                 tenting_bottom=not pad.solder_mask_enabled, mask_mode=2,
                 solder_mask_exp_mm=pad.solder_mask_expansion_mm) for pad in expected.pads]
    tracks = [dict(layer=line.layer, width_mm=line.width_mm, x1_mm=line.start_mm[0], y1_mm=line.start_mm[1],
                   x2_mm=line.end_mm[0], y2_mm=line.end_mm[1]) for line in expected.silkscreen]
    arc = dict(layer=dot.layer, cx_mm=x, cy_mm=y, radius_mm=dot.diameter_mm / 4,
               start_deg=0, end_deg=360, width_mm=dot.diameter_mm / 2)
    footprint = dict(pads=pads, tracks=tracks, arcs=[arc], fills=[], other=[])
    ctx = SimpleNamespace(spec=spec, standards=standards, expected_fp=expected, footprint=footprint)
    assert origin(ctx).status == pin_one_mark(ctx).status == silk_gap(ctx).status == "PASS"
    assert silk_clearance(footprint)[0] >= standards.pcb.process.min_silkscreen_clearance_mm

    metrics = build_3d(path, standards=standards, models_dir=tmp_path / "models").metrics
    ctx.measurements = (metrics,)
    assert direction(ctx).status == "PASS"
    face = metrics["cylindrical_faces"][0]
    mx, my, mz = face["center_mm"]
    for wrong in ((-mx, my, mz), (mx, -my if vertical else bounds.ymax / 2, mz)):
        ctx.measurements = (metrics, dict(metrics, cylindrical_faces=[dict(face, center_mm=wrong)]))
        assert direction(ctx).status == "FAIL"

    arc.update(cx_mm=pin.x_mm, cy_mm=pin.y_mm)
    assert pin_one_mark(ctx).status == silk_gap(ctx).status == "FAIL"
    saved = next(pad for pad in pads if pad["designator"] == "1")
    saved["x_mm"] = -pin.x_mm
    ctx.expected_fp = replace(expected, pads=[p.model_copy(update={"x_mm": -p.x_mm}) if p is pin else p
                                             for p in expected.pads])
    assert origin(ctx).status == "FAIL"


def test_schema_constraints_and_density(standards, tmp_path):
    data = _spec_data("chip")
    data["package"]["dimensions"] = dict(data["package"]["dimensions"], body_length={"min": 1.7, "nom": 1.6, "max": 1.8})
    with pytest.raises(ValueError, match="min <= nom <= max"):
        ComponentSpec.model_validate(data)
    data["package"]["dimensions"]["body_length"] = {"min": 0.9, "nom": 1.0, "max": 1.1}
    footprint = resolve_footprint(load_spec(_write_spec(tmp_path, data)), standards)
    assert footprint.courtyard_excess_mm == 0.15
    sizes = []
    for density in ("A", "B", "C"):
        data["package"]["land_pattern"]["ipc_density"] = density
        sizes.append(resolve_footprint(ComponentSpec.model_validate(data), standards).pads[0].width_mm)
    assert sizes[0] > sizes[1] > sizes[2]
    data["symbol"]["pins"][0]["pin_length_mil"] = 175
    with pytest.raises(ValueError, match="multiple of the 100 mil grid"):
        ComponentSpec.model_validate(data)
    schema = json.loads(dump_spec_schema_json())
    assert schema["title"] == "ComponentSpec"
    assert "PinMappingException" in schema["$defs"]


def test_ipc_short_gull_wing_and_qfn_thermal_clearance(standards):
    short = _spec_data("sot23")
    short["package"]["dimensions"].update(_dims(lead_span_x=2.35, lead_length=0.4))
    ipc = resolve_footprint(ComponentSpec.model_validate(short), standards).ipc_calculations[0]
    assert ipc.heel_mm == 0.15
    warm = _spec_data("qfn")
    warm["package"]["dimensions"]["thermal_pad"].update(width=2, length=2)
    pcb = resolve_footprint(ComponentSpec.model_validate(warm), standards)
    ep = next(pad for pad in pcb.pads if pad.designator == "EP")
    first = pcb.pads[0]
    assert ep.bounds.xmin - first.bounds.xmax == pytest.approx(0.20)
    assert all(calculation.heel_mm < 0 and calculation.g_mm == pytest.approx(2.4)
               for calculation in pcb.ipc_calculations)


def test_ipc_dfn_thermal_clearance_preserves_nominal_exposed_pad(standards):
    spec_path = WORKSPACE_ROOT / "components/ic/3PEAK_TPA6582_DF4R/spec.yaml"
    footprint = resolve_footprint(load_spec(spec_path, standards=standards), standards)
    pads = {pad.designator: pad for pad in footprint.pads}
    ep = pads["9"]
    assert (ep.width_mm, ep.height_mm) == (0.9, 1.7)
    assert ep.bounds.xmin - pads["1"].bounds.xmax == pytest.approx(0.20)
    assert pads["8"].bounds.xmin - ep.bounds.xmax == pytest.approx(0.20)
    calculation, = footprint.ipc_calculations
    assert calculation.profile == "small_outline_no_lead"
    assert calculation.g_mm == pytest.approx(1.30)


def test_explicit_pads_and_paste(standards):
    data = _spec_data("chip")
    data["package"]["land_pattern"] = {
        "source": "datasheet_recommended", "source_page": 2,
        "pads": [
            {"designator": "01", "x_mm": -0.68, "y_mm": 0.05, "width_mm": 0.8, "height_mm": 0.7,
             "shape": "oval", "solder_mask_expansion_mm": 0.1,
             "paste_windows": [{"x_mm": -0.68, "y_mm": 0.05, "width_mm": 0.5, "height_mm": 0.5}]},
            {"designator": "2", "x_mm": 0.68, "y_mm": 0.0, "width_mm": 0.7, "height_mm": 0.7, "shape": "round"},
            {"designator": "M1", "x_mm": 0, "y_mm": 1.2, "width_mm": 0.6, "height_mm": 0.6,
             "shape": "round", "hole_mm": 0.6, "plated": False},
        ],
        "pin_mapping_exceptions": [{"kind": "mechanical", "designator": "M1", "reason": "Mechanical locator"}],
    }
    pcb = resolve_footprint(ComponentSpec.model_validate(data), standards)
    assert [p.designator for p in pcb.pads] == ["01", "2", "M1"]
    assert [p.layer for p in pcb.pads] == ["TopLayer", "TopLayer", "MultiLayer"]
    assert [p.paste_mask_enabled for p in pcb.pads] == [False, True, False]
    assert pcb.pads[0].solder_mask_expansion_mm == 0.1
    assert pcb.paste_windows[0].layer == "TopPaste"
    assert pcb.paste_windows[0].pad_designator == "01"
    assert not pcb.ipc_calculations
    del data["package"]["dimensions"]["lead_length"]
    assert len(resolve_footprint(ComponentSpec.model_validate(data), standards).pads) == 3


@pytest.mark.parametrize(("family", "base", "dimensions", "contacts"), [
    ("sot23", "sot23", {"pin_count": 3, **_dims(pitch=1.9)}, 3),
    ("sot23", "sot23", {"pin_count": 5}, 5),
    ("soic", "sot23", {"pin_count": 8, **_dims(body_length=3.9, body_width=4.9, body_height=1.7,
      lead_span_x=6, pitch=1.27, lead_length=0.55)}, 8),
    ("qfp", "sot23", {"pin_count": 20, "rows": 3, "cols": 7,
      **_dims(body_length=5, body_width=3.2, body_height=1.2, lead_span_x=7, lead_span_y=5.2,
              pitch=0.5, lead_width=0.22, lead_length=0.5)}, 20),
    ("dfn", "qfn", {"pin_count": 8, "thermal_pad": None,
      **_dims(body_length=2, body_width=2.5, body_height=0.7, lead_span_x=1.85)}, 8),
    ("pin_header", "pin_header", {"pin_count": 8, "rows": 2, "cols": 4, **_dims(body_width=5.08)}, 8),
])
def test_step_package_variants(family, base, dimensions, contacts, standards, tmp_path):
    data = _spec_data(base)
    package = data["package"]
    package.update(family=family, footprint_name=f"{family.upper()}_{contacts}", pin1_quadrant="bottom_left")
    package["dimensions"].update(dimensions)
    template = data["symbol"]["pins"][0]
    data["symbol"]["pins"] = [dict(template, designator=str(i), name=f"Pin {i}")
                             for i in range(1, contacts + 1)]
    path = _write_spec(tmp_path, data)
    resolved = resolve_footprint(load_spec(path), standards)
    assert len(resolved.pads) == contacts
    if family == "sot23" and contacts == 5:
        right_hand_row = [terminal.y_mm for terminal in resolved.terminals if terminal.side == "right"]
        assert right_hand_row == [0.95, -0.95]
    result = build_3d(path, standards=standards, models_dir=tmp_path / "models")
    assert result.metrics["solid_count"] == contacts + 1
    assert result.metrics["verification"]["verified_terminal_count"] == contacts
    assert result.metrics["is_valid"]


def test_custom_build_cli_and_external_step_reuse(tmp_path, monkeypatch, capsys):
    from tools.model3d import builder

    monkeypatch.setattr(builder, "WORKSPACE_ROOT", tmp_path)
    data = _spec_data("chip")
    package = data["package"]
    package.update(family="custom", footprint_name="CUSTOM_FIXTURE")
    package["dimensions"] = {"pin_count": 2, **_dims(body_length=2.0, body_width=1.0, body_height=0.60)}
    package["land_pattern"] = {
        "source": "datasheet_recommended", "source_page": 2,
        "pads": [{"designator": str(i), "x_mm": x, "y_mm": 0, "width_mm": 0.45, "height_mm": 0.45,
                  "shape": "round"} for i, x in enumerate((-0.7, 0.7), 1)],
    }
    package["model3d"] = {
        "rotation_deg": [0, 0, 90],
        "custom_primitives": [
            {"kind": "box", "size_mm": [1, 2, 0.5], "origin_mm": [-0.5, -1, 0.1]},
            *[{"kind": "cylinder", "designator": str(i), "radius_mm": 0.17, "height_mm": 0.2,
               "origin_mm": [0, y, 0]} for i, y in enumerate((0.7, -0.7), 1)],
        ],
    }
    path = _write_spec(tmp_path, data)
    assert main(["build-3d", str(path)]) == 0
    assert "PCB overlay:" in capsys.readouterr().out
    step = tmp_path / "library" / "3d_models" / "CUSTOM_FIXTURE.step"
    external_path = path.with_name("CUSTOM_FIXTURE.step")
    external_path.write_bytes(step.read_bytes())
    inspected = tmp_path / "standalone.json"
    mesh = tmp_path / "standalone-mesh.json"
    assert main(["inspect-step", str(step), "--output", str(inspected), "--mesh", str(mesh)]) == 0
    report = json.loads(inspected.read_text(encoding="utf-8"))
    assert report["solid_count"] == 3
    assert report["is_valid"] and mesh.is_file()
    assert report["bbox_mm"]["length"] == pytest.approx(2.0)
    assert inspect_step(step)["mesh"]["solids"]
    package["model3d"] = {"generator": "external_step", "offset_mm": [-1e-6, 0, 0]}
    result = build_3d(_write_spec(tmp_path, data))
    assert result.step_path.read_bytes() == external_path.read_bytes()
    assert result.metrics["bbox_mm"]["xmin"] == pytest.approx(-1.000001)
    assert result.metrics["step_placement"]["mode"] == "external_placement"


def test_pdf_scan_cli_and_high_dpi_render(tmp_path):
    pdf = tmp_path / "fixture.pdf"
    with pymupdf.open() as document:
        document.new_page(width=216, height=144).insert_text((20, 24), "Pin functions and pinout")
        document.new_page(width=216, height=144).insert_text((20, 24), "Mechanical package outline dimensions",
                                                           fontsize=10)
        document.new_page(width=216, height=144).insert_text((20, 24), "Recommended land pattern and footprint")
        document.new_page(width=216, height=144)
        document.save(pdf)
    summary_json = tmp_path / "summary.json"
    pages = tmp_path / "rendered"
    assert main(["pdf-scan", str(pdf), "--output", str(summary_json), "--render-page", "2",
                 "--render-dir", str(pages), "--dpi", "360"]) == 0
    summary = json.loads(summary_json.read_text(encoding="utf-8"))
    assert summary["source_pages"]["pin"] == [1]
    assert summary["source_pages"]["outline"] == [2]
    assert summary["source_pages"]["land pattern"] == [3]
    assert summary["pages_without_text"] == [4]
    assert summary["matches"][1]["excerpts"] == ["Mechanical package outline dimensions"]
    assert scan_pdf(pdf)["page_count"] == 4
    with Image.open(pages / "page-0002.png") as image:
        assert image.size == (1080, 720)
    with pytest.raises(ValueError, match="source page"):
        render_page(pdf, 0, pages / "invalid.png")


def test_failed_step_publication_restores_evidence(tmp_path, monkeypatch):
    from tools.model3d.builder import _publish

    old_step = tmp_path / "model.step"
    old_step.write_text("old step", encoding="utf-8")
    old_evidence = tmp_path / "evidence.json"
    old_evidence.write_text("old evidence", encoding="utf-8")
    new_step = tmp_path / "staged.step"
    new_step.write_text("new step", encoding="utf-8")
    new_evidence = tmp_path / "staged.json"
    new_evidence.write_text("new evidence", encoding="utf-8")
    original_replace = type(new_step).replace

    def replace(self, target):
        if self == new_step:
            raise PermissionError("cannot replace STEP")
        return original_replace(self, target)

    monkeypatch.setattr(type(new_step), "replace", replace)
    lock = tmp_path / ".publish"
    with pytest.raises(PermissionError, match="cannot replace STEP"):
        _publish([(new_evidence, old_evidence), (new_step, old_step)], lock)
    assert old_step.read_text(encoding="utf-8") == "old step"
    assert old_evidence.read_text(encoding="utf-8") == "old evidence"
    assert not lock.exists()
