"""Regression tests for the gated schematic-only batch publisher."""

import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import pytest
import yaml

from test_phase3_auditor import (
    FIXTURE, TARGET, _audit, _blocked, _close_pads, _edit_stream, _install_previous, _replace, _result,
    _upgrade_schematic_fixture, staged_ad, workspace,
)
from tools.ad_builder import backup, runner
from tools.ad_builder.backup import create_backup
from tools.auditor import engine, publish, regression
from tools.auditor.pcblib_parser import parse_pcblib
from tools.auditor.schlib_parser import parse_schlib
from tools.cli import main


def test_atomic_replace_retries_transient_access_denied(tmp_path, monkeypatch):
    src, dst = tmp_path / "staged", tmp_path / "library"
    src.write_bytes(b"new")
    dst.write_bytes(b"old")
    replace = backup.os.replace
    calls = []
    delays = []

    def sharing_violation(source, target):
        calls.append((Path(source), Path(target)))
        if len(calls) < 3:
            raise PermissionError("transient access denied")
        replace(source, target)

    monkeypatch.setattr(backup.os, "replace", sharing_violation)
    monkeypatch.setattr(backup.time, "sleep", delays.append)
    backup._replace_with_retry(src, dst)
    assert calls == [(src, dst)] * 3
    assert delays == [0.4, 0.4]
    assert not src.exists() and dst.read_bytes() == b"new"


@pytest.mark.parametrize("fault", [None, "undeclared_symbol", "target_footprint", "entry_set"])
def test_batch_r6_checks_declared_changes_with_shared_parses(workspace, monkeypatch, fault):
    w = workspace
    targets = _install_previous(w, with_existing=True)
    _upgrade_schematic_fixture(targets["schematic"], symbol_name="OLD23_6")
    for name in (TARGET, "OLD23_6"):
        _edit_stream(targets["schematic"], f"{name}/Data", lambda data: _replace(
            data, b"|Color=128|AreaColor=11599871|UniqueID=BQWFHCVS",
            b"|Color=128|AreaColor=11599870|UniqueID=BQWFHCVS"))
    batch = create_backup("batch_sch_update", w.standards)
    shutil.copyfile(FIXTURE / "with_existing" / w.sch.name, w.sch)
    _upgrade_schematic_fixture(w.sch)
    _upgrade_schematic_fixture(w.sch, symbol_name="OLD23_6")
    shutil.copyfile(targets["pcb"], w.pcb)
    if fault == "target_footprint":
        _edit_stream(w.pcb, f"{TARGET}/Data", _close_pads)
    old_pair = (parse_schlib(batch.batch_dir / w.sch.name), parse_pcblib(batch.batch_dir / w.pcb.name))
    new_sch, new_pcb = parse_schlib(w.sch), parse_pcblib(w.pcb)
    assert old_pair[0]["symbols"]["OLD23_6"] != new_sch["symbols"]["OLD23_6"]
    allowed = {TARGET, "OLD23_6"}
    if fault == "undeclared_symbol":
        allowed.remove("OLD23_6")
    elif fault == "entry_set":
        allowed.add("Missing")

    def unexpected_parse(*args):
        pytest.fail("the audit parsed an already cached library")

    for module in (engine, regression):
        monkeypatch.setattr(module, "parse_schlib", unexpected_parse)
        monkeypatch.setattr(module, "parse_pcblib", unexpected_parse)
    report = _audit(w, backup_dir=batch.batch_dir, allowed_changed_symbols=allowed,
                    allowed_changed_footprints=set(), parsed_schlib=new_sch, parsed_pcblib=new_pcb,
                    parsed_baseline_pair=old_pair)
    assert len(report.rules) == 44
    if fault:
        _blocked(report, {"undeclared_symbol": "R6-REG-004", "target_footprint": "R6-REG-005",
                          "entry_set": "R6-REG-003"}[fault])
    else:
        assert report.passed
        assert all(_result(report, f"R6-REG-{index:03d}").status == "PASS" for index in range(1, 7))
        assert "2 undeclared footprints" in _result(report, "R6-REG-005").detail
        assert "2 existing symbols" in _result(report, "R6-REG-006").detail


