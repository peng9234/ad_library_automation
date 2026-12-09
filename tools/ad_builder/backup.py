"""Snapshot, verify, and restore the two libraries as one backup batch."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
from contextlib import ExitStack, contextmanager
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.config import WORKSPACE_ROOT, DesignStandards

RETENTION = 30


@dataclass(frozen=True)
class BackupBatch:
    batch_dir: Path
    timestamp: datetime
    part_id: str
    empty_baseline: bool

    @property
    def manifest_path(self) -> Path:
        return self.batch_dir / "manifest.json"


def library_paths(standards: DesignStandards) -> dict[str, Path]:
    files = standards.library_files
    paths = {kind: Path(os.path.abspath(WORKSPACE_ROOT / value))
             for kind, value in (("schematic", files.schematic), ("pcb", files.pcb))}
    if len({path.name.casefold() for path in paths.values()}) != 2:
        raise ValueError("schematic and PCB library filenames must be distinct")
    if any(path.is_symlink() or (path.exists() and not path.is_file()) for path in paths.values()):
        raise ValueError("configured libraries must be regular files or absent")
    return paths


def _backup_root(standards: DesignStandards) -> Path:
    return (WORKSPACE_ROOT / standards.library_files.backups).resolve()


@contextmanager
def library_lock(standards: DesignStandards):
    """Coordinate CLI operations and release the OS lock on process exit."""
    root = _backup_root(standards)
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".library.lock").open("ab") as lock:
        try:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError(f"could not acquire the library lock: {root}") from error
        yield


def path_label(value: str) -> str:
    if not value.strip():
        raise ValueError("backup reason or part ID must not be empty")
    return (re.sub(r'[^\w .+()-]', "_", value).strip(" .") or "part")[:60].rstrip(" .")


def _sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _copy(source: Path, destination: Path) -> None:
    with source.open("rb") as src, destination.open("wb") as dst:
        shutil.copyfileobj(src, dst)
        dst.flush()
        os.fsync(dst.fileno())


def _write_batch(part_id: str, standards: DesignStandards) -> BackupBatch:
    root = _backup_root(standards)
    now = datetime.now().astimezone()
    name = f"{now:%Y%m%d_%H%M%S}_{path_label(part_id)}"
    batch_dir = root / name
    sequence = 1
    while batch_dir.exists():
        sequence += 1
        batch_dir = root / f"{name}_{sequence:02d}"
    paths = library_paths(standards)
    entries = {}
    with TemporaryDirectory(prefix=".backup-", dir=root) as temporary:
        staged = Path(temporary) / batch_dir.name
        staged.mkdir()
        for kind, source in paths.items():
            exists = source.is_file()
            digest = None
            if exists:
                saved = staged / source.name
                _copy(source, saved)
                digest = _sha(saved)
            entries[kind] = {"exists": exists, "sha256": digest, "source_path": str(source)}
        # Detect an external editor changing either file while the pair was captured.
        for kind, source in paths.items():
            if _current_digest(source) != entries[kind]["sha256"]:
                raise RuntimeError(f"library changed during backup: {source}")
        empty = all(not entry["exists"] for entry in entries.values())
        manifest = {"timestamp": now.isoformat(), "part_id": part_id, "empty_baseline": empty, "files": entries}
        with (staged / "manifest.json").open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        staged.rename(batch_dir)
    return BackupBatch(batch_dir, now, part_id, empty)


def create_backup(part_id: str, standards: DesignStandards) -> BackupBatch:
    with library_lock(standards):
        return _write_batch(part_id, standards)


def _read_batch(
    batch_dir: Path, standards: DesignStandards, *, allow_external: bool = False,
) -> tuple[BackupBatch, dict]:
    root = _backup_root(standards)
    batch_dir = Path(batch_dir)
    if batch_dir.is_symlink() or not batch_dir.is_dir() or (
        not allow_external and batch_dir.resolve().parent != root
    ):
        raise ValueError(f"expected a batch directory directly under {root}: {batch_dir}")
    batch_dir = batch_dir.resolve()
    manifest = batch_dir / "manifest.json"
    if not manifest.is_file() or manifest.is_symlink():
        raise ValueError(f"backup manifest missing: {manifest}")
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        timestamp = datetime.fromisoformat(data["timestamp"])
        part_id, empty, entries = data["part_id"], data["empty_baseline"], data["files"]
        if timestamp.utcoffset() is None or not isinstance(part_id, str) or not part_id.strip():
            raise ValueError("invalid batch identity")
        sources = library_paths(standards)
        if type(empty) is not bool or entries.keys() != sources.keys():
            raise ValueError("invalid library pair in manifest")
        for kind, path in sources.items():
            entry = entries[kind]
            exists, digest = entry["exists"], entry["sha256"]
            if type(exists) is not bool or Path(entry["source_path"]) != path:
                raise ValueError(f"invalid backup entry for {path}")
            if (exists and (not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest))
                    or not exists and digest is not None):
                raise ValueError(f"invalid SHA256 for {path}")
        if empty != all(not entry["exists"] for entry in entries.values()):
            raise ValueError("empty_baseline does not match file entries")
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"invalid backup manifest {manifest}: {error}") from error
    return BackupBatch(batch_dir, timestamp, part_id, empty), entries


def _current_digest(path: Path) -> str | None:
    if path.is_symlink():
        raise ValueError(f"expected a regular library file: {path}")
    return _sha(path) if path.exists() else None


def _verified_files(
    batch_dir: Path, standards: DesignStandards, *, allow_external: bool = False,
) -> tuple[dict[str, Path | None], dict]:
    batch, entries = _read_batch(batch_dir, standards, allow_external=allow_external)
    files = {}
    for kind, entry in entries.items():
        saved = batch.batch_dir / Path(entry["source_path"]).name
        if _current_digest(saved) != entry["sha256"]:
            raise ValueError(f"backup SHA256 or file existence mismatch: {saved}")
        files[kind] = saved if entry["exists"] else None
    return files, entries


def _replace_with_retry(src: Path, dst: Path, attempts: int = 8, delay_sec: float = 0.4) -> None:
    """Retry the atomic OS replace if Windows briefly denies file access."""
    if attempts < 1:
        raise ValueError("at least one replacement attempt is required")
    for attempt in range(1, attempts + 1):
        try:
            src.replace(dst)  # Path.replace delegates to os.replace.
            return
        except PermissionError:
            if attempt == attempts:
                raise
            time.sleep(delay_sec)


def _replace_pair(changes: dict[Path, Path | None], *, verify: Callable[[], None] | None = None) -> None:
    """Prepare all files before replacing any path, and undo a partial or invalid write."""
    with ExitStack() as stack:
        prepared = {}
        previous = {}
        for target, source in changes.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            folder = Path(stack.enter_context(TemporaryDirectory(prefix=".library-", dir=target.parent)))
            if target.exists():
                previous[target] = folder / "previous"
                _copy(target, previous[target])
            if source is not None:
                prepared[target] = folder / "new"
                _copy(source, prepared[target])
        changed = []
        try:
            for target in changes:
                if target in prepared:
                    _replace_with_retry(prepared[target], target)
                elif target in previous:
                    target.unlink()
                changed.append(target)
            if verify is not None:
                verify()
        except BaseException as error:
            failures = []
            for target in reversed(changed):
                try:
                    if target in previous:
                        _replace_with_retry(previous[target], target)
                    else:
                        target.unlink(missing_ok=True)
                except OSError as rollback_error:
                    failures.append(str(rollback_error))
            if failures:
                raise RuntimeError(f"pair replacement and rollback failed: {error}; {', '.join(failures)}") from error
            raise


def _restore_batch(batch_dir: Path, standards: DesignStandards) -> None:
    files, _ = _verified_files(batch_dir, standards)
    _replace_pair({target: files[kind] for kind, target in library_paths(standards).items()})


def restore_backup(batch_dir: Path, standards: DesignStandards) -> None:
    with library_lock(standards):
        _restore_batch(batch_dir, standards)


def list_backups(standards: DesignStandards) -> list[BackupBatch]:
    root = _backup_root(standards)
    batches = [_read_batch(path, standards)[0] for path in root.glob("*")
               if not path.name.startswith(".") and (path / "manifest.json").is_file()]
    return sorted(batches, key=lambda batch: (batch.timestamp, batch.batch_dir.name), reverse=True)


def prune_backups(standards: DesignStandards, keep: int = RETENTION) -> list[Path]:
    if keep < 1:
        raise ValueError("at least one backup batch must be retained")
    with library_lock(standards):
        removed = []
        for batch in list_backups(standards)[keep:]:
            shutil.rmtree(batch.batch_dir)
            removed.append(batch.batch_dir)
        return removed
