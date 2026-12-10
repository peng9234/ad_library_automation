"""Build, audit and publish native AD23 library releases."""

from collections.abc import Sequence
from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import mkdtemp

import olefile

from tools.ad_builder import runner
from tools.ad_builder.backup import (
    BackupBatch, _current_digest, _replace_pair, _verified_files, _write_batch, library_lock, library_paths,
)
from tools.ad_builder.job import parse_pcb_batch_job, parse_sch_batch_job, serialize_pcb_batch_job, serialize_sch_batch_job
from tools.ad_builder.runner import BuildError, build_ad_component
from tools.catalog import register_catalog_entry
from tools.config import WORKSPACE_ROOT, load_design_standards
from tools.model3d.builder import build_3d
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint, resolve_symbol
from tools.spec.schema import Model3d

from .engine import audit_component, make_r6_verifier
from .pcblib_parser import parse_pcblib
from .regression import parse_baseline_pair
from .schlib_parser import parse_schlib


class PublishError(BuildError):
    """A batch could not be published through the release gates."""


def publish_component(spec_path, *, timeout_sec=120, standards=None, catalog_path=None, output_dir=None):
    standards = standards or load_design_standards()
    spec_path = Path(spec_path).resolve()
    output = Path(output_dir).resolve() if output_dir else spec_path.parent / "audit"
    output.mkdir(parents=True, exist_ok=True)
    stage = Path(mkdtemp(prefix=f"publish-{datetime.now():%Y%m%d-%H%M%S}-", dir=output))
    catalog = Path(catalog_path or WORKSPACE_ROOT / "memory" / "CATALOG.yaml").resolve()
    staged_catalog = stage / "CATALOG.yaml"
    phase = "validate-spec"
    try:
        spec = load_spec(spec_path, standards=standards)
        resolve_footprint(spec, standards)
        resolve_symbol(spec, standards)
        phase = "build-3d"
        model_dir = stage / "models"
        model_dir.mkdir()
        archive = WORKSPACE_ROOT / standards.library_files.models_3d / spec.package.model3d.filename
        if spec.package.model3d.generator == "external_step" and archive.is_file():
            shutil.copyfile(archive, model_dir / archive.name)
        step = build_3d(spec_path, standards=standards, models_dir=model_dir, audit_dir=stage).step_path

        def stage_catalog(audited_spec, report, active_standards):
            register_catalog_entry(audited_spec, report, active_standards, catalog_path=staged_catalog,
                                   source_catalog=catalog)

        verifier = make_r6_verifier(spec_path, output_dir=stage, archive_step=step, on_pass=stage_catalog,
                                    require_warning_waivers=True)
        phase = "build-ad / R1-R6 / publish"
        result = build_ad_component(spec_path, standards, skip_3d=True, timeout_sec=timeout_sec,
                                    step_path=step, verify_r6=verifier, verify_candidate=True,
                                    publication_artifacts={archive: step, catalog: staged_catalog})
    except Exception as error:
        (stage / "publish_failure.json").write_text(
            json.dumps({"phase": phase, "error": str(error)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        raise BuildError(f"{phase}: {error}; audit evidence: {stage}") from error
    return result, stage / "audit_report.json"


def _load_batch(spec_paths, standards, *, pcb):
    if not spec_paths:
        raise PublishError("batch publication requires at least one Spec")
    entity = "footprint" if pcb else "symbol"
    parts, names = set(), set()
    entries = []
    for path in spec_paths:
        path = path.resolve()
        digest = _current_digest(path)
        spec = load_spec(path, standards=standards)
        if spec.part_id.casefold() in parts:
            raise PublishError(f"duplicate batch part ID: {spec.part_id}")
        name = spec.package.footprint_name if pcb else spec.symbol.name
        if name.casefold() in names:
            raise PublishError(f"duplicate batch {entity}: {name}")
        parts.add(spec.part_id.casefold())
        names.add(name.casefold())
        footprint = resolve_footprint(spec, standards)
        symbol = resolve_symbol(spec, standards)
        step_name = Model3d(filename=f"{name}.step").filename if pcb else spec.package.model3d.filename
        archive = WORKSPACE_ROOT / standards.library_files.models_3d / step_name
        step_digest = _current_digest(archive)
        if step_digest is None:
            raise PublishError(f"{spec.part_id}: archived STEP not found: {archive}")
        if digest != _current_digest(path):
            raise PublishError(f"Spec changed during validation: {path}")
        entries.append((path, spec, footprint if pcb else symbol, archive, digest, step_digest))
    return entries


def _batch_audit_failure(report):
    failures = [f"{rule.rule_id} ({rule.detail})" for rule in report.rules if rule.status == "FAIL"]
    failures.extend(report.errors)
    return f"{report.part_id or report.spec_path}: " + (
        "; ".join(failures) or "incomplete R1-R6 results"
    ) + f" | {report.json_path}"


def publish_sch_batch(
    spec_paths: list[Path], *, timeout_sec: float = 300, delete_symbols: Sequence[str] = (),
) -> tuple[BackupBatch, list[Path]]:
    """Publish a schematic-only update against the full existing library pair."""
    return _publish_batch(spec_paths, timeout_sec=timeout_sec, pcb=False, delete_symbols=delete_symbols)


def publish_pcb_batch(spec_paths: list[Path], *, timeout_sec: float = 300) -> tuple[BackupBatch, list[Path]]:
    """Publish a footprint-only update against the full existing library pair."""
    return _publish_batch(spec_paths, timeout_sec=timeout_sec, pcb=True)


def _publish_batch(
    spec_paths: list[Path], *, timeout_sec: float, pcb: bool, delete_symbols: Sequence[str] = (),
) -> tuple[BackupBatch, list[Path]]:
    job = backup = None
    part_id = "batch_pcb_update" if pcb else "batch_sch_update"
    changed_kind, retained_kind = ("pcb", "schematic") if pcb else ("schematic", "pcb")
    try:
        if not 0 < timeout_sec < float("inf"):
            raise PublishError("timeout must be a finite positive number")
        if pcb and delete_symbols:
            raise PublishError("SCH_DELETE is only available for publish-sch")
        standards = load_design_standards()
        entries = _load_batch(spec_paths, standards, pcb=pcb)
        targets = library_paths(standards)
        schlib, pcblib = targets["schematic"], targets["pcb"]
        executable = standards.tools.ad23.resolve().absolute()
        if not executable.is_file():
            raise PublishError(f"AD23 executable not found: {executable}")
        catalog = WORKSPACE_ROOT / "memory" / "CATALOG.yaml"
        job = runner._paths_for_job(part_id, targets)
        removed_symbols = set()
        if pcb:
            payload = serialize_pcb_batch_job(
                [(spec, footprint, archive) for _, spec, footprint, archive, _, _ in entries], standards=standards,
                pcblib_path=job.pcblib_path, result_path=job.result_path,
            )
            parsed_job = parse_pcb_batch_job(payload)
            native_counts = {"PCB_BATCH_COUNT": str(len(entries))}
            if regions := parsed_job.fields_for("PCB_REGION"):
                native_counts["PCB_REGIONS"] = str(len(regions))
            allowed_symbols = set()
            allowed_footprints = {spec.package.footprint_name for _, spec, *_ in entries}
        else:
            payload = serialize_sch_batch_job(
                [(spec, symbol) for _, spec, symbol, _, _, _ in entries], standards=standards,
                schlib_path=job.schlib_path, pcblib_name=pcblib.name, result_path=job.result_path,
                delete_symbols=delete_symbols,
            )
            parsed_job = parse_sch_batch_job(payload)
            removed_symbols = {name for (name,) in parsed_job.fields_for("SCH_DELETE")}
            native_counts = {"SCH_BATCH_COUNT": str(len(entries))}
            if removed_symbols:
                native_counts["SCH_DELETE_COUNT"] = str(len(removed_symbols))
            allowed_symbols = {spec.symbol.name for _, spec, *_ in entries}
            allowed_footprints = set()
        runner._prepare_script(job, payload)
        candidate = job.pcblib_path if pcb else job.schlib_path
        audited_sch, audited_pcb = (schlib, candidate) if pcb else (candidate, pcblib)
        changed_target, retained_target = targets[changed_kind], targets[retained_kind]
        with library_lock(standards):
            if not schlib.is_file() or not pcblib.is_file():
                raise PublishError("batch publication requires an existing SchLib and PcbLib pair")
            backup = _write_batch(part_id, standards)
            files, manifest = _verified_files(backup.batch_dir, standards)
            baseline_digests = {path: manifest[kind]["sha256"] for kind, path in targets.items()}
            shutil.copyfile(files[changed_kind], candidate)
            native = runner._run_ad23(executable, job, timeout_sec)
            mismatches = [f"{key}: expected {value}, got {native.get(key)!r}"
                          for key, value in native_counts.items() if native.get(key) != value]
            if mismatches or not olefile.isOleFile(candidate):
                detail = ", ".join(mismatches) or "candidate is not an OLE library"
                raise PublishError(f"AD23 did not save and verify the complete {changed_kind} batch: {detail}")

            inputs = {candidate: _current_digest(candidate), retained_target: baseline_digests[retained_target]}
            if _current_digest(retained_target) != inputs[retained_target]:
                raise PublishError(f"library changed since backup: {retained_target}")
            parsed_sch = parse_schlib(audited_sch)
            parsed_pcb = parse_pcblib(audited_pcb)
            parsed_baseline = parse_baseline_pair(files)

            audits, failures = [], []
            for index, (path, spec, _, archive, spec_digest, step_digest) in enumerate(entries, 1):
                audit_dir = path.parent / "audit"
                output = job.job_dir / "audits" / str(index)
                report = audit_component(
                    path, schlib=audited_sch, pcblib=audited_pcb, backup_dir=backup.batch_dir,
                    output_dir=output, standards=standards, archive_step=archive,
                    allowed_changed_symbols=allowed_symbols, allowed_changed_footprints=allowed_footprints,
                    allowed_removed_symbols=removed_symbols,
                    parsed_schlib=parsed_sch, parsed_pcblib=parsed_pcb, parsed_baseline_pair=parsed_baseline,
                )
                if not report.passed or report.blocker_count or report.warning_count:
                    failures.append(_batch_audit_failure(report))
                    continue
                inputs[path] = spec_digest
                if inputs.setdefault(archive, step_digest) != step_digest:
                    failures.append(f"{spec.part_id}: STEP changed during validation: {archive}")
                for evidence in report.evidence["inputs"].values():
                    audited_path, digest = Path(evidence["path"]), evidence.get("sha256")
                    if digest is None or inputs.setdefault(audited_path, digest) != digest:
                        failures.append(f"{spec.part_id}: audit input changed: {audited_path}")
                audits.append((spec, report, audit_dir, archive))
            if failures:
                raise PublishError("R1-R6 release audit failed:\n" + "\n".join(failures))

            staged_catalog = job.job_dir / catalog.name
            catalog_digest = _current_digest(catalog)
            changes = {changed_target: candidate}
            reports = []
            for spec, report, audit_dir, archive in audits:
                archived = audit_dir / job.job_dir.name
                shutil.copytree(report.output_dir, archived)
                report.output_dir = archived
                register_catalog_entry(spec, report, standards, catalog_path=staged_catalog, archive_step=archive,
                                       source_catalog=staged_catalog if staged_catalog.exists() else catalog)
                changes.update({audit_dir / source.name: source for source in report.output_dir.iterdir()
                                if source.is_file()})
                reports.append(audit_dir / report.json_path.name)
            changes[catalog] = staged_catalog
            artifact_digests = {target: _current_digest(source) for target, source in changes.items()
                                if target != changed_target}
            if None in artifact_digests.values():
                raise PublishError("publication artifact is missing")

            if _verified_files(backup.batch_dir, standards)[1] != manifest:
                raise PublishError("paired backup manifest changed during audit")
            for path, digest in (inputs | baseline_digests | {catalog: catalog_digest}).items():
                if _current_digest(path) != digest:
                    raise PublishError(f"publication input changed after validation: {path}")

            def verify_written():
                if _current_digest(changed_target) != inputs[candidate]:
                    raise PublishError(f"{changed_target.name} differs from the R6-audited candidate")
                if _current_digest(retained_target) != baseline_digests[retained_target]:
                    raise PublishError(f"{retained_target.name} differs from the paired pre-write backup")
                for path, digest in artifact_digests.items():
                    if _current_digest(path) != digest:
                        raise PublishError(f"published file differs from the staged artifact: {path}")

            # Roll back the updated library and metadata together if any replacement fails.
            _replace_pair(changes, verify=verify_written)
            return backup, reports
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        context = f" | Job: {job.job_dir}" if job else ""
        if backup is not None:
            context += f" | Backup: {backup.batch_dir}"
        raise PublishError(f"{error}{context}") from error
