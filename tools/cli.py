"""Inspect the workspace, validate specs and prepare component geometry."""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

from .config import (
    AUDIT_RULES_PATH,
    DESIGN_STANDARDS_PATH,
    WORKSPACE_ROOT,
    ConfigError,
    ToolPath,
    load_audit_rules,
    load_design_standards,
)

MIN_PYTHON = (3, 11)


def _info() -> int:
    standards = load_design_standards()
    rules = load_audit_rules(standards=standards)
    print("ad-library-automation | Phase 0 through Phase 3")
    print(f"Workspace: {WORKSPACE_ROOT}")
    print(f"Schematic library: {standards.library_files.schematic}")
    print(f"PCB library: {standards.library_files.pcb}")
    print(f"STEP source: {standards.library_files.models_3d}")
    print(f"Audit definitions: {len(rules.rules)} rules across R1-R6")
    return 0


def _probe_python(path: Path) -> str:
    completed = subprocess.run(
        [str(path.absolute()), "--version"],
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    version = (completed.stdout or completed.stderr).strip()
    if not re.fullmatch(r"Python \d+\.\d+\.\d+\S*", version):
        raise ValueError(f"unexpected Python version response: {version!r}")
    return version


def _check_tool(label: str, tool: ToolPath, *, probe_python: bool = False) -> bool:
    try:
        path = tool.resolve()
        if not path.is_file():
            raise FileNotFoundError(f"executable file not found: {path}")
        detail = f"{_probe_python(path)} | {path}" if probe_python else str(path)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"[FAIL] {label} ({tool.env_var}): {error}")
        return False
    print(f"[OK] {label}: {detail}")
    return True


def _check_env() -> int:
    python_ok = sys.version_info >= MIN_PYTHON
    status = "OK" if python_ok else "FAIL"
    print(f"[{status}] Python: {platform.python_version()} | {sys.executable}")
    if not python_ok:
        print("       Python 3.11 or newer is required.")

    try:
        standards = load_design_standards()
    except ConfigError as error:
        print(f"[FAIL] Design standards: {error}")
        return 1

    print(f"[OK] Design standards: {DESIGN_STANDARDS_PATH} (schema {standards.schema_version})")
    try:
        rules = load_audit_rules(standards=standards)
    except ConfigError as error:
        print(f"[FAIL] Audit rules: {error}")
        rules_ok = False
    else:
        print(f"[OK] Audit rules: {AUDIT_RULES_PATH} ({len(rules.rules)} rules, R1-R6)")
        rules_ok = True

    ad23_ok = _check_tool("AD23 executable", standards.tools.ad23)
    freecad_ok = _check_tool("FreeCAD Python", standards.tools.freecad_python, probe_python=True)
    try:
        import cadquery
    except (ImportError, OSError) as error:
        print(f"[FAIL] CadQuery: {error}")
        cadquery_ok = False
    else:
        print(f"[OK] CadQuery: {cadquery.__version__}")
        cadquery_ok = True
    return 0 if all((python_ok, rules_ok, ad23_ok, freecad_ok, cadquery_ok)) else 1


