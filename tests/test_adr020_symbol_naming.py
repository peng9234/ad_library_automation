"""ADR-020 naming and schematic batch rename regressions."""

from copy import deepcopy
import json
import shutil
from types import SimpleNamespace

import pytest
import yaml

from test_adr018_symbol_graphics import _saved_symbol
from test_phase1_spec_and_3d import _spec_data
from test_phase3_auditor import FIXTURE, TARGET, _install_previous, _replace, staged_ad, workspace
from tools.ad_builder import runner
from tools.ad_builder.job import JobRecord, parse_sch_batch_job, serialize_sch_batch_job
from tools.auditor import engine, publish, regression
from tools.auditor.schlib_parser import parse_schlib
from tools.config import WORKSPACE_ROOT, load_audit_rules, load_design_standards
from tools.spec import ComponentSpec, load_spec
from tools.spec.geometry import resolve_symbol
from tools.spec.naming import derive_symbol_name, is_symbol_naming_exempt, sanitize_symbol_model, symbol_name_errors


@pytest.fixture(scope="module")
def standards():
    return load_design_standards()


def _named_data(standards, part_id, mpn, name, *, comment=None, kind="U:集成电路", manufacturer="Fixture"):
    data = _spec_data("chip")
    data["part_id"] = part_id
    data["symbol"]["name"] = name
    detail = standards.schematic.parameter_detail_rules.get(kind)
    data["metadata"].update(
        designator_prefix=kind[0], component_type=kind, parameter_detail=detail.examples[0] if detail else "",
        manufacturer=manufacturer, mpn=mpn, comment=comment or mpn,
    )
    return data


def _from_data(data, standards):
    return ComponentSpec.model_validate(data, context={"standards": standards})


@pytest.mark.parametrize(("raw", "expected"), [
    ("  GH1.25-4PWB\t", "GH1.25-4PWB"),
    (" /AB/CD,EF#GH(IJ)+KL  MN/ ", "AB_CD_EF_GH_IJ_KL_MN"),
    ("__AA_/ -_BB-___ CC__", "AA-BB-CC"),
    ("()/+ #", ""),
])
def test_sanitize_symbol_model(raw, expected):
    assert sanitize_symbol_model(raw) == expected


@pytest.mark.parametrize(("part_id", "mpn", "comment", "variant", "expected"), [
    ("mps_MP4582GQVE_Z", "MP4582GQVE-Z", "MP4582GQVE_Z", None, "MP4582GQVE-Z_MPS"),
    ("LITTELFUSE_0452001_MRL", "0452001.MRL", None, None, "0452001.MRL_LITTELFUSE"),
    ("BOOMELE_GH1_25_4PWB", "GH1.25-4PWB", None, None, "GH1.25-4PWB_BOOMELE"),
    ("MURATA_NCP03XH103F05RL", "NCP03XH103F05RL", None, None, "NCP03XH103F05RL_MURATA"),
    ("SEMIMENT_ZH639D0NU_OPT1", "ZH639D0NU", None, "opt1", "ZH639D0NU-OPT1_SEMIMENT"),
    ("SEMIMENT_ZH639D0NU_OPT1_A", "ZH639D0NU", None, "opt1-a", "ZH639D0NU-OPT1-A_SEMIMENT"),
    ("JKSEMI_1032_F30A_250V", "1032", "1032-F30A-250V", None, "1032-F30A-250V_JKSEMI"),
    ("INFINEON_ISC0702NLSATMA1", "ISC0702NLS", "ISC0702NLSATMA1", None, "ISC0702NLSATMA1_INFINEON"),
    ("NEXPERIA_PTVS30VZ1UPAZ", "PTVS30VZ1UPA", "PTVS30VZ1UPAZ", None, "PTVS30VZ1UPAZ_NEXPERIA"),
])
def test_canonical_names(standards, part_id, mpn, comment, variant, expected):
    kind = "R:NTC电阻" if part_id.startswith("MURATA_") else "U:集成电路"
    spec = _from_data(_named_data(standards, part_id, mpn, expected, comment=comment, kind=kind), standards)
    assert not is_symbol_naming_exempt(spec, standards)
    assert derive_symbol_name(spec, standards, variant=variant) == expected
    assert not symbol_name_errors(spec, standards)


@pytest.mark.parametrize(("kind", "manufacturer"), [
    ("R:普通电阻", "Fixture"), ("C:贴片电容", "Fixture"), ("U:集成电路", "Common Library Reference"),
])
def test_reference_and_generic_exemptions(standards, kind, manufacturer):
    name = "Reference / 0603"
    spec = _from_data(_named_data(standards, "FIXTURE_0603", "0603", name, kind=kind,
                                 manufacturer=manufacturer), standards)
    assert is_symbol_naming_exempt(spec, standards)
    assert derive_symbol_name(spec, standards, variant="A") == name
    assert not symbol_name_errors(spec, standards)


def test_standards_reject_unknown_exemption(standards):
    data = standards.model_dump()
    data["schematic"]["symbol_naming"]["exempt_component_types"].append("R:未知")
    with pytest.raises(ValueError, match="exempt_component_types must be in component_types"):
        type(standards).model_validate(data)


