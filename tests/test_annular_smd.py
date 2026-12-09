"""Regression coverage for annular land, stencil and custom STEP geometry."""

from dataclasses import replace
from math import hypot, radians, sin
from pathlib import Path
from struct import pack_into
from types import SimpleNamespace

import matplotlib.image as mpimg
import pytest
from pydantic import ValidationError
from shapely.geometry import Point

from tools.ad_builder.job import parse_build_job, serialize_build_job
from tools.auditor import component_rules, model_rules, pcb_rules
from tools.auditor.overlay import render_overlay
from tools.auditor.pcb_geometry import arc_shape, copper_clearance
from tools.auditor.pcblib_parser import COORD_MM, _arc
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.model3d.builder import build_3d
from tools.spec.geometry import resolve_footprint, resolve_symbol
from tools.spec.schema import ComponentSpec, CustomPrimitive, PadDef, load_spec

MIC = WORKSPACE_ROOT / "components/sensor/INGHAI_GSA3526H10_B26_4P/spec.yaml"
AUGO = WORKSPACE_ROOT / "components/connector/AUGO_B01M_R1_10P/spec.yaml"
RING_PAD = dict(designator="3", x_mm=0, y_mm=-0.71, width_mm=1.625, height_mm=1.625,
                shape="round", annular_inner_diameter_mm=1.025)


@pytest.fixture
def standards():
    return load_design_standards()


def _job(spec, footprint, standards, step=Path("model.step")):
    return parse_build_job(serialize_build_job(
        spec, resolve_symbol(spec, standards), footprint, step, standards=standards,
        schlib_path=Path("Common.SchLib"), pcblib_path=Path("Common.PcbLib"), result_path=Path("result.txt")))


def _saved_footprint(job):
    fp = dict(name=job.fields_for("PCB_COMP")[0][0], pads=[], arcs=[], tracks=[], fills=[], other=[])
    for fields, flags in zip(job.fields_for("PCB_PAD"), job.fields_for("PCB_PAD_FLAGS"), strict=True):
        name, x, y, w, h, shape, layer, hole, rotation, mask, paste, corner, slot, slot_angle = fields
        _, plated, mask_enabled, paste_enabled = flags
        fp["pads"].append(dict(
            designator=name, x_mm=float(x), y_mm=float(y), width_mm=float(w), height_mm=float(h),
            shape=shape, layer=layer, hole_mm=float(hole), rotation_deg=float(rotation), plated=plated,
            solder_mask_exp_mm=float(mask), paste_mask_exp_mm=float(paste), corner_radius_pct=float(corner),
            tenting_top=not mask_enabled, tenting_bottom=not mask_enabled, paste_enabled=paste_enabled,
            paste_enabled_bottom=False, mask_mode=2, paste_mode=2, stack_mode=0, hole_shape=2 if slot else 0,
            slot_length_mm=float(slot), slot_rotation_deg=float(slot_angle), hole_offset_mm=(0, 0)))
    for layer, x, y, radius, start, end, width in job.fields_for("PCB_ARC"):
        # Use the saved arc record's quantized geometry and layer identifiers.
        data = bytearray(56)
        data[0] = {"TopLayer": 1, "TopOverlay": 33, "TopPaste": 35, "TopSolder": 37}[layer]
        pack_into("<iiiddi", data, 13, *(round(float(v) / COORD_MM) for v in (x, y, radius)),
                  float(start), float(end), round(float(width) / COORD_MM))
        fp["arcs"].append(_arc(data))
    for layer, *values in job.fields_for("PCB_TRACK"):
        fp["tracks"].append(dict(layer=layer, **dict(zip(
            ("x1_mm", "y1_mm", "x2_mm", "y2_mm", "width_mm"), map(float, values), strict=True))))
    return fp


def _context(path, standards, *, spec=None):
    spec = spec or load_spec(path, standards=standards)
    expected = resolve_footprint(spec, standards)
    job = _job(spec, expected, standards)
    saved = _saved_footprint(job)
    return SimpleNamespace(spec=spec, expected_fp=expected, standards=standards, footprint=saved,
                           copper=copper_clearance(saved), job=job)