@pytest.mark.parametrize("fault", [None, "audit", "catalog_replace"])
def test_sch_batch_publish_transaction(staged_ad, monkeypatch, fault):
    w = staged_ad
    targets = _install_previous(w)
    assert targets["schematic"].read_bytes() != w.sch.read_bytes()
    catalog = w.root / "memory" / "CATALOG.yaml"
    catalog.parent.mkdir()
    shutil.copyfile(w.catalog, catalog)
    latest = w.spec.parent / "audit" / "audit_report.json"
    latest.parent.mkdir()
    latest.write_bytes(b"previous audit")
    prior = {path: path.read_bytes() for path in (*targets.values(), catalog, latest)}
    pcb_timestamp = targets["pcb"].stat().st_mtime_ns
    calls = []

    def native(executable, job, timeout_sec):
        assert job.schlib_path.read_bytes() == prior[targets["schematic"]]
        assert not job.pcblib_path.exists()
        assert job.job_path.read_text(encoding="utf-8-sig").startswith("META_SCH_BATCH|1|")
        calls.append(job)
        shutil.copyfile(w.sch, job.schlib_path)
        if fault == "audit":
            _edit_stream(job.schlib_path, f"{TARGET}/Data", lambda data: _replace(
                data, b"|Color=128|AreaColor=11599871|UniqueID=BQWFHCVS",
                b"|Color=128|AreaColor=11599870|UniqueID=BQWFHCVS"))
        return {"SCH_BATCH_COUNT": "1"}

    monkeypatch.setattr(publish, "WORKSPACE_ROOT", w.root)
    monkeypatch.setattr(publish, "load_design_standards", lambda: w.standards)
    monkeypatch.setattr(runner, "_run_ad23", native)
    if fault == "catalog_replace":
        replace = Path.replace

        def fail_catalog_replace(source, target):
            if target == catalog and source.name == "new":
                raise OSError("injected catalog replacement failure")
            return replace(source, target)

        monkeypatch.setattr(Path, "replace", fail_catalog_replace)
    if fault:
        message = "R2-SCH-007" if fault == "audit" else "injected catalog replacement failure"
        with pytest.raises(publish.PublishError, match=message):
            publish.publish_sch_batch([w.spec])
        assert {path: path.read_bytes() for path in prior} == prior
    else:
        batch, reports = publish.publish_sch_batch([w.spec])
        assert batch.part_id == "batch_sch_update"
        assert reports == [latest]
        report = json.loads(latest.read_bytes())
        assert report["passed"] and len(report["rules"]) == 44
        assert targets["schematic"].read_bytes() == w.sch.read_bytes()
        assert {entry["part_id"] for entry in yaml.safe_load(catalog.read_bytes())["components"]} == {TARGET}
        assert (batch.batch_dir / w.pcb.name).read_bytes() == prior[targets["pcb"]]
    assert len(calls) == 1
    assert targets["pcb"].read_bytes() == prior[targets["pcb"]]
    assert targets["pcb"].stat().st_mtime_ns == pcb_timestamp


def test_publish_sch_cli_combines_specs_and_list(tmp_path, monkeypatch):
    spec_list = tmp_path / "specs.txt"
    spec_list.write_text("# ADR-018\n\nfolder with spaces/spec.yaml\n", encoding="utf-8-sig")
    called = []

    deletion_list = tmp_path / "deletions.txt"
    deletion_list.write_text("  # ADR-020\n\n Old1 \nOld2\n", encoding="utf-8-sig")

    def publish_batch(paths, *, timeout_sec, delete_symbols):
        called.append((paths, timeout_sec, delete_symbols))
        return SimpleNamespace(batch_dir=tmp_path / "backup"), [tmp_path / "audit_report.json"]

    monkeypatch.setattr(publish, "publish_sch_batch", publish_batch)
    assert main(["publish-sch", "direct/spec.yaml", "--spec-list", str(spec_list), "--timeout", "45",
                 "--delete-symbols-file", str(deletion_list)]) == 0
    assert called == [([Path("direct/spec.yaml"), tmp_path / "folder with spaces/spec.yaml"], 45, ["Old1", "Old2"])]
