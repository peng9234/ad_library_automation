"""Update or verify the JSON and Markdown indexes for Datasheet/."""

import argparse
from collections import Counter
from dataclasses import dataclass
from html import escape
import json
from os import walk
from pathlib import Path, PurePosixPath
import re
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import quote


REPO_ROOT = Path(__file__).resolve().parents[1]
DATASHEET_ROOT = REPO_ROOT / "Datasheet"
JSON_INDEX = DATASHEET_ROOT / "index.json"
MARKDOWN_INDEX = DATASHEET_ROOT / "INDEX.md"
NAMING_RULES_PATH = "rules/datasheet_naming.yaml"
START_MARKER = "<!-- AUTO-INDEX:START -->"
END_MARKER = "<!-- AUTO-INDEX:END -->"


@dataclass(frozen=True)
class NamingRules:
    path_grammar: str
    naming_convention: str
    field_delimiter: str
    segment_regex: re.Pattern
    subfolder_regex: re.Pattern
    forbidden_sequences: tuple[str, ...]
    allowed_extensions: frozenset[str]
    manufacturer_slugs: dict[str, str]
    manufacturer_suffixes: tuple[str, ...]


def manufacturer_alias_key(value):
    return "".join(character for character in value.casefold() if character.isalnum())


def load_naming_rules(path=REPO_ROOT / NAMING_RULES_PATH):
    try:
        import yaml
    except ImportError as error:
        raise ValueError(
            "PyYAML is required to load datasheet naming rules. "
            "Install the project dependencies with python -m pip install -e ."
        ) from error

    try:
        config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        segment_regex = re.compile(config["segment_regex"])
        forbidden_sequences = tuple(config["forbidden_sequences"])
        manufacturer_slugs = {}
        for slug, aliases in config["manufacturer_aliases"].items():
            if (
                not segment_regex.fullmatch(slug)
                or any(sequence in slug for sequence in forbidden_sequences)
            ):
                raise ValueError(f"invalid canonical manufacturer slug {slug!r}")
            for alias in (slug, *aliases):
                key = manufacturer_alias_key(alias)
                previous_slug = manufacturer_slugs.setdefault(key, slug)
                if not key or previous_slug != slug:
                    raise ValueError(f"invalid or conflicting manufacturer alias {alias!r}")
        return NamingRules(
            path_grammar=config["path_grammar"],
            naming_convention=config["naming_convention"],
            field_delimiter=config["field_delimiter"],
            segment_regex=segment_regex,
            subfolder_regex=re.compile(config["subfolder_regex"]),
            forbidden_sequences=forbidden_sequences,
            allowed_extensions=frozenset(config["allowed_extensions"]),
            manufacturer_slugs=manufacturer_slugs,
            manufacturer_suffixes=tuple(
                f"-{suffix.casefold()}" for suffix in config["disallowed_manufacturer_suffixes"]
            ),
        )
    except (AttributeError, KeyError, TypeError, ValueError, re.error, yaml.YAMLError) as error:
        raise ValueError(f"Invalid datasheet naming rules in {path}: {error}") from error