@pytest.mark.parametrize(("part_id", "name", "message"), [
    ("MURATA_NCP03XH103F05RL", "MURATA_NCP03XH103F05RL", "must end with"),
    ("MURATA_NCP03XH103F05RL", "NCP03XH103F05RL_TDK", "must end with"),
    ("MURATA_NCP03XH103F05RL", "NCP/03XH103F05RL_MURATA", "using ASCII"),
    ("MURATA_NCP03XH103F05RL", "NCP(03)XH103F05RL_MURATA", "using ASCII"),
    ("MURATA_NCP03XH103F05RL", "NCP 03XH103F05RL_MURATA", "using ASCII"),
    ("MURATA_NCP03XH103F05RL_OPT1", "NCP03XH103F05RL-OPT2_MURATA", "matching the end of part_id"),
    ("MURATA_NCP03XH103F05RL_OPT1", "NCP03XH103F05RL-opt1_MURATA", "matching the end of part_id"),
    ("MU-RATA_NCP03XH103F05RL", "NCP03XH103F05RL_MURATA", "manufacturer slug"),
])
def test_invalid_names_block_spec_loading_and_r2(standards, tmp_path, part_id, name, message):
    mpn = "NCP03XH103F05RL"
    data = _named_data(standards, "MURATA_" + mpn, mpn, mpn + "_MURATA", kind="R:NTC电阻")
    spec = _from_data(data, standards)
    expected = resolve_symbol(spec, standards)
    saved = _saved_symbol(expected, standards)
    ctx = SimpleNamespace(spec=spec, standards=standards, symbol=saved, expected_symbol=expected)
    assert engine.CHECKS["R2-SCH-001"](ctx).status == "PASS"

    data["part_id"] = spec.part_id = part_id
    data["symbol"]["name"] = spec.symbol.name = saved["lib_reference"] = name
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match=f"ADR-020: .*{message}"):
        load_spec(path, standards=standards)
    outcome = engine.CHECKS["R2-SCH-001"](ctx)
    assert outcome.status == "FAIL" and message in outcome.detail
    rules = load_audit_rules(standards=standards).rules
    assert len(rules) == 44
    assert next(rule for rule in rules if rule.id == "R2-SCH-001").severity == "BLOCKER"


@pytest.fixture
def sch_job(standards, tmp_path):
    spec = _from_data(_named_data(standards, "MPS_MP4582GQVE_Z", "MP4582GQVE-Z", "MP4582GQVE-Z_MPS"), standards)

    def serialize(deletions=()):
        return serialize_sch_batch_job(
            [(spec, resolve_symbol(spec, standards))], standards=standards,
            schlib_path=tmp_path / "Common.SchLib", pcblib_name="Common.PcbLib",
            result_path=tmp_path / "result.txt", delete_symbols=deletions,
        )
    return serialize


def test_delete_job_round_trip(sch_job):
    payload = sch_job([" MPS_MP4582GQVE_Z ", "Legacy|2"])
    parsed = parse_sch_batch_job(payload)
    assert [record.key for record in parsed.records[:4]] == ["META_SCH_BATCH", "SCH_DELETE", "SCH_DELETE", "SCH_COMP"]
    assert parsed.fields_for("SCH_DELETE") == (("MPS_MP4582GQVE_Z",), ("Legacy|2",))
    assert parsed.fields_for("META_SCH_BATCH")[0][0] == 1
    assert parsed.to_text() == payload
    assert not parse_sch_batch_job(sch_job()).fields_for("SCH_DELETE")


@pytest.mark.parametrize(("names", "message"), [
    (["Old", " old "], "duplicate SCH_DELETE"), (["mp4582gqve-z_mps"], "overlaps"),
    ([" "], "non-empty"), ([None], "non-empty"),
])
def test_serialize_rejects_invalid_deletions(sch_job, names, message):
    with pytest.raises(ValueError, match=message):
        sch_job(names)


@pytest.mark.parametrize(("names", "message"), [
    (["Old", "oLD"], "duplicate SCH_DELETE"), (["mp4582gqve-z_mps"], "overlaps"),
    ([""], "non-empty"), ([" Old "], "must be stripped"),
])
def test_parse_rejects_invalid_deletions(sch_job, names, message):
    header, body = sch_job().split("\n", 1)
    deletions = "".join(JobRecord("SCH_DELETE", (name,)).to_line() + "\n" for name in names)
    with pytest.raises(ValueError, match=message):
        parse_sch_batch_job(header + "\n" + deletions + body)


def test_parse_rejects_late_delete_and_wrong_component_count(sch_job):
    payload = sch_job(["Old"])
    with pytest.raises(ValueError, match="precede the first SCH_COMP"):
        parse_sch_batch_job(payload + "SCH_DELETE|Late\n")
    with pytest.raises(ValueError, match="count differs"):
        parse_sch_batch_job(payload.replace("META_SCH_BATCH|1|", "META_SCH_BATCH|2|", 1))