@pytest.mark.parametrize("change", [
    {"shape": "rect"},
    {"hole_mm": 0.6},
    {"hole_mm": 0.6, "slot_length_mm": 0.9},
    {"plated": False, "hole_mm": 0.6},
    {"annular_inner_diameter_mm": 1.625},
    {"annular_inner_diameter_mm": 0},
    {"paste_windows": [dict(x_mm=0, y_mm=0, width_mm=1, height_mm=1)]},
    {"solder_mask_expansion_mm": -0.16},
    {"solder_mask_expansion_mm": 0.513},
    {"paste_mask_expansion_mm": -0.16},
    {"annular_inner_diameter_mm": None, "paste_ring_segments": 4},
    {"annular_inner_diameter_mm": None, "paste_ring_bridge_mm": 0.2},
    {"annular_inner_diameter_mm": None, "paste_ring_rotation_deg": 45},
    {"paste_ring_segments": 1, "paste_ring_bridge_mm": 0.2},
    {"paste_ring_segments": 4},
    {"paste_ring_segments": 4, "paste_ring_bridge_mm": 0.64},
])
def test_invalid_ring_pad(change):
    with pytest.raises(ValidationError):
        PadDef.model_validate(RING_PAD | change)


@pytest.mark.parametrize(("hole", "offset", "passes"), [
    (0.60, 0, True), (0.60, 0.0625, True), (0.60, 0.07, False), (1.1, 0, False),
])
def test_npth_clearance_uses_inner_copper(standards, hole, offset, passes):
    data = load_spec(MIC, standards=standards).model_dump()
    data["package"]["land_pattern"]["pads"][-1].update(
        width_mm=hole, height_mm=hole, hole_mm=hole, x_mm=offset)
    if passes:
        ComponentSpec.model_validate(data, context={"standards": standards})
    else:
        with pytest.raises(ValidationError, match="NPTH AP to annular copper 3 clearance"):
            ComponentSpec.model_validate(data, context={"standards": standards})


def test_hollow_cylinder_schema():
    base = dict(kind="cylinder", radius_mm=0.8, height_mm=0.1)
    assert CustomPrimitive(**base, inner_radius_mm=0.5).inner_radius_mm == 0.5
    for invalid in (base | {"inner_radius_mm": 0}, base | {"inner_radius_mm": 0.8},
                    dict(kind="box", size_mm=(1, 1, 1), inner_radius_mm=0.5)):
        with pytest.raises(ValidationError):
            CustomPrimitive(**invalid)


@pytest.mark.parametrize("rotation", [45, 0, -17, 810])
def test_round_arc_endcaps_preserve_bridge(standards, rotation):
    spec = load_spec(MIC, standards=standards)
    declared = spec.package.land_pattern.pads[2]
    declared.paste_ring_rotation_deg = rotation
    fp = resolve_footprint(spec, standards)
    ring, = fp.annular_rings
    anchor = fp.pads[2]
    assert (anchor.x_mm, anchor.y_mm, anchor.width_mm) == pytest.approx((0, -0.0475, 0.30))
    assert anchor.annular_inner_diameter_mm is anchor.paste_ring_segments is anchor.paste_ring_bridge_mm is None
    assert anchor.solder_mask_enabled and anchor.solder_mask_expansion_mm == 0 and not anchor.paste_mask_enabled
    paste = [arc for arc in fp.pad_arcs if arc.layer == "TopPaste"]
    assert len(paste) == 4
    for previous, following in zip(paste, paste[1:] + paste[:1], strict=True):
        assert 0 <= previous.start_deg < 360 and previous.end_deg > previous.start_deg
        gap = (following.start_deg - previous.end_deg) % 360
        chord = 2 * following.radius_mm * sin(radians(gap / 2))
        assert chord - following.width_mm == pytest.approx(ring.paste_ring_bridge_mm, abs=1e-12)


def test_continuous_ring_paste(standards):
    spec = load_spec(MIC, standards=standards)
    pad = spec.package.land_pattern.pads[2]
    pad.paste_ring_segments = pad.paste_ring_bridge_mm = None
    arc, = [a for a in resolve_footprint(spec, standards).pad_arcs if a.layer == "TopPaste"]
    assert (arc.start_deg, arc.end_deg, arc.width_mm) == pytest.approx((0, 360, 0.3))


def test_native_job_and_parser_round_trip(standards):
    ctx = _context(MIC, standards)
    arcs = ctx.job.fields_for("PCB_ARC")
    assert [r[0] for r in arcs] == ["TopOverlay", "TopLayer", "TopSolder", *["TopPaste"] * 4]
    assert 0 < arcs[-1][5] < arcs[-1][4] < 360
    flags = ctx.job.fields_for("PCB_PAD_FLAGS")
    assert flags[2] == (3, True, True, False)
    assert flags[-1] == (6, False, True, False)
    assert [a["layer"] for a in ctx.footprint["arcs"]] == [r[0] for r in arcs]
    assert pcb_rules.pads(ctx).status == "PASS"


