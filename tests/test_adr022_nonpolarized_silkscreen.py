"""ADR-022 geometry, artwork audits and PCB batch round trips."""

from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest
from shapely.geometry import LineString, box
import yaml

from test_annular_smd import _saved_footprint
from tools.ad_builder.job import BuildJob, parse_pcb_batch_job, serialize_pcb_batch_job
from tools.auditor.overlay import render_overlay
from tools.auditor.pcb_geometry import silk_clearance
from tools.auditor.pcb_rules import PCB_CHECKS, pin_one_mark
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.model3d.render import render_footprint
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint


PILOT_IDS = ("R_0603", "C_0603", "C_0201")
R3_RULES = tuple(f"R3-PCB-{suffix}" for suffix in ("006", "007", "011", "012", "013"))


def _production_batches(standards):
    targets = []
    for path in (WORKSPACE_ROOT / "components").glob("*/*/spec.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        package = data["package"]
        if (data["metadata"]["manufacturer"] != "Common Library Reference"
                and package["mount_type"] == "smd" and package["dimensions"]["pin_count"] == 2
                and package.get("polarity_mark_required") is False):
            targets.append((path, load_spec(path, standards=standards)))
    pilot = {spec.part_id: (path, spec) for path, spec in targets if spec.part_id in PILOT_IDS}
    remaining = [(path, spec) for path, spec in targets if spec.part_id not in PILOT_IDS]
    return {
        "pilot": [pilot[part_id] for part_id in PILOT_IDS],
        "remaining": sorted(remaining, key=lambda entry: entry[1].part_id),
    }


@pytest.fixture(scope="module")
def standards():
    return load_design_standards()


@pytest.fixture(scope="module")
def batches(standards):
    return _production_batches(standards)


def _job_for(specs, standards):
    entries = [(spec, resolve_footprint(spec, standards), Path(spec.package.model3d.filename)) for spec in specs]
    payload = serialize_pcb_batch_job(entries, standards=standards, pcblib_path=Path("Common.PcbLib"),
                                      result_path=Path("result.txt"))
    return entries, payload


def _audit_context(spec, resolved, saved_job, standards):
    saved = _saved_footprint(saved_job)
    saved["bodies"] = [{"layer": fields[1]} for fields in saved_job.fields_for("PCB_3D_STEP")]
    pairs = [dict(top=top, bottom=bottom, kind=kind, kind_verified=True)
             for top, bottom, kind in saved_job.fields_for("PCB_LAYER_PAIR")]
    return SimpleNamespace(spec=spec, expected_fp=resolved, footprint=saved, standards=standards,
                           pcb_lib={"layer_pairs": pairs})


def _rectangle_edges(bounds):
    corners = [(bounds.xmin, bounds.ymin), (bounds.xmax, bounds.ymin),
               (bounds.xmax, bounds.ymax), (bounds.xmin, bounds.ymax)]
    return {frozenset((a, b)) for a, b in zip(corners, corners[1:] + corners[:1], strict=True)}


def _assert_nominal_outline(spec, resolved, standards):
    assert resolved.pin1_marker is None
    assert len(resolved.assembly) == 4
    assert {line.layer for line in resolved.assembly} == {"Mechanical 13"}
    assert {frozenset((line.start_mm, line.end_mm)) for line in resolved.assembly} == _rectangle_edges(
        resolved.body_bounds)

    width = standards.pcb.process.min_silkscreen_line_width_mm
    silk = resolved.silkscreen
    assert {line.layer for line in silk} == {"TopOverlay"}
    assert {line.width_mm for line in silk} == {width}
    # These migration targets use native pads. Measure clearance against the
    # full rectangular envelopes of their copper and solder mask openings.
    assert not resolved.annular_rings and not resolved.regions
    protected = [resolved.body_bounds, *(pad.bounds.expand(max(0, pad.solder_mask_expansion_mm)
                 if pad.solder_mask_enabled else 0) for pad in resolved.pads)]
    clearance = min(LineString((line.start_mm, line.end_mm)).distance(box(b.xmin, b.ymin, b.xmax, b.ymax))
                    - width / 2 for b in protected for line in silk)
    assert clearance >= 0.20 - 1e-12

    horizontal = [line for line in silk if line.start_mm[1] == line.end_mm[1]]
    vertical = [line for line in silk if line.start_mm[0] == line.end_mm[0]]
    left, right = sorted(vertical, key=lambda line: line.start_mm[0])
    xmin, xmax = left.start_mm[0], right.start_mm[0]
    ymin, ymax = sorted((left.start_mm[1], left.end_mm[1]))
    assert sorted((right.start_mm[1], right.end_mm[1])) == [ymin, ymax]
    assert {line.start_mm[1] for line in horizontal} == {ymin, ymax}
    if spec.metadata.component_type == "C:贴片电容":
        assert len(silk) == 6
        for y in (ymin, ymax):
            left_leg, right_leg = sorted((line for line in horizontal if line.start_mm[1] == y),
                                         key=lambda line: line.start_mm[0])
            assert left_leg.start_mm == (xmin, y) and right_leg.start_mm == (xmax, y)
            assert left_leg.end_mm[0] - xmin == pytest.approx(xmax - right_leg.end_mm[0], abs=1e-12)
            assert right_leg.end_mm[0] - left_leg.end_mm[0] - width >= 0.30 - 1e-12
    else:
        assert len(silk) == 4
        for line in horizontal:
            assert {line.start_mm[0], line.end_mm[0]} == {xmin, xmax}


@pytest.mark.parametrize("batch", ["pilot", "remaining"])
def test_production_batch_geometry_audit_and_job_round_trip(batch, batches, standards):
    entries, payload = _job_for([spec for _, spec in batches[batch]], standards)
    job = parse_pcb_batch_job(payload)
    assert job.to_text() == payload
    assert not job.fields_for("PCB_ARC")
    assert [fields[0] for fields in job.fields_for("PCB_COMP")] == [fp.name for _, fp, _ in entries]
    starts = [i for i, record in enumerate(job.records) if record.key == "PCB_COMP"]
    tracks = Counter()
    clearances = []
    for (spec, resolved, _), start, end in zip(entries, starts, starts[1:] + [len(job.records)], strict=True):
        _assert_nominal_outline(spec, resolved, standards)
        saved_job = BuildJob(job.records[start:end])
        assert not saved_job.fields_for("PCB_FILL") and not saved_job.fields_for("PCB_REGION")
        ctx = _audit_context(spec, resolved, saved_job, standards)
        for rule_id in R3_RULES:
            result = PCB_CHECKS[rule_id](ctx)
            assert result.status == "PASS", (spec.part_id, rule_id, result.detail)
        clearance, *_ = silk_clearance(ctx.footprint)
        assert clearance >= 0.20 - 0.00015  # Four-decimal job coordinates round independently.
        clearances.append(clearance)
        tracks[len(resolved.silkscreen)] += 1
    print(f"{batch}: {len(entries)} footprints, {dict(sorted(tracks.items()))} by silk track count, "
          f"minimum serialized clearance {min(clearances):.6f} mm, {len(entries) * len(R3_RULES)} R3 PASS, 0 arcs")


@pytest.mark.parametrize("path", [
    "discrete/JSCJ_ESD36VF1", "discrete/DIODES_1N4148W_7_F", "discrete/DIODES_BZT52C5V6_7_F",
    "ic/QFN16_3X3_EP_REF", "connector/HDR_1X04_254",
])
def test_directional_and_multi_pin_parts_keep_pin_one(path, standards):
    spec = load_spec(WORKSPACE_ROOT / "components" / path / "spec.yaml", standards=standards)
    [(spec, resolved, _)], payload = _job_for([spec], standards)
    assert resolved.pin1_marker is not None
    assert len(resolved.assembly) > 4
    assert all(line.layer == "Mechanical 13" for line in resolved.assembly)
    dot, = parse_pcb_batch_job(payload).fields_for("PCB_ARC")
    assert dot[0] == "TopOverlay" and dot[5] - dot[4] == 360


@pytest.fixture(params=["C_0603", "R_0603"])
def context(request, batches, standards):
    spec = next(spec for _, spec in batches["pilot"] if spec.part_id == request.param)
    [(_, resolved, _)], payload = _job_for([spec], standards)
    return _audit_context(spec, resolved, parse_pcb_batch_job(payload), standards)


@pytest.mark.parametrize("sweep", [359.5, 360])
def test_pin_one_rule_rejects_old_dot(context, sweep):
    context.footprint["arcs"].append(dict(layer="TopOverlay", start_deg=0, end_deg=sweep))
    result = pin_one_mark(context)
    assert result.status == "FAIL"
    assert result.detail == "unexpected Pin 1 marker on non-polarized footprint"


@pytest.mark.parametrize("defect", ["missing", "clipped", "wrong style", "width", "mask overlap"])
def test_pin_one_rule_rejects_bad_outline(context, defect):
    fp = context.footprint
    layout = [line for line in fp["tracks"] if line["layer"] == "TopOverlay"]
    if defect == "missing":
        fp["tracks"] = [line for line in fp["tracks"] if line["layer"] != "TopOverlay"]
    elif defect == "clipped":
        first = layout[0]
        endpoint = "y2_mm" if first["x1_mm"] == first["x2_mm"] else "x2_mm"
        first[endpoint] -= 0.10
    elif defect == "wrong style":
        meta = context.spec.metadata
        other = "R:普通电阻" if meta.component_type == "C:贴片电容" else "C:贴片电容"
        spec = context.spec.model_copy(update={"metadata": meta.model_copy(update={"component_type": other})})
        _, payload = _job_for([spec], context.standards)
        fp["tracks"] = _saved_footprint(parse_pcb_batch_job(payload))["tracks"]
    elif defect == "width":
        layout[0]["width_mm"] += 0.02
    else:
        fp["pads"][0]["solder_mask_exp_mm"] = 1.0
    result = pin_one_mark(context)
    assert result.status == "FAIL"
    assert ("solder mask opening" if defect == "mask overlap" else "TopOverlay outline") in result.detail


def test_starter_resolves_and_renders_without_dot(standards, tmp_path):
    path = WORKSPACE_ROOT / "components/passive/RC0603_10K/spec.yaml"
    spec = load_spec(path, standards=standards)
    [(_, resolved, _)], payload = _job_for([spec], standards)
    _assert_nominal_outline(spec, resolved, standards)
    job = parse_pcb_batch_job(payload)
    assert not job.fields_for("PCB_ARC")
    ctx = _audit_context(spec, resolved, job, standards)
    assert pin_one_mark(ctx).status == "PASS"
    for name, render in (
        ("resolved", lambda path: render_footprint(resolved, {"bottom_slice": {"pieces": []},
                                                              "lead_contact_boxes_z0": []}, path)),
        ("saved", lambda path: render_overlay(ctx.footprint, {"mesh": {"solids": []},
                      "seating_slice": {"pieces": []}, "cylindrical_faces": []}, path)),
    ):
        output = tmp_path / f"{name}.png"
        render(output)
        with Image.open(output) as img:
            assert img.format == "PNG" and min(img.size) > 300
            img.verify()
