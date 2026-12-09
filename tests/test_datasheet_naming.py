import json
import subprocess
import sys

import pytest

from scripts import update_datasheet_index as updater


@pytest.fixture(scope="module")
def naming_rules():
    return updater.load_naming_rules()


@pytest.mark.parametrize(
    "relative_path",
    [
        "MCU_SoC/STM32H723VGT6_ST.pdf",
        "Interface_Comm/HUSB253_Hynetek_Product-Brief.pdf",
        "Other/LKD3576/LKD3576_Lingdi_Pinmux-V1.0.xlsx",
        "Other/LKD3576/RK3576_Rockchip_Hardware-Design-Guide-V1.3-CN.pdf",
        "Protection_ESD/0452-Series_Littelfuse.pdf",
        "Discrete_Passive/AGM1030MBP_AGM.pdf",
        "Connector_Electromechanical/YXT-BB10-24S-02_YXT.pdf",
        "Other/A4_Unknown.txt",
        "Other/P1_NewBrand.pdf",
    ],
)
def test_valid_datasheet_names(relative_path, naming_rules):
    assert updater.validate_datasheet_path(f"Datasheet/{relative_path}", naming_rules) == []


@pytest.mark.parametrize(
    ("relative_path", "diagnostic"),
    [
        ("Power/TPS5430.pdf", "expected 2 or 3 filename fields"),
        ("Power/TPS5430_TI_App_Note.pdf", "expected 2 or 3 filename fields"),
        ("Power/TPS 5430_TI.pdf", "invalid PartNumber"),
        ("Power/TPS5430_TI_应用笔记.pdf", "invalid Notes"),
        ("Power/TPS5430_TI.PDF", "extension must be lowercase"),
        ("Power/TPS5430_TI.zip", "unsupported extension"),
        ("Power/TPS--5430_TI.pdf", "contains forbidden '--'"),
        ("Power/TPS5430_TI_Rev..1.pdf", "contains forbidden '..'"),
        ("Power/P1_YXC-Crystal-Oscillators.pdf", "Use 'YXC'"),
        ("Power/P1_R-O.pdf", "Use 'RO'"),
        ("Power/P1_VISHAY.pdf", "Use 'Vishay'"),
        ("Power/P1_TECH-PUBLIC.pdf", "Use 'TechPublic'"),
        ("Power/P1_T.E.C.H.P.U.B.L.I.C.pdf", "Use 'TechPublic'"),
        ("Power/P1_上海临滴科技.pdf", "Use 'Lingdi'"),
        ("Power/P1_NewBrand-Microelectronics.pdf", "manufacturer slug without a corporate suffix"),
        ("Power/P1_.pdf", "invalid Manufacturer"),
        ("Power/TPS5430_Unknown_App+Note.pdf", "invalid Notes"),
        ("Connector_Electromechanical/JST_GH_Series_JST.pdf", "expected 2 or 3 filename fields"),
        ("Other/Board_A/P1_TI.pdf", "invalid SubFolder"),
        ("Other/Board A/P1_TI.pdf", "invalid SubFolder"),
        ("Other/Board--A/P1_TI.pdf", "contains forbidden '--'"),
        ("Other/Board/A/P1_TI.pdf", "expected Datasheet/<Category>"),
        ("P1_TI.pdf", "expected Datasheet/<Category>"),
    ],
)
def test_invalid_datasheet_names(relative_path, diagnostic, naming_rules):
    path = f"Datasheet/{relative_path}"
    violations = updater.validate_datasheet_path(path, naming_rules)
    assert any(path in violation and diagnostic in violation for violation in violations)


@pytest.fixture
def temporary_indexes(tmp_path, monkeypatch):
    root = tmp_path / "Datasheet"
    category = root / "Power"
    category.mkdir(parents=True)
    json_index, markdown_index = root / "index.json", root / "INDEX.md"
    json_index.write_text('{"categories": [], "datasheets": []}', encoding="utf-8")
    markdown_index.write_text(
        f"# Test index\n{updater.START_MARKER}\n{updater.END_MARKER}\n", encoding="utf-8"
    )
    monkeypatch.setattr(updater, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(updater, "DATASHEET_ROOT", root)
    monkeypatch.setattr(updater, "JSON_INDEX", json_index)
    monkeypatch.setattr(updater, "MARKDOWN_INDEX", markdown_index)
    return category, json_index, markdown_index


def test_index_autopopulates_new_file_and_preserves_existing_metadata(temporary_indexes, capsys):
    category, json_index, markdown_index = temporary_indexes
    path = category / "LM5122MHX-NOPB_TI_App-Note.pdf"
    path.write_bytes(b"test document")
    initial_indexes = json_index.read_bytes(), markdown_index.read_bytes()

    assert updater.main(["--check-naming"]) == 0
    assert updater.main(["--check"]) == 1
    assert "Out of date: Datasheet/index.json" in capsys.readouterr().err
    assert (json_index.read_bytes(), markdown_index.read_bytes()) == initial_indexes

    assert updater.main([]) == 0
    index = json.loads(json_index.read_bytes())
    assert index["naming_convention"] == "<PartNumber>_<Manufacturer>[_<Notes>].<ext>"
    assert index["naming_rules_path"] == "rules/datasheet_naming.yaml"
    assert len(index["datasheets"]) == 1
    entry = index["datasheets"][0]
    assert entry["part_number"] == "LM5122MHX-NOPB"
    assert entry["manufacturer"] == "TI"
    assert entry["path"] == f"Datasheet/Power/{path.name}"

    entry.update(
        part_number="LM5122MHX/NOPB",
        description="Existing annotation",
        tags=["existing tag"],
        source={"revision": "1.0"},
    )
    json_index.write_text(json.dumps(index), encoding="utf-8")
    assert updater.main([]) == 0
    assert json.loads(json_index.read_bytes())["datasheets"] == [entry]
    assert updater.main(["--check"]) == 0


@pytest.mark.parametrize("args", [[], ["--check"], ["--check-naming"]])
def test_invalid_filenames_block_index_updates(args, temporary_indexes, capsys):
    category, json_index, markdown_index = temporary_indexes
    (category / "P1_VISHAY.pdf").touch()
    (category / "P2_TI.zip").touch()
    (category / ".gitkeep").touch()
    initial_indexes = json_index.read_bytes(), markdown_index.read_bytes()

    assert updater.main(args) == 1
    diagnostics = capsys.readouterr().err
    assert "Datasheet/Power/P1_VISHAY.pdf" in diagnostics
    assert "Use 'Vishay'" in diagnostics
    assert "Datasheet/Power/P2_TI.zip" in diagnostics
    assert ".gitkeep" not in diagnostics
    assert (json_index.read_bytes(), markdown_index.read_bytes()) == initial_indexes


@pytest.mark.parametrize("flag", ["--check-naming", "--check"])
def test_live_datasheet_index(flag):
    result = subprocess.run(
        [sys.executable, str(updater.REPO_ROOT / "scripts/update_datasheet_index.py"), flag],
        cwd=updater.REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
