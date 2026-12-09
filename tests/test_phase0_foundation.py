"""Verify the workspace scaffolding and the Phase 0 configuration contract."""

import sys
from pathlib import Path

import pytest
import yaml

from tools.auditor.report import RULE_IDS
from tools.cli import main
from tools.config import (
    AUDIT_RULES_PATH,
    DESIGN_STANDARDS_PATH,
    WORKSPACE_ROOT,
    AuditRules,
    ConfigError,
    DesignStandards,
    load_audit_rules,
    load_design_standards,
)

MEMORY_FILES = (
    "memory/PROJECT_GOALS.md",
    "memory/DECISIONS.md",
    "memory/CATALOG.yaml",
    "memory/LESSONS_LEARNED.md",
)
SKILLS = ("add-component", "audit-library", "update-memory")
SKILL_FILES = tuple(f".agents/skills/{name}/SKILL.md" for name in SKILLS)
GATE_FILE = ".agents/rules/core-goal-and-gate.md"


def _read_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _frontmatter(relative_path: str) -> dict:
    opening, header, body = (WORKSPACE_ROOT / relative_path).read_text(
        encoding="utf-8"
    ).split("---", maxsplit=2)
    assert not opening.strip()
    assert body.strip()
    return yaml.safe_load(header)


@pytest.mark.parametrize(
    "path",
    (
        *MEMORY_FILES,
        *SKILL_FILES,
        GATE_FILE,
        "rules/design_standards.yaml",
        "rules/audit_rules.yaml",
        "AGENTS.md",
    ),
)
def test_foundation_files_exist_and_are_nonempty(path):
    assert (WORKSPACE_ROOT / path).read_text(encoding="utf-8").strip()


@pytest.mark.parametrize(
    "path", ("datasheets/.gitkeep", "components/.gitkeep", "library/3d_models/.gitkeep")
)
def test_reserved_directories_have_placeholders(path):
    assert (WORKSPACE_ROOT / path).is_file()


def test_always_on_rule_frontmatter():
    assert _frontmatter(GATE_FILE) == {"trigger": "always_on"}


@pytest.mark.parametrize("skill_name, path", tuple(zip(SKILLS, SKILL_FILES)))
def test_workspace_skill_frontmatter(skill_name, path):
    header = _frontmatter(path)
    assert header["name"] == skill_name
    assert isinstance(header["description"], str) and header["description"].strip()


def test_design_standards_yaml_and_typed_loading():
    raw = _read_yaml(DESIGN_STANDARDS_PATH)
    standards = load_design_standards()
    assert isinstance(standards, DesignStandards)
    assert standards.model_dump() == raw
    assert standards.schema_version == 1
    assert standards.library_files.backups == "library/backups"
    assert standards.schematic.grid_mil == 100
    assert standards.schematic.default_pin_length_mil == 200
    assert standards.schematic.required_parameters == [
        "Designator", "Comment", "Description", "类型", "物料编码", "参数", "规格型号", "封装", "厂家",
        "是否空贴", "Datasheet",
    ]
    assert standards.schematic.visible_parameters == ["Designator", "Comment", "规格型号"]
    assert standards.schematic.allow_empty_parameters == ["物料编码", "参数"]
    assert standards.schematic.component_types == {
        "R:普通电阻": "R", "R:检流电阻": "R", "R:NTC电阻": "R",
        "C:贴片电容": "C", "C:铝电解电容": "C", "C:钽电容": "C",
        "L:电感": "L", "L:磁珠": "L", "D:二极管": "D",
        "Q:三极管": "Q", "Q:场效应管": "Q", "U:集成电路": "U",
        "F:保险丝": "F", "P:连接器": "P", "X:晶振": "X", "S:开关": "S",
    }
    assert standards.schematic.dnp_values == ["否", "是"]
    assert standards.schematic.default_dnp == "否"
    assert standards.schematic.body_style.model_dump() == {
        "is_solid": True, "fill_color_bgr": 11599871, "fill_color_hex": "#FFFFB0",
        "line_color_bgr": 128, "line_color_hex": "#800000",
    }
    assert standards.pcb.process.min_copper_clearance_mm == 0.127
    assert standards.pcb.mechanical_layers.layer_pairs.assembly_3d.top == 13
    assert standards.pcb.land_pattern.ipc_nominal.density == "B"


def test_audit_rules_yaml_has_unique_ids_and_all_categories():
    raw = _read_yaml(AUDIT_RULES_PATH)
    rules = load_audit_rules()
    assert isinstance(rules, AuditRules)
    assert rules.model_dump() == raw
    rule_ids = {rule.id for rule in rules.rules}
    assert len(rule_ids) == len(rules.rules) == len(RULE_IDS) == 44
    assert rule_ids == set(RULE_IDS)
    assert next(rule.severity for rule in rules.rules if rule.id == "R2-SCH-007") == "BLOCKER"
    assert {rule_id.split("-")[0] for rule_id in rule_ids} == {
        "R1", "R2", "R3", "R4", "R5", "R6"
    }


def test_catalog_matches_design_standards():
    catalog = _read_yaml(WORKSPACE_ROOT / "memory" / "CATALOG.yaml")
    standards = load_design_standards()
    assert type(catalog["schema_version"]) is int
    assert catalog["schema_version"] == 1
    assert catalog["library_files"] == standards.library_files.model_dump(exclude={"backups"})
    assert isinstance(catalog["components"], list)
    identities = set()
    for component in catalog["components"]:
        identity = (component["category"], component["part_id"])
        assert identity not in identities
        identities.add(identity)
        assert component["spec"] == f"components/{identity[0]}/{identity[1]}/spec.yaml"
        assert component["blocker_count"] == 0


def test_audit_rules_reject_duplicate_ids(tmp_path):
    data = _read_yaml(AUDIT_RULES_PATH)
    data["rules"].append(data["rules"][0].copy())
    path = tmp_path / "audit_rules.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ConfigError, match="duplicate audit rule IDs"):
        load_audit_rules(path)


def test_audit_rules_reject_unknown_threshold(tmp_path):
    data = _read_yaml(AUDIT_RULES_PATH)
    data["rules"][0]["threshold_ref"] = "pcb.process.unknown_threshold"
    path = tmp_path / "audit_rules.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ConfigError, match="R1-SPEC-001 references unknown threshold"):
        load_audit_rules(path)


def test_design_standards_reject_duplicate_yaml_keys(tmp_path):
    path = tmp_path / "design_standards.yaml"
    path.write_text("schema_version: 1\nschema_version: 2\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="expected a unique string key"):
        load_design_standards(path)


def test_cli_info(capsys):
    assert main(["info"]) == 0
    output = capsys.readouterr().out
    assert "ad-library-automation | Phase 0" in output
    assert "R1-R6" in output


def test_cli_check_env_with_configured_overrides(tmp_path, monkeypatch, capsys):
    standards = load_design_standards()
    ad23 = tmp_path / "X2.EXE"
    ad23.touch()
    monkeypatch.setenv(standards.tools.ad23.env_var, str(ad23))
    monkeypatch.setenv(standards.tools.freecad_python.env_var, sys.executable)
    assert main(["check-env"]) == 0
    output = capsys.readouterr().out
    assert "[OK] AD23 executable" in output
    assert "[OK] FreeCAD Python" in output

    monkeypatch.setenv(standards.tools.ad23.env_var, str(tmp_path / "missing.exe"))
    assert main(["check-env"]) == 1
    assert "[FAIL] AD23 executable" in capsys.readouterr().out
