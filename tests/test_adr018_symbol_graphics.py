"""Verify native schematic templates, build jobs, and saved-record audits."""

from copy import deepcopy
from dataclasses import fields
from pathlib import Path
import struct
from types import SimpleNamespace
from typing import get_args

import pytest
from pydantic import ValidationError

from test_phase1_spec_and_3d import _spec_data
from tools.ad_builder import runner
from tools.ad_builder.job import (
    SCH_GRAPHIC_REPORT_KEYS, parse_build_job, parse_sch_batch_job, serialize_build_job, serialize_sch_batch_job,
)
from tools.auditor.component_rules import SPEC_AND_SYMBOL_CHECKS, _symbol_body_bounds
from tools.auditor.schlib_parser import _symbol, normalize_symbol
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.spec import ComponentSpec, load_spec
from tools.spec.geometry import (
    GRAPHIC_FILL_COLOR_BGR, GRAPHIC_LINE_COLOR_BGR, SymbolArc, SymbolEllipse, SymbolLine, SymbolPolygon,
    resolve_footprint, resolve_symbol,
)
from tools.spec.schema import GraphicTemplate, Symbol
from tools.spec.symbol_graphics import arc_bounds


# Counts are in line, arc, ellipse, polygon order.
TEMPLATES = {
    "inductor": ((0, 4, 0, 0), (-100, 0, 100, 25)),
    "ferrite_bead": ((3, 0, 0, 1), (-100, -35, 100, 35)),
    "capacitor": ((4, 0, 0, 0), (-100, -60, 100, 60)),
    "capacitor_polarized": ((5, 1, 0, 0), (-100, -60, 100, 60)),
    "resistor": ((2, 0, 0, 1), (-100, -25, 100, 25)),
    "resistor_ntc": ((4, 0, 0, 1), (-100, -55, 100, 55)),
    "fuse": ((1, 0, 0, 1), (-100, -30, 100, 30)),
    "fuse_ptc": ((3, 0, 0, 1), (-100, -55, 100, 55)),
    "crystal_2p": ((4, 0, 0, 1), (-100, -50, 100, 50)),
    "crystal_4p": ((7, 0, 0, 1), (-100, -100, 100, 50)),
    "diode": ((3, 0, 0, 1), (-100, -55, 100, 55)),
    "diode_schottky": ((7, 0, 0, 1), (-100, -55, 100, 55)),
    "diode_schottky_series": ((15, 0, 1, 2), (-200, -100, 200, 55)),
    "diode_zener": ((5, 0, 0, 1), (-100, -72, 100, 72)),
    "tvs_uni": ((5, 0, 0, 1), (-100, -75, 100, 75)),
    "tvs_bi": ((5, 0, 0, 2), (-100, -70, 100, 70)),
    "diode_led": ((5, 0, 0, 3), (-100, -55, 100, 95)),
    "tvs_uni_3p": ((6, 0, 1, 1), (-108, -100, 100, 100)),
    "tvs_dual_ca": ((9, 0, 1, 2), (-100, -100, 100, 75)),
    "bjt_npn": ((6, 0, 1, 1), (-100, -100, 100, 100)),
    "bjt_pnp": ((6, 0, 1, 1), (-100, -100, 100, 100)),
    "mosfet_n": ((16, 0, 3, 2), (-100, -100, 100, 100)),
    "mosfet_p": ((16, 0, 3, 2), (-100, -100, 100, 100)),
    "switch_spst_2p": ((3, 0, 2, 0), (-100, -12, 100, 48)),
    "switch_tact_4p": ((7, 0, 4, 0), (-108, -100, 108, 100)),
    "switch_dip_2p": ((6, 0, 4, 1), (-100, -150, 100, 150)),
    "switch_dip_4p": ((12, 0, 8, 1), (-100, -150, 100, 250)),
    "switch_dpdt_6p": ((13, 0, 6, 1), (-100, -250, 100, 250)),
}

# Listed in Spec order as (name, side, body x, body y).
ANCHORS = {
    "crystal_4p": [("X1", "left", -100, 0), ("GND", "bottom", -100, -100),
                   ("X2", "right", 100, 0), ("GND", "bottom", 100, -100)],
    "diode_schottky_series": [("A1", "left", -200, 0), ("K2", "right", 200, 0),
                             ("MID", "bottom", 0, -100)],
    "tvs_uni_3p": [("K1", "left", -100, 100), ("A", "right", 100, 0), ("K2", "left", -100, -100)],
    "tvs_dual_ca": [("K1", "left", -100, 0), ("A", "bottom", 0, -100), ("K2", "right", 100, 0)],
    "bjt_npn": [("B", "left", -100, 0), ("C", "top", 0, 100), ("E", "bottom", 0, -100)],
    "bjt_pnp": [("B", "left", -100, 0), ("E", "top", 0, 100), ("C", "bottom", 0, -100)],
    "mosfet_n": [("G", "left", -100, 0), ("D", "top", 0, 100), ("S", "bottom", 0, -100)],
    "mosfet_p": [("G", "left", -100, 0), ("S", "top", 0, 100), ("D", "bottom", 0, -100)],
    "switch_dpdt_6p": [("COM_A", "left", -100, 200), ("COM_B", "left", -100, -100),
                      ("NC_A", "right", 100, 200), ("NO_A", "right", 100, 100),
                      ("NC_B", "right", 100, -100), ("NO_B", "right", 100, -200)],
}
for _kind, _ys in (("switch_tact_4p", (100, -100)), ("switch_dip_2p", (100, -100)),
                   ("switch_dip_4p", (200, 100, 0, -100))):
    ANCHORS[_kind] = [(f"{side}{i}", side, x, y)
                      for side, x in (("left", -100), ("right", 100)) for i, y in enumerate(_ys)]