def test_anchor_rounding_stays_aligned_in_saved_job(standards):
    spec = load_spec(MIC, standards=standards)
    pad = spec.package.land_pattern.pads[2]
    pad.y_mm = -0.71026
    pad.annular_inner_diameter_mm = 1.02476
    ctx = _context(MIC, standards, spec=spec)
    copper = ctx.job.fields_for("PCB_ARC")[1]
    anchor = ctx.job.fields_for("PCB_PAD")[2]
    assert anchor[2] == copper[2] + copper[3]
    assert ctx.copper[0] >= standards.pcb.process.min_copper_clearance_mm


@pytest.mark.parametrize(("field", "value", "status"), [
    ("start_deg", "wrap", "PASS"), ("start_deg", "shift", "FAIL"),
    ("end_deg", "flat", "FAIL"), ("layer", "BottomPaste", "FAIL"),
    ("cx_mm", 0.011, "FAIL"), ("cy_mm", -0.700, "PASS"), ("radius_mm", 0.68, "FAIL"),
    ("width_mm", 0.28, "FAIL"), ("duplicate", None, "FAIL"), ("replace", None, "FAIL"),
])
def test_r3_pad_arc_matching(standards, field, value, status):
    ctx = _context(MIC, standards)
    arcs = ctx.footprint["arcs"]
    arc = arcs[-1]
    if field == "duplicate":
        arcs.append(arc.copy())
    elif field == "replace":
        arcs[-1] = arcs[-2].copy()
    else:
        arc[field] = {"wrap": lambda: arc["start_deg"] + 360,
                      "shift": lambda: arc["start_deg"] + 0.51,
                      "flat": lambda: arc["start_deg"]}.get(value, lambda: value)()
    assert pcb_rules.pads(ctx).status == status


def test_r3_full_sweep_tolerance_and_extra_undeclared_arc(standards):
    ctx = _context(MIC, standards)
    copper = ctx.footprint["arcs"][1]
    copper["end_deg"] = 359.5
    assert pcb_rules.pads(ctx).status == "PASS"
    copper["end_deg"] = 359.49
    assert pcb_rules.pads(ctx).status == "FAIL"
    ctx.expected_fp = replace(ctx.expected_fp, pad_arcs=[])
    assert pcb_rules.pads(ctx).status == "FAIL"


def test_r3_arc_matching_reassigns_ambiguous_candidate(standards):
    ctx = _context(MIC, standards)
    arc = ctx.expected_fp.pad_arcs[0]
    ctx.expected_fp = replace(ctx.expected_fp, pad_arcs=[arc, replace(arc, center_mm=(0.009, -0.71))])
    saved = ctx.footprint["arcs"][1]
    ctx.footprint["arcs"] = [saved | {"cx_mm": 0.004}, saved | {"cx_mm": -0.009}]
    assert pcb_rules.pads(ctx).status == "PASS"


@pytest.mark.parametrize("fault", [None, "second_pin", "partial_anchor", "drill_clearance", "mask_bridge"])
def test_r3_copper_and_mask_geometry(standards, fault):
    ctx = _context(MIC, standards)
    pads = ctx.footprint["pads"]
    if fault == "second_pin":
        pads[1].update(x_mm=0.6625, y_mm=-0.71, width_mm=0.12, height_mm=0.12)
    elif fault == "partial_anchor":
        pads[2]["y_mm"] += 0.02
    elif fault == "drill_clearance":
        pads[-1]["x_mm"] = 0.07
    elif fault == "mask_bridge":
        pads[-1]["solder_mask_exp_mm"] = 0.10
    ctx.copper = copper_clearance(ctx.footprint)
    copper = pcb_rules.copper(ctx)
    assert copper.status == ("FAIL" if fault in {"second_pin", "partial_anchor", "drill_clearance"} else "PASS")
    if fault in {"second_pin", "partial_anchor"}:
        assert "artwork 0" in copper.detail
    if fault == "drill_clearance":
        assert "NPTH to annular copper clearance" in copper.detail
    if fault in {None, "mask_bridge"}:
        assert pcb_rules.mask_web(ctx).status == ("FAIL" if fault else "PASS")


def test_r3_courtyard_includes_copper_arc(standards):
    spec = load_spec(MIC, standards=standards)
    spec.package.land_pattern.pads[2].x_mm = spec.package.land_pattern.pads[-1].x_mm = 3.0
    ctx = _context(MIC, standards, spec=spec)
    assert ctx.expected_fp.courtyard_bounds.xmax == pytest.approx(4.0625)
    assert pcb_rules.courtyard_bounds(ctx).status == "PASS"
    for track in ctx.footprint["tracks"]:
        if track["layer"] == "Mechanical15":
            for x in ("x1_mm", "x2_mm"):
                track[x] = min(track[x], 3.6)
    assert pcb_rules.courtyard_bounds(ctx).status == "FAIL"