def validate_datasheet_path(path, rules):
    """Return diagnostics for a repository-relative datasheet path."""
    path = PurePosixPath(path)
    if (
        len(path.parts) not in (3, 4)
        or path.parts[0] != DATASHEET_ROOT.name
        or path.parts[1] == ".."
    ):
        return [f"{path}: expected {rules.path_grammar}"]

    def check_field(value, field, pattern):
        if not pattern.fullmatch(value):
            violations.append(
                f"{path}: invalid {field} {value!r}. Use ASCII letters, digits, "
                "hyphens, and periods, starting and ending with a letter or digit"
            )
        for sequence in rules.forbidden_sequences:
            if sequence in value:
                violations.append(f"{path}: {field} {value!r} contains forbidden {sequence!r}")

    violations = []
    if len(path.parts) == 4:
        check_field(path.parts[2], "SubFolder", rules.subfolder_regex)

    extension = path.suffix[1:]
    if extension != extension.lower():
        violations.append(f"{path}: extension must be lowercase. Use .{extension.lower()}")
    if extension.lower() not in rules.allowed_extensions:
        allowed = ", ".join(sorted(rules.allowed_extensions))
        violations.append(f"{path}: unsupported extension {path.suffix!r}. Use one of {allowed}")

    parts = path.stem.split(rules.field_delimiter)
    if len(parts) not in (2, 3):
        violations.append(
            f"{path}: expected 2 or 3 filename fields ({rules.naming_convention}). "
            f"Use {rules.field_delimiter!r} only between fields"
        )
        return violations

    for field, value in zip(("PartNumber", "Manufacturer", "Notes"), parts):
        check_field(value, field, rules.segment_regex)
    manufacturer = parts[1]
    canonical = rules.manufacturer_slugs.get(manufacturer_alias_key(manufacturer))
    if canonical is not None and manufacturer != canonical:
        violations.append(f"{path}: non-canonical manufacturer {manufacturer!r}. Use {canonical!r}")
    elif canonical is None and manufacturer.casefold().replace(".", "-").endswith(
        rules.manufacturer_suffixes
    ):
        violations.append(f"{path}: use a short manufacturer slug without a corporate suffix")
    return violations


def discover_datasheets(datasheet_root):
    def report_walk_error(error):
        raise error

    files = []
    index_names = {JSON_INDEX.name, MARKDOWN_INDEX.name}
    for directory, _, filenames in walk(datasheet_root, onerror=report_walk_error):
        folder = Path(directory)
        for name in filenames:
            if name == ".gitkeep" or (folder == datasheet_root and name in index_names):
                continue
            files.append(folder / name)
    return sorted(files)


def validate_all_datasheets(datasheet_root=DATASHEET_ROOT, rules=None, *, files=None):
    """Return naming diagnostics for all datasheet and companion files."""
    datasheet_root = Path(datasheet_root)
    if rules is None:
        rules = load_naming_rules()
    if files is None:
        files = discover_datasheets(datasheet_root)
    return [
        violation
        for file in files
        for violation in validate_datasheet_path(file.relative_to(datasheet_root.parent), rules)
    ]


def collect_index(index, datasheet_root=DATASHEET_ROOT, *, rules=None, files=None):
    datasheet_root = Path(datasheet_root)
    if rules is None:
        rules = load_naming_rules()
    if files is None:
        files = discover_datasheets(datasheet_root)
    index["naming_convention"] = rules.naming_convention
    index["naming_rules_path"] = NAMING_RULES_PATH
    categories = index["categories"]
    category_dirs = sorted(
        (
            folder
            for folder in datasheet_root.iterdir()
            if folder.is_dir()
        ),
        key=lambda folder: (folder.name.lower(), folder.name),
    )
    known_ids = {category["id"] for category in categories}
    for folder in category_dirs:
        if folder.name not in known_ids:
            categories.append({
                "id": folder.name,
                "path": folder.relative_to(datasheet_root.parent).as_posix(),
                "name_zh": folder.name,
                "name_en": folder.name,
                "description": "",
                "keywords": [],
                "count": 0,
            })

    previous_entries = {entry["path"]: entry for entry in index["datasheets"]}
    datasheets = []
    counts = Counter()
    for file in files:
        relative_path = file.relative_to(datasheet_root.parent)
        path = relative_path.as_posix()
        category = relative_path.parts[1]
        previous = previous_entries.get(path, {})
        part_number, manufacturer = file.stem.split(rules.field_delimiter)[:2]
        datasheets.append({
            "part_number": part_number,
            "manufacturer": manufacturer,
            **previous,
            "category": category,
            "filename": file.name,
            "path": path,
            "format": file.suffix[1:],
            "size_bytes": file.stat().st_size,
            "description": previous.get("description", ""),
            "tags": previous.get("tags", []),
        })
        counts[category] += 1

    category_order = {category["id"]: order for order, category in enumerate(categories)}
    datasheets.sort(
        key=lambda entry: (
            category_order[entry["category"]],
            entry["path"].lower(),
            entry["path"],
        )
    )
    for category in categories:
        category["count"] = counts[category["id"]]
    index["datasheets"] = datasheets
    return index