PRIMITIVES = (SymbolLine, SymbolArc, SymbolEllipse, SymbolPolygon)
RECORDS = ("lines", "arcs", "ellipses", "polygons")
DIRECTIONS = {"left": (2, -1, 0), "right": (0, 1, 0), "top": (1, 0, 1), "bottom": (3, 0, -1)}


@pytest.fixture(scope="module")
def standards():
    return load_design_standards()


def _pins(anchors, **kwargs):
    return [dict(designator=str(i), name=name, side=side, electrical_type="passive",
                 group=side, source_page=1) | kwargs for i, (name, side, _, _) in enumerate(anchors, 1)]


def _sample(template, standards, *, pins=None, **changes):
    base = ComponentSpec.model_validate(_spec_data("chip"), context={"standards": standards})
    anchors = ANCHORS.get(template, [("A", "left", -100, 0), ("K", "right", 100, 0)])
    data = base.symbol.model_dump() | {"graphic_template": template, "pins": _pins(anchors) if pins is None else pins}
    spec = base.model_copy(update={"symbol": Symbol.model_validate(data | changes)})
    return spec, resolve_symbol(spec, standards)


def _coord_fields(key, value):
    integral = int(value / 10)
    fraction = round((value - integral * 10) * 10000)
    return {name: digits for name, digits in ((key, integral), (key + "_FRAC", fraction)) if digits}


def _point_fields(x, y, x_field="LOCATION.X", y_field="LOCATION.Y"):
    return _coord_fields(x_field, x) | _coord_fields(y_field, y)


def _graphic_fields(item):
    common = {"OWNERPARTID": item.part_id, "LINEWIDTH": item.line_width, "COLOR": item.color_bgr}
    if isinstance(item, (SymbolEllipse, SymbolPolygon)):
        common.update(ISSOLID="T" if item.is_solid else "F", AREACOLOR=item.area_color_bgr)
    match item:
        case SymbolLine(_, x1, y1, x2, y2):
            return common | {"RECORD": 13} | _point_fields(x1, y1) | _point_fields(x2, y2, "CORNER.X", "CORNER.Y")
        case SymbolArc(_, x, y, radius, start, end):
            angles = {key: angle for key, angle in (("STARTANGLE", start), ("ENDANGLE", end)) if angle}
            return common | {"RECORD": 12} | _point_fields(x, y) | _coord_fields("RADIUS", radius) | angles
        case SymbolEllipse(_, x, y, rx, ry):
            return (common | {"RECORD": 8} | _point_fields(x, y) | _coord_fields("RADIUS", rx)
                    | _coord_fields("SECONDARYRADIUS", ry))
        case SymbolPolygon(_, points):
            polygon = common | {"RECORD": 7, "LOCATIONCOUNT": len(points)}
            for i, (x, y) in enumerate(points, 1):
                polygon.update(_point_fields(x, y, f"X{i}", f"Y{i}"))
            return polygon


def _stream(records):
    chunks = []
    for record in records:
        data = ("".join(f"|{key}={value}" for key, value in record.items()) + "\0").encode("utf-8")
        chunks.append(struct.pack("<I", len(data)) + data)
    return b"".join(chunks)


def _parse(records):
    component = {"RECORD": 1, "LIBREFERENCE": "Test", "COMPONENTDESCRIPTION": "Geometry test fixture", "PARTCOUNT": 2}
    return _symbol(_stream([component, *records]), {}, {1: ("Arial", 10)}) | {"font_styles": {}}