def test_ad23_builder_is_ascii():
    assert (WORKSPACE_ROOT / "tools/ad_builder/scripts/ad23_builder.pas").read_bytes().isascii()


@pytest.mark.parametrize(("fault", "failed_rules"), [
    (None, set()),
    ("still_present", {"003"}),
    ("absent_from_baseline", {"003"}),
    ("overlap", {"003"}),
    ("undeclared_removal", {"003", "004", "006"}),
    ("modified_symbol", {"004"}),
    ("broken_new_link", {"006"}),
])
def test_r6_declared_removals(standards, fault, failed_rules):
    original = parse_schlib(FIXTURE / "Common.SchLib")["symbols"][TARGET]
    current = deepcopy(original)
    current["parameters"]["封装"] = TARGET
    baseline = {"Old": original, "Untouched": original}
    saved = {"New": current, "Untouched": deepcopy(original)}
    removed = {"Old"}
    if fault == "still_present":
        saved["Old"] = deepcopy(original)
    elif fault == "absent_from_baseline":
        removed.add("Missing")
    elif fault == "overlap":
        removed.add("New")
        baseline["New"] = original
    elif fault == "undeclared_removal":
        saved.pop("Untouched")
    elif fault == "modified_symbol":
        saved["Untouched"]["records"][0]["COMPONENTDESCRIPTION"] = "Unexpected edit"
    elif fault == "broken_new_link":
        current["implementations"][0]["model_name"] = "Missing"

    pcb = {"names": {TARGET}, "footprints": {TARGET: {}}}
    ctx = engine.AuditInputs(None, standards, None, FIXTURE / "Common.PcbLib", None, None, None,
                             allowed_changed_symbols={"New"}, allowed_changed_footprints=set(),
                             allowed_removed_symbols=removed, parsed_pcblib=pcb,
                             parsed_schlib={"names": set(saved), "symbols": saved})
    ctx._memo["baseline pair"] = ({"names": set(baseline), "symbols": baseline}, pcb)
    ctx._memo["spec"] = SimpleNamespace(package=SimpleNamespace(footprint_name=TARGET))
    for suffix in ("003", "004", "006"):
        outcome = regression.REGRESSION_CHECKS[f"R6-REG-{suffix}"](ctx)
        assert outcome.status == ("FAIL" if suffix in failed_rules else "PASS"), outcome.detail


@pytest.mark.parametrize("native_delete_count", ["1", "0", None])
def test_atomic_sch_batch_delete(staged_ad, monkeypatch, native_delete_count):
    w = staged_ad
    targets = _install_previous(w)
    old_name = "OLD23_6"
    old_sch = bytearray(targets["schematic"].read_bytes())
    _replace(old_sch, TARGET.encode(), old_name.encode())
    _replace(old_sch, TARGET.encode("utf-16le"), old_name.encode("utf-16le"))
    targets["schematic"].write_bytes(old_sch)
    catalog = w.root / "memory" / "CATALOG.yaml"
    catalog.parent.mkdir()
    catalog.write_text(yaml.safe_dump({"schema_version": 1, "components": [
        {"part_id": TARGET, "category": "ic", "symbol": old_name},
    ]}), encoding="utf-8")
    prior = {path: path.read_bytes() for path in (*targets.values(), catalog)}
    calls = []

    def native(executable, job, timeout_sec):
        parsed = parse_sch_batch_job(job.job_path.read_text(encoding="utf-8-sig"))
        assert parsed.fields_for("SCH_DELETE") == ((old_name,),)
        assert parse_schlib(job.schlib_path)["names"] == {old_name}
        shutil.copyfile(w.sch, job.schlib_path)
        result = {"SCH_BATCH_COUNT": "1"}
        if native_delete_count is not None:
            result["SCH_DELETE_COUNT"] = native_delete_count
        return result

    def audit(path, **kwargs):
        calls.append(path)
        assert kwargs["allowed_removed_symbols"] == {old_name}
        return engine.audit_component(path, **kwargs)

    monkeypatch.setattr(publish, "WORKSPACE_ROOT", w.root)
    monkeypatch.setattr(publish, "load_design_standards", lambda: w.standards)
    monkeypatch.setattr(runner, "_run_ad23", native)
    monkeypatch.setattr(publish, "audit_component", audit)

    if native_delete_count != "1":
        with pytest.raises(publish.PublishError, match="SCH_DELETE_COUNT"):
            publish.publish_sch_batch([w.spec], delete_symbols=[old_name])
        assert not calls
        assert all(path.read_bytes() == data for path, data in prior.items())
    else:
        batch, reports = publish.publish_sch_batch([w.spec], delete_symbols=[f" {old_name} "])
        assert calls == [w.spec] and len(reports) == 1
        assert json.loads(reports[0].read_bytes())["passed"]
        assert parse_schlib(targets["schematic"])["names"] == {TARGET}
        assert (batch.batch_dir / w.sch.name).read_bytes() == old_sch
        assert targets["pcb"].read_bytes() == prior[targets["pcb"]]
        assert [entry["symbol"] for entry in yaml.safe_load(catalog.read_bytes())["components"]] == [TARGET]
