"""Exercise AD23 job preparation and library transactions without launching the GUI."""

import json
import re
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_phase1_spec_and_3d import CASES, _multipart_spec_data, _spec_data, _write_spec
from tools.ad_builder import (
    BuildError, build_ad_component, create_backup, list_backups, parse_build_job,
    prune_backups, restore_backup, serialize_build_job,
)
from tools.ad_builder import backup, runner
from tools.cli import main
from tools.config import load_design_standards
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint, resolve_symbol


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    standards = load_design_standards()
    monkeypatch.setattr(backup, "WORKSPACE_ROOT", tmp_path)
    monkeypatch.setattr(runner, "WORKSPACE_ROOT", tmp_path)
    monkeypatch.setattr("tools.cli.load_design_standards", lambda: standards)
    return tmp_path, standards


def _write_pair(standards, sch=b"existing schematic", pcb=b"existing footprint"):
    paths = backup.library_paths(standards)
    for kind, data in (("schematic", sch), ("pcb", pcb)):
        paths[kind].parent.mkdir(parents=True, exist_ok=True)
        paths[kind].write_bytes(data)
    return paths


def _sample(workspace, family="chip", data=None):
    root, standards = workspace
    spec_path = _write_spec(root, _spec_data(family) if data is None else data)
    spec = load_spec(spec_path, standards=standards)
    step = root / standards.library_files.models_3d / spec.package.model3d.filename
    step.parent.mkdir(parents=True, exist_ok=True)
    step.write_bytes(b"ISO-10303-21;")
    return spec_path, spec, step


def test_empty_baseline_and_manual_restore(workspace, capsys):
    _, standards = workspace
    assert main(["backup-lib", "first build"]) == 0
    assert "Empty baseline: true" in capsys.readouterr().out
    batch, = list_backups(standards)
    manifest = json.loads(batch.manifest_path.read_text(encoding="utf-8"))
    assert manifest["empty_baseline"] is True
    assert manifest["part_id"] == "first build"
    assert all(entry == {"exists": False, "sha256": None, "source_path": str(path)}
               for (kind, path), entry in zip(backup.library_paths(standards).items(),
                                              manifest["files"].values(), strict=True))
    paths = _write_pair(standards)
    assert main(["restore-backup", str(batch.batch_dir)]) == 0
    assert all(not path.exists() for path in paths.values())


def test_paired_backup_hashes_and_complete_restore(workspace):
    _, standards = workspace
    sources = _write_pair(standards)
    expected = {kind: path.read_bytes() for kind, path in sources.items()}
    batch = create_backup("CHIP_0603", standards)
    data = json.loads(batch.manifest_path.read_text(encoding="utf-8"))
    assert data["empty_baseline"] is False
    for kind, path in sources.items():
        assert data["files"][kind] == {"exists": True, "sha256": sha256(expected[kind]).hexdigest(),
                                       "source_path": str(path)}
        assert (batch.batch_dir / path.name).read_bytes() == expected[kind]
        path.write_bytes(b"new")
    restore_backup(batch.batch_dir, standards)
    assert {kind: path.read_bytes() for kind, path in sources.items()} == expected


def test_partial_baseline_retention_and_corrupt_backup(workspace):
    _, standards = workspace
    sources = _write_pair(standards)
    sources["pcb"].unlink()
    old = create_backup("same reason", standards)
    batch = create_backup("same reason", standards)
    assert old.batch_dir != batch.batch_dir
    assert not batch.empty_baseline
    assert prune_backups(standards, keep=1) == [old.batch_dir]
    assert list_backups(standards) == [batch]
    _write_pair(standards, b"replacement SCH", b"replacement PCB")
    restore_backup(batch.batch_dir, standards)
    assert not sources["pcb"].exists()
    assert sources["schematic"].read_bytes() == b"existing schematic"
    _write_pair(standards, b"another SCH", b"another PCB")
    (batch.batch_dir / sources["schematic"].name).write_bytes(b"damaged")
    with pytest.raises(ValueError, match="SHA256"):
        restore_backup(batch.batch_dir, standards)
    assert sources["schematic"].read_bytes() == b"another SCH"
    assert sources["pcb"].read_bytes() == b"another PCB"