def _saved_symbol(symbol, standards):
    parameters = []
    for name, value in symbol.parameters.items():
        if name == "Description":
            continue
        param = {"RECORD": 34 if name == "Designator" else 41, "NAME": name, "TEXT": value}
        if name in standards.schematic.visible_parameters:
            param.update(_point_fields(*symbol.parameter_locations_mil[name]))
        else:
            param["ISHIDDEN"] = "T"
        parameters.append(param)
    pins = [
        {"RECORD": 2, "OWNERPARTID": pin.part_id, "NAME": pin.name, "DESIGNATOR": pin.designator,
         "ELECTRICAL": 4, "PINCONGLOMERATE": DIRECTIONS[pin.side][0] | (4 if pin.hidden else 0)
         | (8 if symbol.show_pin_names else 0) | 16}
        | _point_fields(pin.body_x_mil, pin.body_y_mil) | _coord_fields("PINLENGTH", pin.pin_length_mil)
        for pin in symbol.pins
    ]
    return _parse([*parameters, *pins, *map(_graphic_fields, symbol.graphics)])


def _payload(spec, symbol, standards, path):
    # Only the schematic is under test. The existing chip fixture supplies the PCB artwork.
    chip = ComponentSpec.model_validate(_spec_data("chip"), context={"standards": standards})
    return serialize_build_job(
        spec, symbol, resolve_footprint(chip, standards), path / "placeholder.step", standards=standards,
        schlib_path=path / "Test.SchLib", pcblib_path=path / "Test.PcbLib", result_path=path / "result.txt",
    )


def test_schema_template_enum_defaults_and_invalid_name(standards):
    assert set(get_args(GraphicTemplate)) == TEMPLATES.keys()
    data = _spec_data("chip")["symbol"]
    symbol = Symbol.model_validate(data)
    assert symbol.graphic_template is None and symbol.show_pin_names is None
    with pytest.raises(ValidationError, match="graphic_template"):
        Symbol.model_validate(data | {"graphic_template": "resistor_iec"})
    with pytest.raises(ValidationError, match="show_pin_names"):
        Symbol.model_validate(data | {"show_pin_names": "maybe"})
    assert _sample("resistor", standards, show_pin_names=True)[1].show_pin_names is True
    assert _sample(None, standards, show_pin_names=False)[1].show_pin_names is False


def test_series_schottky_topology_and_polarity(standards):
    _, symbol = _sample("diode_schottky_series", standards)
    triangles = [g.points_mil for g in symbol.graphics if isinstance(g, SymbolPolygon)]
    assert triangles == [((-155, -55), (-155, 55), (-45, 0)), ((45, -55), (45, 55), (155, 0))]
    connections = {(g.x1_mil, g.y1_mil, g.x2_mil, g.y2_mil)
                   for g in symbol.graphics if isinstance(g, SymbolLine)}
    assert {(-45, 0, 0, 0), (0, 0, 45, 0), (0, 0, 0, -100)} <= connections
    pins = _pins(ANCHORS["diode_schottky_series"])
    pins[0]["name"], pins[1]["name"] = pins[1]["name"], pins[0]["name"]
    with pytest.raises(ValueError, match="expected anode on the left"):
        _sample("diode_schottky_series", standards, pins=pins)


@pytest.mark.parametrize("template", TEMPLATES)
def test_templates_round_trip_grid_bounds_and_r2(template, standards, tmp_path):
    spec, symbol = _sample(template, standards)
    counts, bounds = TEMPLATES[template]
    left, bottom, right, top = bounds
    assert symbol.graphic_template == template and symbol.show_pin_names is False
    assert (symbol.body_width_mil, symbol.body_height_mil) == (right - left, top - bottom)
    assert (symbol.parts[0].body_width_mil, symbol.parts[0].body_height_mil) == (right - left, top - bottom)
    assert tuple(sum(isinstance(item, cls) for item in symbol.graphics) for cls in PRIMITIVES) == counts
    for item in symbol.graphics:
        assert item.part_id == 1 and item.color_bgr == GRAPHIC_LINE_COLOR_BGR
        if isinstance(item, SymbolPolygon):
            assert all(type(n) is int for point in item.points_mil for n in point)
        assert all(type(getattr(item, attr.name)) is int for attr in fields(item)
                   if attr.name.endswith(("_mil", "_deg")) and attr.name != "points_mil")
    anchors = ANCHORS.get(template, [("A", "left", -100, 0), ("K", "right", 100, 0)])
    by_designator = {pin.designator: pin for pin in symbol.pins}
    for i, (name, side, x, y) in enumerate(anchors, 1):
        pin = by_designator[str(i)]
        _, dx, dy = DIRECTIONS[side]
        assert (pin.name, pin.side, pin.group, pin.electrical_type, pin.hidden) == (name, side, side, "passive", False)
        assert (pin.body_x_mil, pin.body_y_mil, pin.x_mil, pin.y_mil) == (x, y, x + 100 * dx, y + 100 * dy)
        assert pin.pin_length_mil == 100
    assert len({(p.x_mil, p.y_mil) for p in symbol.pins}) == len(symbol.pins)
    assert len({(p.body_x_mil, p.body_y_mil, p.side) for p in symbol.pins}) == len(symbol.pins)
    top_ref = max([top, *(p.y_mil for p in symbol.pins if p.side == "top")])
    bottom_ends = [p.y_mil for p in symbol.pins if p.side == "bottom"]
    designator_y, comment_y = (238, 98) if template == "inductor" else (top_ref + 200, top_ref + 60)
    assert symbol.parameter_locations_mil == {
        "Designator": (left, designator_y), "Comment": (left, comment_y),
        "规格型号": (left, min(bottom_ends) - 160 if bottom_ends else bottom - 180),
    }
    saved = _saved_symbol(symbol, standards)
    assert _symbol_body_bounds(saved) == bounds
    ctx = SimpleNamespace(spec=spec, expected_symbol=symbol, symbol=saved, standards=standards)
    for i in (1, 3, 4, 5, 6, 7):
        outcome = SPEC_AND_SYMBOL_CHECKS[f"R2-SCH-{i:03}"](ctx)
        assert outcome.status == "PASS", outcome.detail

    payload = _payload(spec, symbol, standards, tmp_path)
    job = parse_build_job(payload)
    assert job.to_text() == payload
    assert tuple(len(job.fields_for(key)) for key in SCH_GRAPHIC_REPORT_KEYS) == counts
    assert [(pin[0], pin[1], pin[4], pin[8:]) for pin in job.fields_for("SCH_PIN")] == [
        (p.designator, p.name, 100, (1, False)) for p in symbol.pins
    ]


