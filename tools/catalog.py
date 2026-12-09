"""Register a component only after a complete independent audit."""

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from tools.auditor.report import RULE_IDS, AuditReport
from tools.config import WORKSPACE_ROOT, _load_yaml


def _label(path):
    path = Path(path).resolve()
    return path.relative_to(WORKSPACE_ROOT).as_posix() if path.is_relative_to(WORKSPACE_ROOT) else str(path)


def register_catalog_entry(
    spec, audit_report: AuditReport, standards, *, catalog_path=None, source_catalog=None, archive_step=None,
):
    """Write a verified entry, optionally staging the catalog for transactional release."""
    if not audit_report.passed or audit_report.blocker_count != 0:
        raise ValueError(f"catalog registration requires all {len(RULE_IDS)} rules and zero blockers")
    if audit_report.warning_count:
        raise ValueError("catalog registration requires disposition of all warnings")
    if (audit_report.part_id, audit_report.category) != (spec.part_id, spec.category):
        raise ValueError("audit report belongs to a different component")
    if sha256(audit_report.spec_path.read_bytes()).hexdigest() != (
        audit_report.evidence.get("inputs", {}).get("spec", {}).get("sha256")
    ):
        raise ValueError("Spec changed after audit")
    if not audit_report.json_path.is_file():
        raise ValueError("audit report has not been archived")

    path = Path(catalog_path or WORKSPACE_ROOT / "memory" / "CATALOG.yaml")
    source = Path(source_catalog) if source_catalog is not None else path
    catalog = _load_yaml(source)
    if catalog.get("schema_version") != 1 or not isinstance(catalog.get("components"), list):
        raise ValueError(f"invalid catalog structure: {source}")
    step = archive_step or WORKSPACE_ROOT / standards.library_files.models_3d / spec.package.model3d.filename
    entry = {
        "category": spec.category, "part_id": spec.part_id, "manufacturer": spec.metadata.manufacturer,
        "mpn": spec.metadata.mpn, "spec": _label(audit_report.spec_path), "symbol": spec.symbol.name,
        "footprint": spec.package.footprint_name, "step": _label(step),
        "audit_report": _label(audit_report.json_path), "ruleset_version": audit_report.ruleset_version,
        "audited_on": audit_report.audited_at[:10], "blocker_count": 0,
    }
    entries = {}
    for previous in catalog["components"]:
        key = (previous["category"], previous["part_id"])
        if key in entries:
            raise ValueError(f"duplicate catalog entry: {key}")
        entries[key] = previous
    entries[spec.category, spec.part_id] = entry
    catalog["components"] = [entries[key] for key in sorted(entries)]
    # Keep the existing catalog's field documentation at the top.
    leading_comments = []
    for line in source.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            break
        leading_comments.append(line + "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False) as f:
            temporary = Path(f.name)
            f.writelines(leading_comments)
            yaml.safe_dump(catalog, f, sort_keys=False, allow_unicode=True)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path