def test_restore_compensates_for_second_replace_failure(workspace, monkeypatch):
    _, standards = workspace
    paths = _write_pair(standards)
    batch = create_backup("rollback", standards)
    _write_pair(standards, b"new schematic", b"new footprint")
    replace = Path.replace

    def locking_pcb(source, target):
        if source.name == "new" and target == paths["pcb"]:
            raise PermissionError("PcbLib locked")
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", locking_pcb)
    with pytest.raises(PermissionError, match="PcbLib locked"):
        restore_backup(batch.batch_dir, standards)
    assert paths["schematic"].read_bytes() == b"new schematic"
    assert paths["pcb"].read_bytes() == b"new footprint"


@pytest.mark.parametrize("family", CASES)
def test_job_round_trip_and_primitives(workspace, family):
    root, standards = workspace
    data = _spec_data(family)
    data["metadata"]["description"] = "封装 | 50%\n型号 🔧"
    data["package"]["model3d"] = {"filename": "模型.step", "offset_mm": [0.1, -0.2, 0],
                                  "rotation_deg": [0, 0, 90]}
    if family == "qfn":
        data["package"]["model3d"]["generator"] = "external_step"
        next(pin for pin in data["symbol"]["pins"] if pin["side"] == "bottom")["pin_length_mil"] = 500
    _, spec, step = _sample(workspace, family, data)
    symbol, footprint = resolve_symbol(spec, standards), resolve_footprint(spec, standards)
    payload = serialize_build_job(spec, symbol, footprint, step, standards=standards,
                                  schlib_path=root / "总库.SchLib", pcblib_path=root / "总库.PcbLib",
                                  result_path=root / "结果.txt")
    assert f"SCH_PARAM|类型|{spec.metadata.component_type}|0|0|0\n" in payload
    assert "物料编码||0|0|0\n" in payload and data["metadata"]["description"].split(" | ")[0] in payload
    assert "物料名称" not in payload
    assert "%007C" in payload and "%0025" in payload
    job = parse_build_job(payload)
    assert job.to_text() == payload
    assert job.fields_for("SCH_COMP")[0][3] == data["metadata"]["description"]
    assert job.fields_for("SCH_COMP")[0][-3:] == (True, 11599871, 128)
    assert job.fields_for("META")[0][1] == str(root / "总库.SchLib")
    params = {name: (value, visible, x, y) for name, value, visible, x, y in job.fields_for("SCH_PARAM")}
    assert list(params) == standards.schematic.required_parameters
    assert params["参数"] == (spec.metadata.parameter_detail, False, 0, 0)
    assert {name for name, (_, visible, _, _) in params.items() if visible} == {"Designator", "Comment", "规格型号"}
    body_left, body_bottom, _, body_top = job.fields_for("SCH_COMP")[0][5:9]
    assert params["Designator"][2:] == (body_left, body_top + 300)
    assert params["Comment"][2:] == (body_left, body_top + 160)
    bottom_ends = [y for _, _, _, y, _, angle, _, _ in job.fields_for("SCH_PIN") if angle == 270]
    assert params["规格型号"] == (spec.metadata.mpn, True, body_left,
                                min(bottom_ends) - 160 if bottom_ends else body_bottom - 180)
    assert job.fields_for("PCB_LAYER_PAIR") == (("Mechanical13", "Mechanical12", "Assembly"),
                                                ("Mechanical15", "Mechanical14", "Courtyard"))
    pins = job.fields_for("SCH_PIN")
    assert all(fields[2] % 100 == fields[3] % 100 == 0 for fields in pins)
    assert {fields[0] for fields in pins} == {pin.designator for pin in symbol.pins}
    assert set(fields[5] for fields in pins) == ({180, 0} if family == "chip" else {0, 90, 180, 270})
    pads = job.fields_for("PCB_PAD")
    flags = job.fields_for("PCB_PAD_FLAGS")
    assert len(pads) == len(footprint.pads) == CASES[family]["contacts"]
    for fields, pad in zip(pads, footprint.pads, strict=True):
        assert fields[1] == Decimal(f"{pad.x_mm:.4f}")
        assert fields[6] == pad.layer
    track_count = sum(map(len, (footprint.silkscreen, footprint.assembly,
                                footprint.courtyard, footprint.reference_outline)))
    assert len(job.fields_for("PCB_TRACK")) == track_count
    assert len(job.fields_for("PCB_ARC")) == 1
    model, = job.fields_for("PCB_3D_STEP")
    assert model[:2] == (str(step), "Mechanical13")
    assert model[-1] is True
    fills = job.fields_for("PCB_FILL")
    if family == "qfn":
        assert model[2:5] == (Decimal("0.1000"), Decimal("-0.2000"), 0)
        assert model[6:9] == (0, 0, 90)
        assert len(fills) == 4
        assert all(fields[0] == "TopPaste" for fields in fills)
        ep = next(index for index, fields in enumerate(pads) if fields[0] == "EP")
        assert flags[ep] == (ep + 1, True, True, False)
    else:
        assert model[2:5] == model[6:9] == (0, 0, 0)
        assert not fills
    if family == "pin_header":
        assert model[5] == Decimal("5.5000")
        assert all(fields[6:8] == ("MultiLayer", Decimal("1.1551")) for fields in pads)
        assert all(fields[1:] == (True, True, False) for fields in flags)