@pytest.mark.parametrize(("start", "end", "bounds"), [
    (0, 180, (-10, 0, 10, 10)),
    (300, 60, (5, -8.660254, 10, 8.660254)),
    (135, 315, (-10, -10, 7.071068, 7.071068)),
    (0, 360, (-10, -10, 10, 10)),
])
def test_arc_bounds_crossed_cardinal_angles(start, end, bounds):
    assert arc_bounds(0, 0, 10, start, end) == pytest.approx(bounds, abs=1e-6)


@pytest.mark.parametrize(("template", "left", "right", "cathode"), [
    ("diode", "Cathode", "A", -55),
    ("diode_zener", "Anode", "K", 55),
    ("diode_schottky", "-", "+", -55),
    ("tvs_uni", "Anode", "Unknown", 55),
    ("diode_led", "Unknown", "CAT", 55),
])
def test_diode_orientation(template, left, right, cathode, standards):
    pins = _pins([(left, "left", -100, 0), (right, "right", 100, 0)])
    _, symbol = _sample(template, standards, pins=pins)
    triangle = next(item for item in symbol.graphics if isinstance(item, SymbolPolygon))
    assert triangle.points_mil == ((-cathode, -55), (-cathode, 55), (cathode, 0))
    assert triangle.area_color_bgr == GRAPHIC_FILL_COLOR_BGR
    assert SymbolLine(1, cathode, -55, cathode, 55, 1) in symbol.graphics


@pytest.mark.parametrize("names", [("1", "2"), ("K", "Cathode"), ("A", "Anode")])
def test_diode_rejects_ambiguous_polarity(names, standards):
    pins = _pins([(names[0], "left", -100, 0), (names[1], "right", 100, 0)])
    with pytest.raises(ValueError, match="unambiguous"):
        _sample("diode", standards, pins=pins)


def test_polarized_capacitor_and_three_pin_tvs_mirror(standards):
    _, cap = _sample("capacitor_polarized", standards,
                     pins=_pins([("-", "left", -100, 0), ("POS", "right", 100, 0)]))
    assert SymbolLine(1, 20, -60, 20, 60, 1) in cap.graphics
    assert SymbolArc(1, -70, 0, 55, 300, 60, 1) in cap.graphics
    pins = _pins([(name, "right" if side == "left" else "left", -x, y)
                  for name, side, x, y in ANCHORS["tvs_uni_3p"]])
    _, tvs = _sample("tvs_uni_3p", standards, pins=pins)
    assert SymbolLine(1, 100, -100, 100, 100) in tvs.graphics
    assert SymbolEllipse(1, 100, 0, 8, 8, line_width=0, area_color_bgr=GRAPHIC_LINE_COLOR_BGR, is_solid=True) in tvs.graphics


