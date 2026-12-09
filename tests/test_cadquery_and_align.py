"""Exercise the CadQuery, OCCT, and independent FreeCAD STEP paths."""

from hashlib import sha256
import json
from pathlib import Path

import cadquery as cq
import numpy as np
from pydantic import ValidationError
import pytest
import yaml

from tools.cli import main
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.model3d import align, builder
from tools.model3d.cadquery_gen import exact_bounds, placement
from tools.spec.geometry import resolve_footprint
from tools.spec.schema import Model3d, load_spec


def test_cadquery_schema_default_and_explicit_filename():
    assert Model3d().generator == "freecad_parametric"
    assert Model3d().script is None
    assert Model3d(generator="cadquery_script").script == "model3d.py"
    assert Model3d(generator="cadquery_script", script="custom_3d.py").script == "custom_3d.py"


@pytest.mark.parametrize("fields", [
    {"generator": "cadquery_script", "script": name} for name in
    ("../model.py", "part/model.py", "part\\model.py", "C:model.py", "C:\\model.py", "model.step", "CON.py", "a..b.py")
] + [
    {"generator": "external_step", "script": "model3d.py"},
    {"generator": "freecad_parametric", "script": "model3d.py"},
    {"generator": "cadquery_script", "custom_primitives": [
        {"kind": "box", "origin_mm": [0, 0, 0], "size_mm": [1, 1, 1]}]},
])
def test_invalid_cadquery_schema(fields):
    with pytest.raises(ValidationError):
        Model3d.model_validate(fields)


@pytest.fixture(scope="module")
def standards():
    return load_design_standards()


def _style_palette(path):
    assembly = cq.Assembly.importStep(str(path))
    colors = [color for _, _, _, color in assembly if color is not None]
    colors.extend(color for _, node in assembly.traverse() for color in node._subshape_colors.values())
    return {tuple(round(channel, 5) for channel in color.toTuple()) for color in colors}


def _assert_all_r4(report):
    assert set(report["rules"]) == {f"R4-3D-{index:03d}" for index in range(1, 6)}
    assert all(outcome["status"] == "PASS" for outcome in report["rules"].values()), report["rules"]


@pytest.fixture(scope="module")
def smd(tmp_path_factory, standards):
    root = tmp_path_factory.mktemp("asymmetric_smd")
    original = WORKSPACE_ROOT / "components/passive/RC0603_10K/spec.yaml"
    data = yaml.safe_load(original.read_text(encoding="utf-8"))
    package = data["package"]
    package.update(footprint_name="CQ_ASYMMETRIC_SMD", family="custom", polarity_mark_required=True,
                   pin1_quadrant="top_left", dimensions=dict(body_length={"nom": 4}, body_width={"nom": 2.6},
                                                              body_height={"nom": 1.2}, pin_count=2))
    package["land_pattern"] = dict(source="datasheet_recommended", source_page=3, pads=[
        dict(designator="1", x_mm=-1.30, y_mm=0.60, width_mm=0.60, height_mm=0.50, shape="rect"),
        dict(designator="2", x_mm=0.72, y_mm=-0.38, width_mm=0.50, height_mm=0.55, shape="rect"),
    ])
    package["model3d"] = dict(generator="cadquery_script", rotation_deg=[90, 180, -90],
                              offset_mm=[4.2, -1.7, 6.1])
    spec_path = root / "spec.yaml"
    spec_path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    (root / "model3d.py").write_text('''import cadquery as cq
from tools.model3d.cadquery_gen import placement

def build_model(spec, footprint, model):
    config = spec.package.model3d
    undo = cq.Location(placement(config.rotation_deg, config.offset_mm).Inverted())
    body = cq.Solid.makeBox(4, 2.6, 1.05, (-2, -1.3, 0.15))
    recess = cq.Solid.makeCylinder(0.18, 0.21, (-1.3, 0.6, 1.05))
    body = body.cut(recess)
    leads = []
    for pad in footprint.pads:
        x, y = pad.x_mm, pad.y_mm
        terminal = cq.Solid.makeBox(0.33, 0.32, 0.20, (x - 0.165, y - 0.16, 0))
        body = body.cut(terminal)
        leads.append(terminal.moved(undo))
    model.add(cq.Compound.makeCompound(leads), name="leads", color=(0.86, 0.62, 0.22),
              designators=tuple(pad.designator for pad in footprint.pads))
    model.add(body.moved(undo), name="molded body", color=(0.22, 0.24, 0.28))
''', encoding="utf-8")
    result = builder.build_3d(spec_path, standards=standards, models_dir=root / "models")
    return spec_path, result