@pytest.mark.parametrize("multipart", [False, True])
def test_symbol_part_job_and_saved_report(workspace, multipart):
    _, standards = workspace
    path, spec, _ = _sample(workspace, data=_multipart_spec_data() if multipart else _spec_data("chip"))
    result = build_ad_component(path, standards, dry_run=True)
    payload = result.job_path.read_text(encoding="utf-8-sig")
    job = parse_build_job(payload)
    assert job.to_text() == payload
    pins = job.fields_for("SCH_PIN")
    if multipart:
        symbol = resolve_symbol(spec, standards)
        assert job.fields_for("SCH_PART") == tuple(
            (p.part_id, -p.body_width_mil / 2, -p.body_height_mil / 2,
             p.body_width_mil / 2, p.body_height_mil / 2) for p in symbol.parts
        )
        assert all(len(pin) == 9 and type(pin[8]) is int for pin in pins)
        assert [pin[8] for pin in pins] == [1, 2, 2, 2, 2, 2]
        first = next(line for line in payload.splitlines() if line.startswith("SCH_PIN|"))
        mixed = payload.replace(first + "\n", first.rsplit("|", 1)[0] + "\n", 1)
        assert parse_build_job(mixed).fields_for("SCH_PIN")[0] == pins[0][:8]
    else:
        assert not job.fields_for("SCH_PART")
        assert "SCH_COMP|CHIP_0603|R|CHIP_0603|Geometry test fixture|CHIP_0603|-900|-200|900|200|1|11599871|128\n" in payload
        assert "SCH_PARAM|规格型号|CHIP_0603|1|-900|-380\n" in payload
        assert pins == (
            ("1", "Pin 1", -1100, 0, 200, 180, "passive", False),
            ("2", "Pin 2", 1100, 0, 200, 0, "passive", False),
        )

    fixture = Path(__file__).with_name("fixtures") / "ad23_sot23_6"
    saved = SimpleNamespace(schlib_path=fixture / "Common.SchLib", pcblib_path=fixture / "Common.PcbLib")
    report = {"PART_ID": spec.part_id, "SCH_COMPONENT": spec.symbol.name,
              "PCB_COMPONENT": spec.package.footprint_name}
    for key, record in (
        ("SCH_PARAMS", "SCH_PARAM"), ("SCH_PINS", "SCH_PIN"), ("PCB_PADS", "PCB_PAD"),
        ("PCB_TRACKS", "PCB_TRACK"), ("PCB_ARCS", "PCB_ARC"), ("PCB_FILLS", "PCB_FILL"),
        ("PCB_STEP_BODIES", "PCB_3D_STEP"),
    ):
        report[key] = str(len(job.fields_for(record)))
    if multipart:
        for wrong_report in (report, report | {"SCH_PARTS": "1"}):
            with pytest.raises(BuildError, match="SCH_PARTS: expected '2'"):
                runner._check_outputs(saved, payload, wrong_report)
        report["SCH_PARTS"] = "2"
    runner._check_outputs(saved, payload, report)