def test_fet_repeated_terminals_grouping_and_multipart(standards, tmp_path):
    pins = _pins([(name + "1", side, x, y) for name, side, x, y in ANCHORS["mosfet_n"]])
    pins.extend([
        pins[-1] | {"name": "Source1", "designator": "4", "group": "parallel"},
        pins[-1] | {"name": "S1", "designator": "5", "hidden": True, "pin_length_mil": 200},
    ])
    pins.extend(pin | {"part_id": 2, "name": pin["name"][0] + "2"} for pin in pins[:3])
    pins[2]["pin_length_mil"] = 200
    spec, symbol = _sample("mosfet_n", standards, pins=pins, part_count=2, part_names={2: "Channel B"})
    assert [part.name for part in symbol.parts] == ["Part 1", "Channel B"]
    assert symbol.body_width_mil == 200 and symbol.parts[1].body_width_mil == 200
    assert [(p.designator, p.body_x_mil) for p in symbol.pins if p.part_id == 1 and p.side == "bottom"] == [
        ("3", -100), ("5", 0), ("4", 100),
    ]
    assert SymbolLine(1, -100, -100, 100, -100) in symbol.graphics
    assert SymbolEllipse(1, 0, -100, 6, 6, line_width=0, area_color_bgr=GRAPHIC_LINE_COLOR_BGR, is_solid=True) in symbol.graphics
    assert SymbolPolygon(2, ((34, -18), (66, -18), (50, 18))) in symbol.graphics
    job = parse_build_job(_payload(spec, symbol, standards, tmp_path))
    assert [part[0] for part in job.fields_for("SCH_PART")] == [1, 2]
    assert {line[0] for line in job.fields_for("SCH_LINE")} == {1, 2}
    assert {p[8:] for p in job.fields_for("SCH_PIN")} == {(1, False), (2, False)}
    ctx = SimpleNamespace(spec=spec, standards=standards, expected_symbol=symbol,
                          symbol=_saved_symbol(symbol, standards))
    for rule in (4, 5, 6, 7):
        assert SPEC_AND_SYMBOL_CHECKS[f"R2-SCH-{rule:03}"](ctx).status == "PASS"
    changed = next(p for p in ctx.symbol["pins"] if p["designator"] == "5")
    assert changed["is_hidden"] and changed["length_mil"] == 200
    changed["length_mil"] = 100
    assert SPEC_AND_SYMBOL_CHECKS["R2-SCH-004"](ctx).status == "FAIL"


def test_pmos_reversed_vertical_pins_flip_diode_and_source_tie(standards):
    _, symbol = _sample("mosfet_p", standards, pins=_pins(ANCHORS["mosfet_n"]))
    assert SymbolPolygon(1, ((34, 18), (66, 18), (50, -18))) in symbol.graphics
    assert SymbolLine(1, 0, 0, 0, -42) in symbol.graphics
    assert SymbolPolygon(1, ((-4, 0), (-24, -8), (-24, 8)), line_width=0, area_color_bgr=GRAPHIC_LINE_COLOR_BGR) in symbol.graphics


@pytest.mark.parametrize(("template", "emitter_side"), [
    ("bjt_npn", "top"), ("bjt_npn", "bottom"), ("bjt_pnp", "top"), ("bjt_pnp", "bottom"),
])
def test_bjt_arrow_follows_emitter_side_and_polarity(template, emitter_side, standards):
    pins = _pins(ANCHORS[template])
    for pin in pins:
        if pin["side"] != "left":
            pin["name"] = "Emitter" if pin["side"] == emitter_side else "Collector"
    _, symbol = _sample(template, standards, pins=pins)
    arrow = next(item for item in symbol.graphics if isinstance(item, SymbolPolygon))
    assert arrow.area_color_bgr == GRAPHIC_LINE_COLOR_BGR
    tip, *base = arrow.points_mil
    sign = 1 if emitter_side == "top" else -1
    assert all(sign * y > 0 for _, y in arrow.points_mil)
    assert all((tip[0] > x) == (template == "bjt_npn") for x, _ in base)


def test_even_fet_bus_and_vertical_tactile_groups(standards):
    pins = _pins([*ANCHORS["mosfet_n"], ("Source", "bottom", -100, -100)])
    _, fet = _sample("mosfet_n", standards, pins=pins)
    assert [p.body_x_mil for p in fet.pins if p.side == "bottom"] == [-100, 0]
    assert SymbolLine(1, -100, -100, 0, -100) in fet.graphics
    _, tact = _sample("switch_tact_4p", standards)
    assert SymbolLine(1, -100, -100, -100, 100) in tact.graphics
    pins = _pins(ANCHORS["switch_tact_4p"])
    for pin, group in zip(pins, ("pair 1", "pair 2", "pair 1", "pair 2"), strict=True):
        pin["group"] = group
    _, tact = _sample("switch_tact_4p", standards, pins=pins)
    assert SymbolLine(1, -100, 100, 100, 100) in tact.graphics
    _, tact = _sample("switch_tact_4p", standards, pins=[p | {"group": ""} for p in pins])
    assert SymbolLine(1, -100, 100, 100, 100) in tact.graphics


def test_fixed_order_invalid_groups_and_pin_grid(standards):
    pins = _pins(ANCHORS["switch_dip_4p"])
    pins[1]["group"] = "interleaved"
    with pytest.raises(ValueError, match="groups must be contiguous"):
        _sample("switch_dip_4p", standards, pins=pins)
    pins = _pins([("A", "left", -100, 0), ("K", "right", 100, 0)])
    pins[0]["pin_length_mil"] = 110
    with pytest.raises(ValueError, match="schematic grid"):
        _sample("resistor", standards, pins=pins)