def test_cadquery_build_round_trip_and_r4(smd, standards):
    spec_path, result = smd
    spec = load_spec(spec_path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    assert result.metrics["step_placement"]["mode"] == "baked_in_step"
    assert result.metrics["verification"]["verified_terminal_count"] == 2
    assert result.metrics["solid_count"] == 3
    assert {contact["designator"] for contact in result.metrics["lead_contact_boxes_z0"]} == {"1", "2"}
    assert result.step_path.read_text(encoding="ascii").count("= PRODUCT(") == 3
    assert result.metrics["bbox_mm"]["zmax"] == pytest.approx(1.2, abs=1e-6)
    assert len(_style_palette(result.step_path)) == 2
    _assert_all_r4(align._r4_preflight(spec, footprint, standards, result.metrics))


def test_declared_cadquery_band_requires_one_matching_step_solid(tmp_path, standards):
    path = WORKSPACE_ROOT / "components/discrete/RO_B16WS/spec.yaml"
    spec = load_spec(path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    result = builder.build_3d(path, standards=standards, models_dir=tmp_path, audit_dir=tmp_path)
    _assert_all_r4(align._r4_preflight(spec, footprint, standards, result.metrics))

    band = spec.package.model3d.polarity_band
    x, y, z = band.origin_mm
    width, _, _ = band.size_mm
    wrong_end = spec.model_copy(deep=True)
    wrong_end.package.pin1_quadrant = "right"
    wrong_end.package.model3d.polarity_band.origin_mm = (-x - width, y, z)
    measurements = result.metrics
    mirrored = align._r4_preflight(wrong_end, footprint, standards, measurements)
    assert mirrored["rules"]["R4-3D-005"]["status"] == "FAIL"

    no_band = dict(measurements, solids=[solid for solid in measurements["solids"]
                   if solid["bbox_mm"]["zmin"] < z - 0.001])
    missing = align._r4_preflight(spec, footprint, standards, no_band)
    assert missing["rules"]["R4-3D-005"]["status"] == "FAIL"


@pytest.fixture(scope="module", params=[
    "HANBO_MC_107DMS",
    "HCTL_HC_RJ45_055_7",
    "AMASS_XT30_2_2_PB_M_G_B",
])
def production_model(request, tmp_path_factory, standards):
    part_id = request.param
    spec_path = WORKSPACE_ROOT / "components" / "connector" / part_id / "spec.yaml"
    out_dir = tmp_path_factory.mktemp(part_id)
    result = builder.build_3d(spec_path, standards=standards, models_dir=out_dir, audit_dir=out_dir)
    return spec_path, result


def test_production_model_r4(production_model, standards):
    spec_path, result = production_model
    spec = load_spec(spec_path, standards=standards)
    assert spec.package.model3d.generator == "cadquery_script"
    assert spec.package.model3d.script == "model3d.py"
    footprint = resolve_footprint(spec, standards)
    report = align._r4_preflight(spec, footprint, standards, result.metrics)
    _assert_all_r4(report)

    step_header = result.step_path.read_bytes().split(b"ENDSEC;", 1)[0]
    assert b"AUTOMOTIVE_DESIGN { 1 0 10303 214 " in step_header
    assert result.metrics["solid_count"] >= 6
    assert len({color[:3] for color in _style_palette(result.step_path)}) >= 3
    expected_pads = {"HANBO_MC_107DMS": 12, "HCTL_HC_RJ45_055_7": 10, "AMASS_XT30_2_2_PB_M_G_B": 4}
    assert len(report["pad_errors_mm"]) == expected_pads[spec.part_id]


def test_all_ad23_turns_match_independent_freecad_placement(tmp_path, standards):
    matrices = align._quarter_turns()
    script = tmp_path / "rotation_probe.py"
    script.write_text('''import json
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
from _brep import placed, run_with_freecad

def measure(_, app, part):
    columns = []
    for rotation in json.loads(sys.argv[2]):
        samples = [part.Vertex(app.Vector(*point)) for point in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        columns.append([tuple(placed(v, app, rotation, (0, 0, 0)).Point) for v in samples])
    Path(sys.argv[3]).write_text(json.dumps(columns))

run_with_freecad(measure, None)
''', encoding="utf-8")
    output = tmp_path / "basis.json"
    builder._run_freecad(str(script), standards, builder.SCRIPTS,
                         json.dumps([angles for angles, _ in matrices]), output)
    actual = np.array(json.loads(output.read_text(encoding="utf-8")))
    assert len(matrices) == 24
    assert len({tuple(matrix.flat) for _, matrix in matrices}) == 24
    np.testing.assert_allclose(actual, np.array([matrix.T for _, matrix in matrices]), atol=1e-12, rtol=0)


def _distort(source, dst, angles, offset):
    assembly = cq.Assembly.importStep(str(source))
    for axis, angle in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), angles, strict=True):
        assembly.loc = cq.Location((0, 0, 0), axis, angle) * assembly.loc
    assembly.loc = cq.Location(cq.Vector(*offset)) * assembly.loc
    assembly.export(str(dst), exportType="STEP")