@pytest.mark.parametrize(("old", "new", "error"), [
    (r"^SCH_PART\|2\|.*\n", "", "SCH_PART IDs"),
    (r"^SCH_PART\|2\|", "SCH_PART|1|", "SCH_PART IDs"),
    (r"^SCH_PART\|2\|", "SCH_PART|3|", "SCH_PART IDs"),
    (r"^(SCH_PIN\|2\|.*)\|2$", r"\1|0", "SCH_PIN .* outside"),
    (r"^(SCH_PIN\|2\|.*)\|2$", r"\1|3", "SCH_PIN .* outside"),
])
def test_job_rejects_invalid_symbol_part_records(workspace, old, new, error):
    _, standards = workspace
    path, _, _ = _sample(workspace, data=_multipart_spec_data())
    result = build_ad_component(path, standards, dry_run=True)
    payload = result.job_path.read_text(encoding="utf-8-sig")
    invalid, count = re.subn(old, new, payload, flags=re.MULTILINE)
    assert count == 1
    with pytest.raises(ValueError, match=error):
        parse_build_job(invalid)


def test_build_ad_dry_run(workspace, monkeypatch, capsys):
    root, standards = workspace
    path, _, step = _sample(workspace)
    configured = _write_pair(standards)
    monkeypatch.setattr(runner, "_run_ad23", lambda *args: pytest.fail("dry-run launched AD23"))
    assert main(["build-ad", str(path), "--dry-run", "--skip-3d", "--timeout", "2"]) == 0
    out = capsys.readouterr().out
    job_dir, = (root / "tmp" / "ad23_jobs").iterdir()
    job_path = job_dir / "job.txt"
    assert str(job_path) in out
    assert job_path.read_bytes().startswith(b"\xef\xbb\xbfMETA|")
    assert parse_build_job(job_path.read_text(encoding="utf-8-sig")).fields_for("PCB_3D_STEP")[0][0] == str(step)
    assert {"job.txt", "run_job_config.pas", "ad23_builder.PrjScr", "ad23_builder.pas"} == {
        artifact.name for artifact in job_dir.iterdir()
    }
    config = (job_dir / "run_job_config.pas").read_text(encoding="ascii")
    assert "JOB_FILE_PATH" in config and "RESULT_FILE_PATH" in config and str(job_path) in config
    project = (job_dir / "ad23_builder.PrjScr").read_text(encoding="utf-8-sig")
    assert re.findall(r"(?m)^DocumentPath=(.+)$", project) == ["ad23_builder.pas"]
    script = (job_dir / "ad23_builder.pas").read_text(encoding="ascii")
    assert script.startswith(config + "\n")
    for token in ("procedure RunBuildJob", "eMechanical13", "eMechanical15", "Doc.SetFileName(Path)",
                  "Doc.DoFileSave('')", "ModelFactory_FromFilename", "Model.Embed := True",
                  "Model.GetDataSize", "PasteMaskExpansionValid", "BuildFailed : Boolean",
                  "function RequireBuild(Condition : Boolean; Reason : String) : Boolean",
                  "MECH_PAIR_STATUS", "Board.LayerStack.LayerObject", "Comp.Name := Name;",
                  "SameText(Comp.Name, Name)", "Lib.RegisterComponent(Comp);",
                  "Comp.AddPCBObject(Obj);", "PCBM_BoardRegisteration, Obj.I_ObjectAddress"):
        assert token in script
    assert not re.search(r"\braise\b", script, re.IGNORECASE)
    for params in re.findall(r"(?m)^(?:procedure|function) \w+\(([^)]*)\)", script):
        assert all(":" in group for group in params.split(";"))
    assert "Board.AddPCBObject" not in script and "Comp.Pattern" not in script
    assert all(f"AddFootprintObject(Comp, {item});" in script for item in ("Pad", "Track", "Arc", "Fill", "Body"))
    assert configured["schematic"].read_bytes() == b"existing schematic"
    assert configured["pcb"].read_bytes() == b"existing footprint"
    assert not list_backups(standards)