def test_pin_job_field_variants_and_exact_native_records(standards, tmp_path):
    spec, symbol = _sample("diode", standards, show_pin_names=True)
    job = parse_build_job(_payload(spec, symbol, standards, tmp_path))
    assert {len(p) for p in job.fields_for("SCH_PIN")} == {8}
    assert job.fields_for("SCH_POLY") == ((1, 1, 8388608, 11599871, True, "-55,-55;-55,55;55,0"),)
    assert (1, 55, -55, 55, 55, 1, 8388608) in job.fields_for("SCH_LINE")
    spec, symbol = _sample("inductor", standards)
    job = parse_build_job(_payload(spec, symbol, standards, tmp_path))
    assert job.fields_for("SCH_ARC")[0] == (1, -75, 0, 25, 0, 180, 1, 8388608)
    spec, symbol = _sample("switch_spst_2p", standards)
    job = parse_build_job(_payload(spec, symbol, standards, tmp_path))
    assert job.fields_for("SCH_ELLIPSE")[0] == (1, -55, 0, 12, 12, 1, 8388608, 11599871, True)
    pins = _pins(ANCHORS["mosfet_n"])
    spec, symbol = _sample("mosfet_n", standards, pins=pins + [p | {"part_id": 2} for p in pins],
                           part_count=2, show_pin_names=True)
    job = parse_build_job(_payload(spec, symbol, standards, tmp_path))
    assert {len(p) for p in job.fields_for("SCH_PIN")} == {9}


@pytest.mark.parametrize("record", [
    "SCH_LINE|0|0|0|10|10|1|8388608",
    "SCH_ARC|2|0|0|10|0|90|1|8388608",
    "SCH_ELLIPSE|-1|0|0|10|10|1|8388608|11599871|1",
    "SCH_POLY|2|1|8388608|11599871|1|0,0;1,1;2,0",
    "SCH_POLY|1|1|8388608|11599871|1|0,0;1,1",
    "SCH_POLY|1|1|8388608|11599871|1|0,0;1,1.5;2,0",
    "SCH_POLY|1|1|8388608|11599871|1|0,0;1,1;2,0;",
    "SCH_PIN|3|Full name|0|0|100|0|passive|0|2|0",
    "SCH_PIN|3|Full name|0|0|100|0|passive|0|1|2",
])
def test_malformed_graphic_job_records(record, standards, tmp_path):
    spec, symbol = _sample("diode", standards)
    with pytest.raises(ValueError, match="SCH_(LINE|ARC|ELLIPSE|POLY|PIN)"):
        parse_build_job(_payload(spec, symbol, standards, tmp_path) + record + "\n")


def test_runner_checks_saved_counts_including_zeroes(standards, tmp_path, monkeypatch):
    spec, symbol = _sample("capacitor_polarized", standards)
    payload = _payload(spec, symbol, standards, tmp_path)
    job = parse_build_job(payload)
    report = {
        "PART_ID": spec.part_id, "SCH_COMPONENT": symbol.name, "PCB_COMPONENT": spec.package.footprint_name,
        **{key: str(len(job.fields_for(job_key))) for job_key, key in SCH_GRAPHIC_REPORT_KEYS.items()},
        **{key: str(len(job.fields_for(record))) for key, record in (
            ("SCH_PINS", "SCH_PIN"), ("SCH_PARAMS", "SCH_PARAM"), ("PCB_PADS", "PCB_PAD"),
            ("PCB_TRACKS", "PCB_TRACK"), ("PCB_ARCS", "PCB_ARC"), ("PCB_FILLS", "PCB_FILL"),
            ("PCB_STEP_BODIES", "PCB_3D_STEP"),
        )},
    }
    library = tmp_path / "test.lib"
    library.touch()
    monkeypatch.setattr(runner.olefile, "isOleFile", lambda path: True)
    result = SimpleNamespace(schlib_path=library, pcblib_path=library)
    runner._check_outputs(result, payload, report)
    for key in SCH_GRAPHIC_REPORT_KEYS.values():
        with pytest.raises(runner.BuildError, match=key):
            runner._check_outputs(result, payload, report | {key: "99"})
        with pytest.raises(runner.BuildError, match=key):
            runner._check_outputs(result, payload, {name: count for name, count in report.items() if name != key})