def test_hollow_copper_overlay_renders_clear_center(tmp_path, standards):
    ctx = _context(MIC, standards)
    saved = ctx.footprint
    arc = saved["arcs"][1]
    shape = arc_shape(arc)
    assert not shape.covers(Point(arc["cx_mm"], arc["cy_mm"]))
    saved["pads"] = saved["tracks"] = []
    saved["arcs"] = [arc]
    # Capture plot coordinates independently of margins or DPI.
    from matplotlib.figure import Figure
    from unittest.mock import patch

    points = []
    savefig = Figure.savefig

    def capture(fig, path, *, dpi):
        ax, = fig.axes
        fig.canvas.draw()
        points.extend(ax.transData.transform([(0, -0.71), (0.66, -0.71)]) * dpi / fig.dpi)
        savefig(fig, path, dpi=dpi)

    output = tmp_path / "overlay.png"
    empty = {"mesh": {"solids": []}, "seating_slice": {"pieces": []}, "cylindrical_faces": []}
    with patch.object(Figure, "savefig", capture):
        render_overlay(saved, empty, output)
    png = mpimg.imread(output)
    center, copper = [png[-1 - int(y), int(x), :3] for x, y in points]
    assert min(center) > 0.99
    assert max(copper) - min(copper) > 0.15


def test_r4_hollow_terminal_and_filled_contact_fault(tmp_path, standards):
    ctx = _context(MIC, standards)
    result = build_3d(MIC, standards=standards, models_dir=tmp_path, audit_dir=tmp_path)
    measured = result.metrics
    ctx.measurements = (measured, measured)
    contact = next(row for row in measured["lead_contact_boxes_z0"] if row["designator"] == "3")
    role_id = next(i for i, role in enumerate(measured["part_roles"]) if role["designator"] == "3")
    ring = next(piece for piece in measured["seating_slice"]["pieces"] if piece["solid_index"] == role_id)
    assert contact["nominal_xy_error_mm"] == pytest.approx(0, abs=0.001)
    assert not model_rules.project(ring).covers(Point(0, -0.71))
    assert model_rules.terminal_projection(ctx).status == "PASS"
    copper_arc = ctx.footprint["arcs"].pop(1)
    assert model_rules.terminal_projection(ctx).status == "FAIL"
    ctx.footprint["arcs"].append(copper_arc)
    ring["vertices_mm"] = [(-0.57, -1.28, 0), (0.57, -1.28, 0), (0.57, -0.14, 0), (-0.57, -0.14, 0)]
    ring["triangles"] = [(0, 1, 2), (0, 2, 3)]
    assert model_rules.terminal_projection(ctx).status == "FAIL"


def test_custom_tht_upper_projection_is_separate_from_body(tmp_path, standards):
    ctx = _context(AUGO, standards)
    assert float(ctx.job.fields_for("PCB_COMP")[0][2]) == 7.2
    assert float(ctx.job.fields_for("PCB_3D_STEP")[0][5]) == 7.2
    assert model_rules._expected_z(ctx) == pytest.approx((-2.48, 7.2))
    model = build_3d(AUGO, standards=standards, models_dir=tmp_path, audit_dir=tmp_path)
    ctx.measurements = (model.metrics,)
    assert model.metrics["bbox_mm"]["zmax"] == pytest.approx(7.2)
    assert any(candidate["zmax"] == pytest.approx(3.0) for _, candidate in
               model_rules._body_candidates(ctx, model.metrics))
    assert model_rules.envelope(ctx).status == "PASS"
    assert model_rules.direction(ctx).status == "PASS"
    body, = [bounds for _, bounds in model_rules._body_candidates(ctx, model.metrics)]
    body["zmax"] = 3.08
    assert model_rules.envelope(ctx).status == "FAIL"
    body["zmax"] = 3.0
    model.metrics["bbox_mm"]["zmax"] = 7.1
    assert model_rules.envelope(ctx).status == "FAIL"
    assert pcb_rules.drill_allowance(ctx).status == "PASS"
    ctx.footprint["pads"][0]["hole_mm"] = 0.90
    assert pcb_rules.drill_allowance(ctx).status == "FAIL"
    assert ctx.spec.package.dimensions.tht_lead_diameter.nom == pytest.approx(hypot(0.6, 0.5), abs=0.001)


def test_printed_mic_revision_table(standards):
    spec = load_spec(MIC, standards=standards)
    ctx = SimpleNamespace(spec=spec, spec_path=MIC, standards=standards,
                          datasheet=component_rules.read_datasheet(MIC, spec))
    assert component_rules.source_identity(ctx).status == "PASS"
    spec.metadata.datasheet_revision = "B"
    assert component_rules.source_identity(ctx).status == "FAIL"