def test_ad23_launcher_qualifies_procedure_with_script_unit(workspace, monkeypatch):
    root, standards = workspace
    path, _, _ = _sample(workspace, "sot23")
    result = build_ad_component(path, standards, dry_run=True)
    exe = root / "AD 23" / "X2.EXE"
    monkeypatch.setattr(runner, "os", SimpleNamespace(name="nt"))

    def launch(command, *, executable, cwd, **kwargs):
        expected = (f'"{exe}" -RScriptingSystem:RunScript(ProjectName="{result.project_path}"'
                    '|ProcName="ad23_builder.pas>RunBuildJob")')
        assert command == expected
        assert executable == str(exe) and cwd == exe.parent
        result.result_path.write_text("STATUS=OK\nSTEP=complete\n", encoding="ascii")
        return SimpleNamespace(poll=lambda: 0)

    monkeypatch.setattr(runner.subprocess, "Popen", launch)
    assert runner._run_ad23(exe, result, timeout_sec=2)["STATUS"] == "OK"


def test_ad23_script_preserves_desktop_verified_call_order():
    script = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_text(encoding="ascii")
    assert not re.search(r"\bPublished\s*:\s*Boolean\b", script, re.IGNORECASE)
    assert "WasPublished := RenameFile(Pending, ResultPath);" in script
    assert not re.search(r"\bComp\.[XY]Location\b", script, re.IGNORECASE)

    step = script.split("procedure AddFootprintStep(", 1)[1].split("procedure VerifyFootprint(", 1)[0]
    assert not re.search(r"\bBody\.(?:Identifier|BodyProjection|BodyOpacity3D)\s*:=", step, re.IGNORECASE)
    step_calls = (
        "Body.ModelFactory_FromFilename(StepPath, True)", "Model.Embed := True;",
        "Model.SetState(RX, RY, RZ, DZ);", "Body.Model := Model;", "Body.SetState_FromModel;",
        "Body.MoveByXY(Comp.X + DX, Comp.Y + DY);", "AddFootprintObject(Comp, Body);",
    )
    positions = [step.index(call) for call in step_calls]
    assert positions == sorted(positions)

    footprint = script.split("procedure UpsertFootprint(", 1)[1].split("function ReopenPcbLibrary(", 1)[0]
    loop = re.search(r"(?ms)^    while I < Job\.Count do\n    begin\n(.*?)^    end;", footprint)
    assert loop is not None
    assert all(f"AddFootprint{kind}(" in loop[1] for kind in ("Pad", "Track", "Arc", "Fill", "Region", "Step"))
    register = "Lib.RegisterComponent(Comp);"
    activate = "Lib.CurrentComponent := Comp;"
    assert footprint.count(register) == footprint.count(activate) == 1
    assert loop.end() < footprint.index(register) < footprint.index(activate)
    build = script.split("procedure BuildFootprint(", 1)[1].split("procedure ReadBatchFootprint(", 1)[0]
    assert build.index("UpsertFootprint(") < build.index("BuildStep := 'PCB save'")