def _check_alignment(report, angles, offset):
    assert report["rotations_evaluated"] == 24
    assert report["r4_ready"] and not report["ambiguous"], report
    best = report["best"]
    given = placement(angles, offset).Inverted().Transformation()
    actual = placement(best["rotation_deg"], best["offset_mm"]).Transformation()
    for i in range(1, 4):
        assert [actual.Value(i, j) for j in range(1, 4)] == pytest.approx(
            [given.Value(i, j) for j in range(1, 4)], abs=1e-12)
        assert actual.Value(i, 4) == pytest.approx(given.Value(i, 4), abs=0.01)
    assert best["matched_pad_ratio"] == 1
    assert best["max_pad_error_mm"] < 0.01
    assert max(report["freecad"]["pad_errors_mm"].values()) < 0.01
    _assert_all_r4(report["freecad"])


@pytest.mark.parametrize(("angles", "offset"), [
    ((90, 0, 180), (125.25, -79.75, 41.75)),
    ((0, 180, 90), (-52.25, 113.5, -18.5)),
    ((180, 90, -90), (77.4, -31.6, 55.9)),
])
def test_align_cli_smd(smd, tmp_path, angles, offset):
    spec_path, result = smd
    moved = tmp_path / "external.step"
    _distort(result.step_path, moved, angles, offset)
    output = tmp_path / "alignment.json"
    assert main(["align-step", str(spec_path), str(moved), "--top-k", "3", "--output", str(output)]) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert len(report["candidates"]) == 3
    _check_alignment(report, angles, offset)