def table_text(value):
    value = " ".join(value.splitlines()).strip()
    return re.sub(r"([\\|\[\]*\x60])", r"\\\1", escape(value, quote=False)) or "-"


def relative_link(label, repo_path, is_directory=False):
    path = PurePosixPath(repo_path).relative_to(DATASHEET_ROOT.name).as_posix()
    suffix = "/" if is_directory else ""
    return f"[{table_text(label)}](./{quote(path)}{suffix})"


def render_markdown_block(index):
    rows = [
        "## 分类目录",
        "",
        "| 目录路径 | 分类名称 | 适用范围与关键词 | 手册数量 |",
        "| --- | --- | --- | ---: |",
    ]
    for category in index["categories"]:
        scope = "。".join(filter(None, (
            category["description"], "、".join(category["keywords"])
        )))
        cells = (
            relative_link(category["path"] + "/", category["path"], is_directory=True),
            table_text(f'{category["name_zh"]} / {category["name_en"]}'),
            table_text(scope),
            str(category["count"]),
        )
        rows.append("| " + " | ".join(cells) + " |")

    rows.extend((
        "",
        "## 手册清单",
        "",
        "| 分类 | 器件型号 | 厂商 | 文件链接 | 说明 | 标签 |",
        "| --- | --- | --- | --- | --- | --- |",
    ))
    for entry in index["datasheets"]:
        cells = (
            table_text(entry["category"]),
            table_text(entry["part_number"]),
            table_text(entry["manufacturer"]),
            relative_link(entry["filename"], entry["path"]),
            table_text(entry["description"]),
            table_text("、".join(entry["tags"])),
        )
        rows.append("| " + " | ".join(cells) + " |")

    if not index["datasheets"]:
        rows.append("| - | 暂无收录手册 | - | 请将手册放入对应分类目录后运行索引更新脚本 | - | - |")
    return "\n".join(rows)


def update_markdown_block(markdown, block):
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines.count(START_MARKER) != 1 or lines.count(END_MARKER) != 1:
        raise ValueError("Datasheet/INDEX.md must contain one pair of AUTO-INDEX markers")
    start = lines.index(START_MARKER)
    end = lines.index(END_MARKER)
    if start >= end:
        raise ValueError("Datasheet/INDEX.md has AUTO-INDEX markers out of order")

    updated = "\n".join([*lines[:start + 1], "", block, "", *lines[end:]])
    return updated if updated.endswith("\n") else updated + "\n"


def replace_file(path, content):
    # Finish writing before replacing the index, so an interrupted write cannot
    # leave a truncated copy of the manually maintained JSON metadata.
    temporary = NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False)
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            temporary.write(content)
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check filenames and both indexes without writing.")
    mode.add_argument("--check-naming", action="store_true", help="Check filenames without writing.")
    args = parser.parse_args(argv)

    try:
        rules = load_naming_rules()
        files = discover_datasheets(DATASHEET_ROOT)
        violations = validate_all_datasheets(DATASHEET_ROOT, rules, files=files)
        if violations:
            print("\n".join(violations), file=sys.stderr)
            return 1
        if args.check_naming:
            return 0

        current_json = JSON_INDEX.read_bytes()
        current_markdown = MARKDOWN_INDEX.read_bytes()
        index = collect_index(
            json.loads(current_json.decode("utf-8")), DATASHEET_ROOT, rules=rules, files=files
        )
        expected_json = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
        expected_markdown = update_markdown_block(
            current_markdown.decode("utf-8"), render_markdown_block(index)
        )
        out_of_date = {
            path: expected
            for path, current, expected in (
                (JSON_INDEX, current_json, expected_json.encode("utf-8")),
                (MARKDOWN_INDEX, current_markdown, expected_markdown.encode("utf-8")),
            )
            if current != expected
        }
        if args.check:
            for path in out_of_date:
                print(f"Out of date: {path.relative_to(REPO_ROOT).as_posix()}", file=sys.stderr)
            return 1 if out_of_date else 0

        for path, content in out_of_date.items():
            replace_file(path, content)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