def test_ad23_script_skips_indexed_access_for_existing_mechanical_pairs():
    script = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_text(encoding="ascii")
    assert not re.search(r"\bPairs\s*\.\s*LayerPair\s*\[", script, re.IGNORECASE)

    setter, configure = script.split("function SetPairKind(", 1)[1].split("procedure ConfigurePair(", 1)
    existing = re.search(r"if PairIndex < 0 then\s+begin\s+Result := 'existing_pair';\s+Exit;\s+end;", setter)
    assert existing is not None
    assert existing.end() < setter.index("Pairs.LayerPairKind[PairIndex]")
    assert "Pairs.LayerPairKind[PairIndex] := Kind;" in setter

    configure = configure.split("function FindFootprint(", 1)[0]
    assert re.search(r"PairIndex := -1;\s+PairAction := 'existing';\s+if not Pairs\.PairDefined\(A, B\) then",
                     configure)
    assert configure.index("PairIndex := Pairs.AddPair(A, B);") < configure.index(
        "Status := SetPairKind(Pairs, PairIndex, Kind);")


def test_ad23_script_reuses_default_symbol_and_verifies_single_entry():
    script = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_text(encoding="ascii")
    assert "sch:deletecomponentfromlibrary" not in script.casefold()

    symbol = script.split("procedure UpsertSymbol(", 1)[1].split("procedure BuildSymbol(", 1)[0]
    build, reopen = symbol.split("procedure VerifySavedSymbol(", 1)
    reuse = re.search(r"(?ms)^    if IsNew then\n    begin\n(.*?)^    end;", build)
    assert reuse is not None
    assert "Old := FindSymbol(Lib, 'Component_1', False);" in reuse[1]
    assert "Comp := Old;" in reuse[1] and "ReuseDefault := True;" in reuse[1]
    assert "Lib.RemoveSchComponent" not in reuse[1]
    assert reuse.end() < build.index("Comp.LibReference := Name;")
    assert build.count("Lib.AddSchComponent(Comp);") == 1
    assert re.search(r"if not ReuseDefault then\s+begin\s+Lib\.AddSchComponent\(Comp\);", build)

    assert "Comp := FindSymbol(Lib, Name, IsNew);" in reopen
    lookup = script.split("function FindSymbol(", 1)[1].split("function SchPrimitiveCount(", 1)[0]
    assert "CompCount := CompCount + 1;" in lookup
    assert re.search(r"if OnlySymbol then\s+if not RequireBuild\(CompCount = 1,", lookup)


def test_ad23_script_builds_and_verifies_native_symbol_parts():
    script = (runner.SCRIPTS / runner.SCRIPT_UNIT).read_text(encoding="ascii")
    symbol = script.split("procedure UpsertSymbol(", 1)[1].split("procedure BuildSymbol(", 1)[0]
    assert re.search(r"if PartCount > 1 then\s+for P := 2 to PartCount do Comp\.AddPart;", symbol)
    assert symbol.index("Comp.AddPart;") < symbol.index("Comp.CurrentPartID := 1;")
    assert "Frame.OwnerPartId := StrToInt(Fields[1]);" in symbol
    assert "SchPrimitiveCount(Comp, eRectangle) = ExpectedRects" in symbol
    assert "if PartCount > 1 then Report.Add('SCH_PARTS=' + IntToStr(PartCount));" in symbol
    assert "if Fields.Count >= 10 then PartId := StrToInt(Fields[9]);" in script
    assert "Pin.OwnerPartId := PartId;" in script
    assert "(Key = 'SCH_PART')" in script.split("procedure UpsertFootprint(", 1)[1]


def test_missing_step_dry_run_skips_freecad(workspace, capsys):
    path, _, step = _sample(workspace)
    step.unlink()
    assert main(["build-ad", str(path), "--dry-run"]) == 1
    assert "STEP not found" in capsys.readouterr().err


def test_job_rejects_missing_pad_flags(workspace):
    _, standards = workspace
    path, _, _ = _sample(workspace)
    result = build_ad_component(path, standards, dry_run=True)
    lines = result.job_path.read_text(encoding="utf-8-sig").splitlines()
    payload = "\n".join(line for line in lines if not line.startswith("PCB_PAD_FLAGS|1|"))
    with pytest.raises(ValueError, match="PCB_PAD_FLAGS"):
        parse_build_job(payload)


