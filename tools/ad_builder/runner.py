"""Run an AD23 job against isolated copies and publish only with R6 verification."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from tempfile import mkdtemp

import olefile

from tools.config import WORKSPACE_ROOT, DesignStandards
from tools.spec import load_spec
from tools.spec.geometry import resolve_footprint, resolve_symbol
from tools.spec.schema import ComponentSpec

from .backup import (
    BackupBatch, _current_digest, _replace_pair, _restore_batch, _verified_files,
    _write_batch, library_lock, library_paths, path_label,
)
from .job import SCH_GRAPHIC_REPORT_KEYS, encode_field, parse_build_job, serialize_build_job

SCRIPTS = Path(__file__).with_name("scripts")
SCRIPT_UNIT = "ad23_builder.pas"
R6Verifier = Callable[[ComponentSpec, dict[str, Path], BackupBatch, DesignStandards], bool]


class BuildError(RuntimeError):
    """A build failed, with the job directory retained as evidence."""


@dataclass(frozen=True)
class BuildResult:
    job_dir: Path
    job_path: Path
    config_path: Path
    project_path: Path
    result_path: Path
    schlib_path: Path
    pcblib_path: Path
    backup: BackupBatch | None = None
    published: bool = False


def _paths_for_job(part_id: str, paths: dict[str, Path]) -> BuildResult:
    jobs = WORKSPACE_ROOT / "tmp" / "ad23_jobs"
    jobs.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = Path(mkdtemp(prefix=f"{path_label(part_id)}_{timestamp}_", dir=jobs))
    return BuildResult(folder, folder / "job.txt", folder / "run_job_config.pas",
                       folder / "ad23_builder.PrjScr", folder / "result.txt",
                       folder / paths["schematic"].name, folder / paths["pcb"].name)


def _prepare_script(result: BuildResult, payload: str) -> None:
    def literal(path: Path) -> str:
        return "'" + encode_field(str(path)).replace("'", "''") + "'"

    result.job_path.write_text(payload, encoding="utf-8-sig", newline="\n")
    config = (
        "const\n"
        f"    JOB_FILE_PATH = {literal(result.job_path)};\n"
        f"    RESULT_FILE_PATH = {literal(result.result_path)};\n"
    )
    source_encoding = "ascii" if config.isascii() else "utf-8-sig"
    result.config_path.write_text(config, encoding=source_encoding)
    script = (SCRIPTS / SCRIPT_UNIT).read_text(encoding="ascii")
    (result.job_dir / SCRIPT_UNIT).write_text(config + "\n" + script, encoding=source_encoding)
    shutil.copyfile(SCRIPTS / result.project_path.name, result.project_path)


def _decode_result_field(field: str) -> str:
    # The native report still escapes non-ASCII as UTF-16 code units for ASCII output.
    if not re.fullmatch(r"(?:[ -$&-{}-~]|%[0-9A-F]{4})*", field):
        raise ValueError(f"invalid AD23 result field {field!r}")
    escaped = re.finditer(r"%([0-9A-F]{4})|.", field)
    units = (int(match[1], 16) if match[1] else ord(match[0]) for match in escaped)
    return b"".join(unit.to_bytes(2, "big") for unit in units).decode("utf-16-be")


def _result_report(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition("=")
        if not separator or not key or key in values:
            raise BuildError(f"malformed result line in {path}: {line!r}")
        values[key] = _decode_result_field(value)
    if values.get("STATUS") == "ERROR":
        raise BuildError(f"AD23 failed at {values.get('STEP', '?')}: {values.get('ERROR', '?')}")
    if values.get("STATUS") != "OK" or values.get("STEP") != "complete":
        raise BuildError("AD23 did not report a completed build")
    return values


def _run_ad23(executable: Path, result: BuildResult, timeout_sec: float) -> dict[str, str]:
    if os.name != "nt":
        raise BuildError("native AD23 builds require Windows")
    # Preserve the quotes consumed by X2's raw process-parameter parser.
    command = (subprocess.list2cmdline([str(executable)]) + " -RScriptingSystem:RunScript("
               f'ProjectName="{result.project_path}"|ProcName="{SCRIPT_UNIT}>RunBuildJob")')
    deadline = time.monotonic() + timeout_sec
    with (result.job_dir / "ad23.log").open("wb") as log:
        process = subprocess.Popen(command, executable=str(executable), cwd=executable.parent,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    while True:
        if result.result_path.is_file():
            return _result_report(result.result_path)
        exit_code = process.poll()
        if exit_code not in (0, None):
            raise BuildError(f"AD23 launcher exited with code {exit_code}")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise BuildError(f"AD23 timed out after {timeout_sec:g}s waiting for result.txt")
        # X2 can forward the command to a running desktop or stay open after the script finishes.
        time.sleep(min(remaining, 0.2))


def _check_outputs(result: BuildResult, payload: str, report: dict[str, str]) -> None:
    job = parse_build_job(payload)
    expected = {
        "PART_ID": job.fields_for("META")[0][0],
        "SCH_COMPONENT": job.fields_for("SCH_COMP")[0][0],
        "PCB_COMPONENT": job.fields_for("PCB_COMP")[0][0],
        **{key: str(len(job.fields_for(record))) for key, record in (
            ("SCH_PARAMS", "SCH_PARAM"), ("SCH_PINS", "SCH_PIN"), ("PCB_PADS", "PCB_PAD"),
            ("PCB_TRACKS", "PCB_TRACK"), ("PCB_ARCS", "PCB_ARC"), ("PCB_FILLS", "PCB_FILL"),
            ("PCB_STEP_BODIES", "PCB_3D_STEP"),
        )},
    }
    sch_parts = job.fields_for("SCH_PART")
    if sch_parts:
        expected["SCH_PARTS"] = str(len(sch_parts))
    regions = job.fields_for("PCB_REGION")
    if regions:
        expected["PCB_REGIONS"] = str(len(regions))
    graphic_counts = {key: len(job.fields_for(record)) for record, key in SCH_GRAPHIC_REPORT_KEYS.items()}
    if any(graphic_counts.values()):
        expected.update({key: str(count) for key, count in graphic_counts.items()})
    for key, value in expected.items():
        if report.get(key) != value:
            raise BuildError(f"AD23 result {key}: expected {value!r}, got {report.get(key)!r}")
    for path in (result.schlib_path, result.pcblib_path):
        if not path.is_file() or not olefile.isOleFile(str(path)):
            raise BuildError(f"AD23 did not save a native library: {path}")


def _publish(
    result: BuildResult, spec: ComponentSpec, targets: dict[str, Path], backup: BackupBatch,
    standards: DesignStandards, verifier: R6Verifier, *, verify_candidate: bool = False,
    artifacts: dict[Path, Path] | None = None,
) -> None:
    _, entries = _verified_files(backup.batch_dir, standards)

    def confirm_baseline() -> None:
        for kind, target in targets.items():
            if _current_digest(target) != entries[kind]["sha256"]:
                raise BuildError(f"library changed since backup: {target}")

    confirm_baseline()
    candidates = {"schematic": result.schlib_path, "pcb": result.pcblib_path}
    changes = {targets[kind]: path for kind, path in candidates.items()}
    if verify_candidate:
        saved = {kind: _current_digest(path) for kind, path in candidates.items()}
        if verifier(spec, candidates, backup, standards) is not True:
            raise BuildError("independent release audit did not pass")
        confirm_baseline()
        if saved != {kind: _current_digest(path) for kind, path in candidates.items()}:
            raise BuildError("candidate changed during independent audit")
        if artifacts:
            if artifacts.keys() & changes.keys():
                raise BuildError("publication artifacts overlap the candidate library pair")
            changes.update(artifacts)
        digests = {target: _current_digest(path) for target, path in changes.items()}
        if None in digests.values():
            raise BuildError("publication artifact is missing")

        def verify_written() -> None:
            if any(_current_digest(path) != digest for path, digest in digests.items()):
                raise BuildError("published bytes differ from the verified candidates")

        _replace_pair(changes, verify=verify_written)
        return
    try:
        _replace_pair(changes)
        if verifier(spec, targets, backup, standards) is not True:
            raise BuildError("R6 did not pass")
    except BaseException as error:
        try:
            _restore_batch(backup.batch_dir, standards)
        except Exception as rollback_error:
            raise BuildError(f"{error}; rollback failed: {rollback_error}; backup: {backup.batch_dir}") from error
        raise


def build_ad_component(
    spec_path: str | Path, standards: DesignStandards, dry_run: bool = False, timeout_sec: float = 120,
    *, skip_3d: bool = False, verify_r6: R6Verifier | None = None, verify_candidate: bool = False,
    step_path: Path | None = None, publication_artifacts: dict[Path, Path] | None = None,
) -> BuildResult:
    """Generate a job, or write AD23 candidate libraries against a paired backup.

    A verifier may inspect the isolated saved pair before transactional publication.
    The standalone build command stops at native candidates.
    """
    if not 0 < timeout_sec < float("inf"):
        raise ValueError("timeout must be a finite positive number")
    if (verify_candidate and verify_r6 is None) or (publication_artifacts and not verify_candidate):
        raise ValueError("transactional publication requires a candidate verifier")
    spec_path = Path(spec_path).resolve()
    spec = load_spec(spec_path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    symbol = resolve_symbol(spec, standards)
    step = (Path(step_path).resolve() if step_path else
            WORKSPACE_ROOT / standards.library_files.models_3d / spec.package.model3d.filename)
    if not step.is_file():
        if step_path or skip_3d or dry_run:
            raise FileNotFoundError(f"STEP not found: {step}. Run build-3d for {spec_path} first.")
        from tools.model3d.builder import build_3d

        step = build_3d(spec_path, standards=standards, models_dir=step.parent).step_path
    targets = library_paths(standards)
    result = _paths_for_job(spec.part_id, targets)
    payload = serialize_build_job(spec, symbol, footprint, step, standards=standards,
                                  schlib_path=result.schlib_path, pcblib_path=result.pcblib_path,
                                  result_path=result.result_path)
    parse_build_job(payload)
    _prepare_script(result, payload)
    if dry_run:
        return result

    backup = None
    try:
        executable = standards.tools.ad23.resolve().absolute()
        if not executable.is_file():
            raise FileNotFoundError(f"AD23 executable not found: {executable}")
        with library_lock(standards):
            backup = _write_batch(spec.part_id, standards)
            files, _ = _verified_files(backup.batch_dir, standards)
            for kind, candidate in (("schematic", result.schlib_path), ("pcb", result.pcblib_path)):
                if files[kind] is not None:
                    shutil.copyfile(files[kind], candidate)
            report = _run_ad23(executable, result, timeout_sec)
            _check_outputs(result, payload, report)
            if verify_r6 is not None:
                _publish(result, spec, targets, backup, standards, verify_r6,
                         verify_candidate=verify_candidate, artifacts=publication_artifacts)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        backup_detail = f"; backup: {backup.batch_dir}" if backup else ""
        raise BuildError(f"{error}; job: {result.job_dir}{backup_detail}") from error
    return replace(result, backup=backup, published=verify_r6 is not None)