def _validate_spec(path: Path) -> int:
    from .spec import load_spec
    from .spec.geometry import resolve_footprint, resolve_symbol

    standards = load_design_standards()
    spec = load_spec(path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    symbol = resolve_symbol(spec, standards)
    print(f"[OK] {spec.part_id} | {symbol.name}: {len(symbol.pins)} pins | "
          f"{footprint.name}: {len(footprint.pads)} pads")
    return 0


def _build_3d(path: Path) -> int:
    from .model3d.builder import build_3d

    result = build_3d(path)
    for label, artifact in (("STEP", result.step_path), ("Inspection", result.metrics_path),
                            ("Mesh", result.mesh_path), ("STEP preview", result.preview_path),
                            ("PCB overlay", result.overlay_path)):
        print(f"{label}: {artifact}")
    return 0


def _build_ad(args: argparse.Namespace) -> int:
    from .ad_builder import build_ad_component

    result = build_ad_component(args.spec, load_design_standards(), dry_run=args.dry_run,
                                skip_3d=args.skip_3d, timeout_sec=args.timeout)
    print(f"Job: {result.job_path}")
    print(f"Config: {result.config_path}")
    print(f"Script project: {result.project_path}")
    if result.backup:
        print(f"Backup: {result.backup.batch_dir}")
        print(f"SchLib candidate: {result.schlib_path}")
        print(f"PcbLib candidate: {result.pcblib_path}")
        print(f"Result: {result.result_path}")
        print("Publication requires the independent R6 verifier.")
    return 0


def _backup_lib(reason: str) -> int:
    from .ad_builder import create_backup

    batch = create_backup(reason, load_design_standards())
    print(f"Backup: {batch.batch_dir}")
    print(f"Empty baseline: {str(batch.empty_baseline).lower()}")
    return 0


def _restore_backup(batch_dir: Path) -> int:
    from .ad_builder import restore_backup

    restore_backup(batch_dir, load_design_standards())
    print(f"Restored library pair from {batch_dir.resolve()}")
    return 0


def _audit(args: argparse.Namespace) -> int:
    from .auditor.engine import audit_component

    report = audit_component(args.spec, schlib=args.schlib, pcblib=args.pcblib,
                             backup_dir=args.backup_dir, output_dir=args.output_dir)
    print(f"{'PASS' if report.passed else 'FAIL'} | {len(report.rules)} rules | "
          + " | ".join(f"{severity}={count}" for severity, count in report.counts.items()))
    print(f"Audit: {report.json_path}")
    return 0 if report.passed and report.blocker_count == 0 else 1


def _publish_component(args: argparse.Namespace) -> int:
    from .auditor.publish import publish_component

    result, audit_report = publish_component(args.spec, timeout_sec=args.timeout)
    print(f"Published library pair, STEP and catalog | Backup: {result.backup.batch_dir}")
    print(f"Audit: {audit_report}")
    return 0


def _publish_library_batch(args: argparse.Namespace) -> int:
    from .auditor.publish import publish_pcb_batch, publish_sch_batch

    specs = args.spec
    if args.spec_list is not None:
        listed = (line.strip() for line in args.spec_list.read_text(encoding="utf-8-sig").splitlines())
        specs = specs + [args.spec_list.parent / line for line in listed if line and not line.startswith("#")]
    if args.command == "publish-pcb":
        backup, reports = publish_pcb_batch(specs, timeout_sec=args.timeout)
        entity = "PCB footprints"
    else:
        deletions = []
        if args.delete_symbols_file is not None:
            listed = (line.strip() for line in args.delete_symbols_file.read_text(encoding="utf-8-sig").splitlines())
            deletions = [line for line in listed if line and not line.startswith("#")]
        backup, reports = publish_sch_batch(specs, timeout_sec=args.timeout, delete_symbols=deletions)
        entity = "schematic symbols"
    print(f"Published {len(reports)} {entity} | Backup: {backup.batch_dir}")
    for report in reports:
        print(f"Audit: {report}")
    return 0


def _inspect_step(args: argparse.Namespace) -> int:
    from .model3d.builder import inspect_step

    metrics = inspect_step(args.step, mesh_path=args.mesh)
    _output_json(metrics, args.output)
    return 0 if metrics["is_valid"] else 1


def _align_step(args: argparse.Namespace) -> int:
    from .model3d.align import align_external_step, apply_alignment

    if args.bake and not args.apply:
        raise ValueError("--bake requires --apply")
    if args.output and args.output.resolve() in {args.spec.resolve(), args.step.resolve()}:
        raise ValueError("alignment JSON output must differ from the input Spec and STEP")
    report = align_external_step(args.spec, args.step, top_k=args.top_k)
    if args.apply and report["r4_ready"] and not report["ambiguous"]:
        result = apply_alignment(args.spec, args.step, report, bake=args.bake)
        report["applied"] = {"step": str(result.step_path), "inspection": str(result.metrics_path),
                             "preview": str(result.preview_path), "overlay": str(result.overlay_path),
                             "baked": args.bake}
    _output_json(report, args.output)
    return 0 if report["r4_ready"] and (not args.apply or "applied" in report) else 1


def _output_json(data: dict, output: Path | None) -> None:
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    if output is None:
        print(payload)
    else:
        output.write_text(payload + "\n", encoding="utf-8")


def _pdf_scan(args: argparse.Namespace) -> int:
    from .extractor.pdf_helper import render_page, scan_pdf

    summary = scan_pdf(args.pdf)
    output_dir = args.render_dir or args.pdf.with_name(f"{args.pdf.stem}-pages")
    summary["rendered_pages"] = [
        {"source_page": page, "png": str(render_page(args.pdf, page, output_dir / f"page-{page:04}.png",
                                                     dpi=args.dpi))}
        for page in args.render_page
    ]
    _output_json(summary, args.output)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("info", help="show the workspace and ruleset summary")
    commands.add_parser("check-env", help="validate configuration and local tool paths")
    validate = commands.add_parser("validate-spec", help="validate YAML and resolve symbol and footprint geometry")
    validate.add_argument("spec", type=Path)
    build = commands.add_parser("build-3d", aliases=["build-step"],
                                help="build and independently inspect a Spec's STEP")
    build.add_argument("spec", type=Path)
    build_ad = commands.add_parser("build-ad", help="prepare or run a native AD23 library build")
    build_ad.add_argument("spec", type=Path)
    build_ad.add_argument("--dry-run", action="store_true", help="generate job files for an existing STEP")
    build_ad.add_argument("--skip-3d", action="store_true", help="require an existing STEP")
    build_ad.add_argument("--timeout", type=float, default=120, help="seconds to wait for AD23 (default: 120)")
    backup = commands.add_parser("backup-lib", help="snapshot both libraries with one manifest")
    backup.add_argument("reason")
    restore = commands.add_parser("restore-backup", help="restore both libraries from a verified batch")
    restore.add_argument("batch_dir", type=Path)
    audit = commands.add_parser("audit", help="inspect the saved pair and execute all R1-R6 audit rules")
    audit.add_argument("spec", type=Path)
    audit.add_argument("--schlib", type=Path)
    audit.add_argument("--pcblib", type=Path)
    audit.add_argument("--backup-dir", type=Path, help="verified pre-write backup batch for R6")
    audit.add_argument("--output-dir", type=Path)
    publish = commands.add_parser("publish", help="build and release only after all audit gates pass")
    publish.add_argument("spec", type=Path)
    publish.add_argument("--timeout", type=float, default=120, help="seconds to wait for AD23 (default: 120)")
    for command, entity in (("publish-sch", "symbols"), ("publish-pcb", "footprints")):
        batch = commands.add_parser(command, help=f"publish a batch of {entity} after full R1-R6 audits")
        batch.add_argument("spec", type=Path, nargs="*")
        batch.add_argument("--spec-list", type=Path, help="UTF-8 file, one Spec path per line relative to the list")
        if command == "publish-sch":
            batch.add_argument("--delete-symbols-file", type=Path,
                               help="UTF-8 file, one obsolete symbol name per line")
        batch.add_argument("--timeout", type=float, default=300, help="seconds to wait for AD23 (default: 300)")
    inspect = commands.add_parser("inspect-step", help="measure and tessellate a STEP with FreeCAD")
    inspect.add_argument("step", type=Path)
    inspect.add_argument("--output", type=Path, help="inspection JSON file (default: stdout)")
    inspect.add_argument("--mesh", type=Path, help="write the triangle mesh separately")
    align = commands.add_parser("align-step", help="register an external STEP against a Spec")
    align.add_argument("spec", type=Path)
    align.add_argument("step", type=Path)
    align.add_argument("--top-k", type=int, default=5)
    align.add_argument("--apply", action="store_true", help="publish the verified STEP and update the Spec")
    align.add_argument("--bake", action="store_true", help="write the placement into the styled STEP")
    align.add_argument("--output", type=Path, help="alignment JSON file (default: stdout)")
    pdf = commands.add_parser("pdf-scan", help="locate datasheet evidence by physical PDF page")
    pdf.add_argument("pdf", type=Path)
    pdf.add_argument("--output", type=Path, help="summary JSON file (default: stdout)")
    pdf.add_argument("--render-page", type=int, action="append", default=[], help="1-based page to render (repeatable)")
    pdf.add_argument("--render-dir", type=Path)
    pdf.add_argument("--dpi", default=300, type=int)
    args = parser.parse_args(argv)

    try:
        match args.command:
            case "info":
                return _info()
            case "check-env":
                return _check_env()
            case "validate-spec":
                return _validate_spec(args.spec)
            case "build-3d" | "build-step":
                return _build_3d(args.spec)
            case "build-ad":
                return _build_ad(args)
            case "backup-lib":
                return _backup_lib(args.reason)
            case "restore-backup":
                return _restore_backup(args.batch_dir)
            case "audit":
                return _audit(args)
            case "publish":
                return _publish_component(args)
            case "publish-sch" | "publish-pcb":
                return _publish_library_batch(args)
            case "inspect-step":
                return _inspect_step(args)
            case "align-step":
                return _align_step(args)
            case "pdf-scan":
                return _pdf_scan(args)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