def test_parser_fractions_default_arc_angles_and_binary_pin_name():
    saved = _parse([
        {"RECORD": 13, "OWNERPARTID": 2, "LOCATION.X": -1, "LOCATION.X_FRAC": -23456,
         "CORNER.Y_FRAC": 76543, "LINEWIDTH": 2, "COLOR": 8388608},
        {"RECORD": 12, "RADIUS": 2, "RADIUS_FRAC": 50000},
        {"RECORD": 8, "RADIUS_FRAC": 70000, "SECONDARYRADIUS_FRAC": 80000, "ISSOLID": "T",
         "COLOR": 8388608, "AREACOLOR": 8388608},
        {"RECORD": 7, "LOCATIONCOUNT": 3, "X1": -1, "X1_FRAC": -50000, "Y2_FRAC": 50000,
         "X3": 2, "Y3": -3, "ISSOLID": "T", "AREACOLOR": 11599871},
    ])
    assert saved["lines"] == [dict(owner_part_id=2, x1_mil=pytest.approx(-12.3456), y1_mil=0, x2_mil=0, y2_mil=7.6543,
                                  line_width=2, color=8388608)]
    assert saved["arcs"] == [dict(owner_part_id=1, cx_mil=0, cy_mil=0, radius_mil=25,
                                 start_deg=0, end_deg=0, line_width=0, color=0)]
    assert saved["ellipses"][0] == dict(owner_part_id=1, cx_mil=0, cy_mil=0, rx_mil=7, ry_mil=8,
                                        line_width=0, color=8388608, area_color=8388608, is_solid=True)
    assert saved["polygons"][0] == dict(owner_part_id=1, points_mil=((-15, 0), (0, 5), (20, -30)),
                                        line_width=0, color=0, area_color=11599871, is_solid=True)
    component = _stream([{"RECORD": 1, "LIBREFERENCE": "BinaryPin"}])
    pin = (struct.pack("<iBh", 2, 0, 1) + bytes(5) + bytes((0, 0, 4, 18))
           + struct.pack("<hhhi", 10, -10, 0, 0) + b"\x07Cathode\x01K")
    data = component + struct.pack("<I", len(pin) | 0x01000000) + pin
    pin, = _symbol(data, {}, {})["pins"]
    assert (pin["name"], pin["designator"], pin["show_name"], pin["show_designator"]) == ("Cathode", "K", False, True)


@pytest.mark.parametrize(("rule", "mutation"), [
    (1, lambda s: next(p for p in s["parameter_records"] if p["NAME"] == "规格型号").update({"LOCATION.X": 0})),
    (4, lambda s: s["pins"][0].update(length_mil=200)),
    (5, lambda s: s["pins"][0].update(show_name=True)),
    (5, lambda s: s["pins"][0].update(show_designator=False)),
    (7, lambda s: s["polygons"][0].update(area_color=128)),
    (7, lambda s: s["polygons"][0].update(is_solid=False)),
    (7, lambda s: s["lines"][0].update(owner_part_id=2)),
    (7, lambda s: s["lines"][0].update(line_width=3)),
    (7, lambda s: s["lines"][0].update(color=128)),
    (7, lambda s: s["lines"][0].update(x1_mil=-999)),
    (7, lambda s: s["lines"].append(s["lines"][0])),
    (7, lambda s: s["lines"].__setitem__(0, s["lines"][1])),
    (7, lambda s: s["rectangles"].append({"owner_part_id": 1})),
])
def test_r2_rejects_saved_graphic_and_label_mutations(rule, mutation, standards):
    spec, symbol = _sample("diode", standards)
    saved = _saved_symbol(symbol, standards)
    mutation(saved)
    ctx = SimpleNamespace(spec=spec, symbol=saved, expected_symbol=symbol, standards=standards)
    assert SPEC_AND_SYMBOL_CHECKS[f"R2-SCH-{rule:03}"](ctx).status == "FAIL"


def test_r2_graphic_equivalence_and_tolerances(standards):
    spec, symbol = _sample("diode_led", standards)
    saved = _saved_symbol(symbol, standards)
    ctx = SimpleNamespace(spec=spec, symbol=saved, expected_symbol=symbol, standards=standards)
    rule = SPEC_AND_SYMBOL_CHECKS["R2-SCH-007"]
    line = saved["lines"][0]
    line["x1_mil"], line["x2_mil"] = line["x2_mil"], line["x1_mil"] + 0.05
    line["y1_mil"], line["y2_mil"] = line["y2_mil"], line["y1_mil"]
    polygon = saved["polygons"][0]
    a, b, c = polygon["points_mil"]
    polygon["points_mil"] = b, a, c
    saved["lines"].reverse()
    saved["polygons"].reverse()
    assert rule(ctx).status == "PASS"
    line["x2_mil"] += 0.001
    assert rule(ctx).status == "FAIL"
    spec, symbol = _sample("inductor", standards)
    ctx.symbol, ctx.expected_symbol = _saved_symbol(symbol, standards), symbol
    arc = ctx.symbol["arcs"][0]
    arc["start_deg"], arc["end_deg"] = 359.9, -180.0
    assert rule(ctx).status == "PASS"
    arc["start_deg"] -= 0.001
    assert rule(ctx).status == "FAIL"
    spec, symbol = _sample("switch_spst_2p", standards)
    ctx.symbol, ctx.expected_symbol = _saved_symbol(symbol, standards), symbol
    ctx.symbol["ellipses"][0]["ry_mil"] += 0.051
    assert rule(ctx).status == "FAIL"