def test_align_mixed_and_tht(production_model, tmp_path, standards):
    spec_path, result = production_model
    part_id = spec_path.parent.name
    angles = {
        "HANBO_MC_107DMS": (180, 90, 0),
        "HCTL_HC_RJ45_055_7": (0, -90, 180),
        # Flip XT30 upside down so the recovered pose must seat the body on the PCB.
        "AMASS_XT30_2_2_PB_M_G_B": (180, 0, 90),
    }[part_id]
    offset = (-81.65, 128.25, -54.5)
    moved = tmp_path / "external.step"
    _distort(result.step_path, moved, angles, offset)
    report = align.align_external_step(spec_path, moved, standards=standards)
    _check_alignment(report, angles, offset)
    if part_id == "AMASS_XT30_2_2_PB_M_G_B":
        assert report["best"]["seating_error_mm"] == pytest.approx(0, abs=0.01)
        assert any(candidate["matched_pad_count"] == report["target_pad_count"]
                   and candidate["seating_error_mm"] == pytest.approx(2.50, abs=0.01)
                   for candidate in report["candidates"][1:])
    (tmp_path / "alignment.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


@pytest.mark.parametrize("bake", [False, True])
def test_apply_cli_keeps_source_and_uses_verified_placement(smd, tmp_path, monkeypatch, bake):
    source_spec, result = smd
    spec_path = tmp_path / "spec.yaml"
    spec_path.write_text("# Datasheet traceability note\n" + source_spec.read_text(encoding="utf-8"), encoding="utf-8")
    supplier_step = tmp_path / "supplier.step"
    _distort(result.step_path, supplier_step, (90, 180, 0), (63, -71, 32))
    original_hash = sha256(supplier_step.read_bytes()).hexdigest()
    monkeypatch.setattr(builder, "WORKSPACE_ROOT", tmp_path)
    output = tmp_path / "apply.json"
    arguments = ["align-step", str(spec_path), str(supplier_step), "--apply", "--output", str(output)]
    assert main(arguments + (["--bake"] if bake else [])) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    archived = Path(report["applied"]["step"])
    assert archived.is_file() and archived.is_relative_to(tmp_path)
    assert Path(report["applied"]["preview"]).is_file()
    assert Path(report["applied"]["overlay"]).is_file()
    inspection = json.loads(Path(report["applied"]["inspection"]).read_text(encoding="utf-8"))
    assert len({tuple(role["color"]) for role in inspection["part_roles"]}) == 2
    assert sha256(supplier_step.read_bytes()).hexdigest() == original_hash
    assert spec_path.read_text(encoding="utf-8").startswith("# Datasheet traceability note\n")
    model = load_spec(spec_path).package.model3d
    assert model.generator == "external_step" and model.script is None
    if bake:
        assert model.rotation_deg == model.offset_mm == (0, 0, 0)
        assert _style_palette(archived) == _style_palette(supplier_step)
        assert exact_bounds(cq.importers.importStep(str(archived)).val())["zmax"] == pytest.approx(1.2, abs=1e-6)
    else:
        assert archived.read_bytes() == supplier_step.read_bytes()
        assert list(model.rotation_deg) == report["best"]["rotation_deg"]
        assert list(model.offset_mm) == report["best"]["offset_mm"]


def test_invalid_external_step_reports_import_failure(smd, tmp_path):
    bad = tmp_path / "bad.step"
    bad.write_text("invalid STEP", encoding="ascii")
    with pytest.raises(ValueError, match="CadQuery could not import STEP"):
        align.align_external_step(smd[0], bad)


def test_xcaf_bake_preserves_face_color(tmp_path):
    box = cq.Workplane().box(1, 2, 3)
    assembly = cq.Assembly(name="supplier")
    assembly.add(box, name="housing", color=cq.Color(0.2, 0.3, 0.4))
    assembly["housing"].addSubshape(box.faces(">Z").val(), color=cq.Color(0.9, 0.5, 0.2), name="plated face")
    source, baked = (tmp_path / name for name in ("supplier.step", "baked.step"))
    assembly.export(str(source), exportType="STEP")
    align.bake_step(source, baked, (0, 90, 0), (12, -8, 23))

    def face_colors(path):
        imported = cq.Assembly.importStep(str(path))
        return [tuple(round(channel, 5) for channel in color.toTuple())
                for _, node in imported.traverse() for color in node._subshape_colors.values()]

    assert len(face_colors(source)) == 1
    assert face_colors(baked) == face_colors(source)