def test_result_reports_native_error_context(tmp_path):
    report = tmp_path / "result.txt"
    report.write_text("STATUS=ERROR\nSTEP=PCB upsert\nERROR=Import failed for %6A21%578B.step\n", encoding="ascii")
    with pytest.raises(BuildError, match="PCB upsert.*Import failed"):
        runner._result_report(report)
    report.write_text("STATUS=OK\nSTEP=PCB save\n", encoding="ascii")
    with pytest.raises(BuildError, match="did not report a completed build"):
        runner._result_report(report)


@pytest.fixture
def native_stub(workspace, monkeypatch):
    root, standards = workspace
    exe = root / "X2.EXE"
    exe.touch()
    monkeypatch.setenv(standards.tools.ad23.env_var, str(exe))
    monkeypatch.setattr(runner, "_check_outputs", lambda *args: None)

    def save_candidates(executable, result, timeout):
        assert executable == exe
        assert result.schlib_path.read_bytes() == b"existing schematic"
        assert result.pcblib_path.read_bytes() == b"existing footprint"
        assert len(list_backups(standards)) == 1
        result.schlib_path.write_bytes(b"new schematic")
        result.pcblib_path.write_bytes(b"new footprint")
        return {"STATUS": "OK"}

    monkeypatch.setattr(runner, "_run_ad23", save_candidates)


def test_live_build_stages_until_r6_is_available(workspace, native_stub):
    _, standards = workspace
    path, _, _ = _sample(workspace)
    paths = _write_pair(standards)
    result = build_ad_component(path, standards, skip_3d=True)
    assert result.backup and not result.published
    assert result.schlib_path.read_bytes() == b"new schematic"
    assert result.pcblib_path.read_bytes() == b"new footprint"
    assert paths["schematic"].read_bytes() == b"existing schematic"
    assert paths["pcb"].read_bytes() == b"existing footprint"


@pytest.mark.parametrize("passes", [True, False])
def test_publish_requires_r6_and_rolls_back_pair(workspace, native_stub, passes):
    _, standards = workspace
    path, _, _ = _sample(workspace)
    paths = _write_pair(standards)

    def audit(spec, written, batch, rules):
        assert written == paths and rules is standards
        assert spec.part_id == batch.part_id
        assert written["schematic"].read_bytes() == b"new schematic"
        assert written["pcb"].read_bytes() == b"new footprint"
        assert (batch.batch_dir / written["schematic"].name).read_bytes() == b"existing schematic"
        return passes

    if passes:
        assert build_ad_component(path, standards, verify_r6=audit).published
        assert paths["schematic"].read_bytes() == b"new schematic"
        assert paths["pcb"].read_bytes() == b"new footprint"
    else:
        with pytest.raises(BuildError, match="R6 did not pass"):
            build_ad_component(path, standards, verify_r6=audit)
        assert paths["schematic"].read_bytes() == b"existing schematic"
        assert paths["pcb"].read_bytes() == b"existing footprint"


def test_ad23_timeout_keeps_late_writes_isolated(workspace, native_stub, monkeypatch):
    root, standards = workspace
    path, _, _ = _sample(workspace)
    paths = _write_pair(standards)

    def late_script(executable, result, timeout):
        result.schlib_path.write_bytes(b"partial write")
        raise BuildError("AD23 timed out")

    monkeypatch.setattr(runner, "_run_ad23", late_script)
    with pytest.raises(BuildError, match="AD23 timed out.*job:.*backup:"):
        build_ad_component(path, standards, timeout_sec=1)
    job, = (root / "tmp" / "ad23_jobs").iterdir()
    (job / "Common.PcbLib").write_bytes(b"AD23 finished after the timeout")
    assert paths["schematic"].read_bytes() == b"existing schematic"
    assert paths["pcb"].read_bytes() == b"existing footprint"