def test_r6_normalizes_artwork_indices_and_preserves_primitive_edits():
    records = [
        {"RECORD": 6, "LOCATIONCOUNT": 2, "INDEXINSHEET": 1},
        _graphic_fields(SymbolLine(1, 0, 0, 20, 10)),
        _graphic_fields(SymbolArc(1, 0, 0, 25, 0, 180)),
        _graphic_fields(SymbolEllipse(1, 0, 0, 45, 45)),
        _graphic_fields(SymbolPolygon(1, ((-15, 0), (0, 5), (20, -30)))),
    ]
    original = normalize_symbol(_parse(records))
    assert original == normalize_symbol(_parse([r | {"INDEXINSHEET": i} for i, r in enumerate(records, 25)]))
    for index, (key, value) in enumerate((("LOCATIONCOUNT", 3), ("OWNERPARTID", 2), ("ENDANGLE", 175),
                                          ("AREACOLOR", 1), ("X2", 18))):
        changed = deepcopy(records)
        changed[index][key] = value
        assert original != normalize_symbol(_parse(changed))


def test_existing_specs_keep_box_geometry_and_job_format(standards):
    paths = sorted((WORKSPACE_ROOT / "components").glob("*/*/spec.yaml"))
    assert len(paths) >= 323
    for path in paths:
        spec = load_spec(path, standards=standards)
        if spec.symbol.graphic_template is not None or spec.symbol.show_pin_names is not None:
            continue
        symbol = resolve_symbol(spec, standards)
        assert symbol.graphic_template is None and symbol.graphics == () and symbol.show_pin_names is True, path
        assert symbol.body_style.line_color_bgr == 128 and symbol.body_style.fill_color_bgr == 11599871, path
        expected = {len(pin) for pin in parse_build_job(_payload(spec, symbol, standards, Path("."))).fields_for("SCH_PIN")}
        assert expected == {8 if symbol.part_count == 1 else 9}, path


def test_delphiscript_is_ascii():
    script = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_bytes()
    assert script.isascii()


def test_delphiscript_batch_reuses_one_native_save_and_reopen():
    script = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_text(encoding="ascii")
    batch = script.split("procedure ExecuteSchBatchJob(", 1)[1].split("function BuildLayer(", 1)[0]
    assert batch.count("OpenBuildLibrary('SCHLIB'") == 2
    calls = ("SymbolFontID", "PreProcess(", "UpsertSymbol(", "PostProcess(", "SaveBuildLibrary(",
             "VerifySavedSymbol(", "SCH_BATCH_COUNT=")
    assert all(batch.count(call) == 1 for call in calls)
    assert [batch.index(call) for call in calls] == sorted(batch.index(call) for call in calls)
    assert "BuildFootprint(" not in batch


def test_schematic_batch_round_trip(standards, tmp_path):
    box = ComponentSpec.model_validate(_spec_data("chip"), context={"standards": standards})
    coil = _sample("inductor", standards, name="Inductor|%\u7ebf\u5708")
    pins = _pins(ANCHORS["mosfet_n"])
    pair = _sample("mosfet_n", standards, name="DualFET",
                   pins=pins + [pin | {"part_id": 2} for pin in pins], part_count=2)
    entries = [(box, resolve_symbol(box, standards)), coil, pair]
    schlib, result = tmp_path / "Test.SchLib", tmp_path / "result.txt"
    payload = serialize_sch_batch_job(
        entries, standards=standards, schlib_path=schlib, pcblib_name="Test.PcbLib",
        result_path=result, close_docs_after_save=False,
    )
    job = parse_sch_batch_job(payload)
    assert job.to_text() == payload
    assert job.records[0].fields == (3, str(schlib), "Test.PcbLib", str(result), False)
    single_job_records = tuple(
        record for spec, symbol in entries
        for record in parse_build_job(_payload(spec, symbol, standards, tmp_path)).records
        if record.key.startswith("SCH_")
    )
    assert job.records[1:] == single_job_records
    assert len(job.fields_for("SCH_PART")) == 2
    assert all(job.fields_for(key) for key in SCH_GRAPHIC_REPORT_KEYS)
    with pytest.raises(ValueError, match="count differs"):
        parse_sch_batch_job(payload.replace("META_SCH_BATCH|3", "META_SCH_BATCH|4", 1))
    with pytest.raises(ValueError, match="duplicate batch symbol"):
        parse_sch_batch_job(payload.replace("SCH_COMP|DualFET|", "SCH_COMP|Inductor%007C%0025\u7ebf\u5708|", 1))
    with pytest.raises(ValueError, match="unexpected PCB_COMP"):
        parse_sch_batch_job(payload + "PCB_COMP|test|test|0.0000|0.0000\n")
