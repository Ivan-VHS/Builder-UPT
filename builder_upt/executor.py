from __future__ import annotations

import ctypes
import hashlib
import json
import os
import queue
import signal
import stat
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .errors import BuildError, SafetyError
from .locking import exclusive_file_lock
from .models import BuildPlan, BuildStep
from .safety import (
    clean_environment,
    safe_output_root,
    validate_command,
    validate_relative_artifact,
    validate_relative_artifact_name,
)

LogCallback = Callable[[str], None]
_PLAN_SCHEMA = "builder-upt.build-plan.v1"
_RECEIPT_SCHEMA = "builder-upt.build-receipt.v1"
_OUTPUT_TAIL_CHARS = 8_000
_OUTPUT_QUEUE_LINES = 64
_READ_CHUNK_CHARS = 8192
MAX_BUILD_RECEIPT_BYTES = 64 * 1024 * 1024



_ZIG_ARTIFACT_LIBRARY: ctypes.CDLL | None = None


def _zig_validate_artifact_extent(offset: int, length: int, artifact_size: int) -> bool:
    """Check a real artifact byte window using Zig when the opt-in guard is enabled."""
    if os.environ.get("BUILDER_UPT_USE_ZIG_ARTIFACT_GUARD") != "1":
        return 0 <= offset <= artifact_size and 0 <= length <= artifact_size - offset

    global _ZIG_ARTIFACT_LIBRARY
    if _ZIG_ARTIFACT_LIBRARY is None:
        root = Path(__file__).resolve().parents[1]
        libdir = root / "zig" / "zig-out" / "lib"
        if os.name == "nt":
            library_path = libdir / "ivhs_builder_upt_zig.dll"
        elif sys.platform == "darwin":
            library_path = libdir / "libivhs_builder_upt_zig.dylib"
        else:
            library_path = libdir / "libivhs_builder_upt_zig.so"
        if not library_path.is_file():
            raise RuntimeError(f"Builder-UPT Zig artifact library is missing: {library_path}")
        _ZIG_ARTIFACT_LIBRARY = ctypes.CDLL(str(library_path))
        _ZIG_ARTIFACT_LIBRARY.ivhs_builder_upt_zig_abi_version.argtypes = []
        _ZIG_ARTIFACT_LIBRARY.ivhs_builder_upt_zig_abi_version.restype = ctypes.c_uint32
        _ZIG_ARTIFACT_LIBRARY.ivhs_builder_upt_validate_artifact_extent.argtypes = [
            ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)
        ]
        _ZIG_ARTIFACT_LIBRARY.ivhs_builder_upt_validate_artifact_extent.restype = ctypes.c_uint8
        if _ZIG_ARTIFACT_LIBRARY.ivhs_builder_upt_zig_abi_version() != 1:
            raise RuntimeError("Unsupported Builder-UPT Zig artifact ABI version")

    end = ctypes.c_uint64()
    status = _ZIG_ARTIFACT_LIBRARY.ivhs_builder_upt_validate_artifact_extent(
        offset, length, artifact_size, ctypes.byref(end)
    )
    return status == 0 and end.value == offset + length


def default_cache_root() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    if os.name == "posix" and hasattr(os, "uname") and os.uname().sysname == "Darwin":
        return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / "Library" / "Caches"))
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))


def project_cache_path(project: Path, target_id: str | None = None) -> Path:
    """Return a stable project-and-target cache path without same-name collisions."""
    import re

    root = project.expanduser().resolve()
    identity = hashlib.sha256(
        str(root).encode("utf-8", errors="surrogatepass")
    ).hexdigest()[:10]
    safe_name = "".join(
        character if character.isalnum() or character in "-_." else "-"
        for character in root.name
    ).strip(".-_") or "project"
    base = default_cache_root() / "Builder-UPT" / "builds" / f"{safe_name}-{identity}"
    if target_id is None:
        return base
    if not isinstance(target_id, str) or not re.fullmatch(
        r"[a-z0-9][a-z0-9._-]{0,63}", target_id
    ):
        raise SafetyError("Cache target ID must be canonical")
    return base / f"target-{target_id}"

def _expand_args(argv: tuple[str, ...], project: Path, output: Path) -> list[str]:
    replacements = {"{project}": str(project), "{output}": str(output)}
    expanded: list[str] = []
    for part in argv:
        value = part
        for token, replacement in replacements.items():
            value = value.replace(token, replacement)
        expanded.append(value)
    return expanded


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _seal_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    sealed = dict(receipt)
    sealed.pop("receipt_sha256", None)
    sealed["receipt_sha256"] = hashlib.sha256(_canonical_json(sealed)).hexdigest()
    return sealed


def _write_receipt(output_root: Path, receipt: dict[str, Any]) -> Path:
    """Atomically persist a self-checksummed receipt in the output directory."""
    receipt_path = output_root / "builder-upt-receipt.json"
    sealed = _seal_receipt(receipt)
    payload = (
        json.dumps(sealed, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")
    if len(payload) > MAX_BUILD_RECEIPT_BYTES:
        raise BuildError(
            f"Build receipt exceeds the {MAX_BUILD_RECEIPT_BYTES}-byte size limit"
        )

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=".builder-upt-receipt-",
            suffix=".tmp",
            dir=output_root,
            delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_path, receipt_path)
        temporary_path = None
    except OSError as exc:
        raise BuildError(f"Could not write build receipt: {exc}") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return receipt_path


def _run_streaming(argv: list[str], *, cwd: Path, env: dict[str, str], timeout: int,
                   log: LogCallback | None,
                   cancel_event: threading.Event | None = None) -> dict[str, Any]:
    """Run a direct command, stream output live, and retain only a bounded tail."""
    started = time.monotonic()
    popen_options: dict[str, Any] = {}
    if os.name == "nt":
        popen_options["creationflags"] = getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
    else:
        popen_options["start_new_session"] = True

    try:
        process = subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            **popen_options,
        )
    except OSError as exc:
        raise BuildError(f"Cannot launch command: {exc}") from exc

    output_queue: queue.Queue[str | None] = queue.Queue(maxsize=_OUTPUT_QUEUE_LINES)

    def enqueue(item: str | None) -> None:
        while True:
            try:
                output_queue.put(item, timeout=0.1)
                return
            except queue.Full:
                if process.poll() is not None and item is None:
                    # A reader may still have queued output; the consumer drains it.
                    continue

    def read_output() -> None:
        stream = process.stdout
        if stream is None:
            enqueue(None)
            return
        try:
            while True:
                chunk = stream.readline(_READ_CHUNK_CHARS)
                if chunk == "":
                    break
                enqueue(chunk.rstrip("\r\n"))
        finally:
            stream.close()
            enqueue(None)

    reader = threading.Thread(
        target=read_output,
        name="builder-upt-output",
        daemon=True,
    )
    reader.start()

    tail: deque[str] = deque()
    tail_length = 0
    reader_done = False
    timed_out = False
    cancelled = False
    kill_deadline: float | None = None
    deadline = started + timeout
    callback_errors = 0

    def stop_process_tree(*, force: bool) -> None:
        try:
            if os.name == "nt":
                command = ["taskkill", "/PID", str(process.pid), "/T"]
                if force:
                    command.append("/F")
                subprocess.run(
                    command,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=4,
                    check=False,
                )
                if process.poll() is None:
                    process.kill() if force else process.terminate()
            else:
                os.killpg(
                    process.pid,
                    signal.SIGKILL if force else signal.SIGTERM,
                )
        except (OSError, subprocess.TimeoutExpired):
            if process.poll() is None:
                try:
                    process.kill() if force else process.terminate()
                except OSError:
                    pass

    while process.poll() is None or not reader_done:
        # A child may close stdout and keep running, or outlive its parent while
        # retaining the pipe. Both the process and reader participate in the deadline.
        now = time.monotonic()
        still_active = process.poll() is None or not reader_done
        if not timed_out and not cancelled and now >= deadline and still_active:
            timed_out = True
            kill_deadline = now + 2.0
            stop_process_tree(force=False)
        elif (not timed_out and not cancelled and cancel_event is not None
              and cancel_event.is_set() and still_active):
            cancelled = True
            kill_deadline = now + 2.0
            stop_process_tree(force=False)
        if kill_deadline is not None and now >= kill_deadline and still_active:
            stop_process_tree(force=True)
            kill_deadline = None
        try:
            item = output_queue.get(timeout=0.05)
        except queue.Empty:
            continue

        if item is None:
            reader_done = True
            continue

        line = str(item)
        safe_line = _redact_output(line)
        if log is not None:
            try:
                log(safe_line)
            except Exception:
                # A closed GUI/log sink must not strand a live compiler process.
                callback_errors += 1

        tail.append(safe_line)
        tail_length += len(safe_line) + 1
        while tail and tail_length > _OUTPUT_TAIL_CHARS:
            tail_length -= len(tail.popleft()) + 1

    try:
        return_code = process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        stop_process_tree(force=True)
        return_code = process.wait(timeout=2)
    reader.join(timeout=1)
    return {"exit_code": return_code, "duration_seconds": round(time.monotonic() - started, 3),
            "output_tail": "\n".join(tail), "timed_out": timed_out, "cancelled": cancelled}


def run_plan(plan: BuildPlan, project: Path, *, output: Path | None = None,
             confirm: bool = False, log: LogCallback | None = None,
             cancel_event: threading.Event | None = None) -> dict[str, Any]:
    """Execute a reviewed plan while owning the selected output cache exclusively."""
    if confirm is not True:
        raise SafetyError("Build execution requires explicit confirmation")
    try:
        project_root = project.expanduser().resolve(strict=True)
    except OSError as exc:
        raise BuildError(f"Project directory is not accessible: {exc}") from exc
    output_root = safe_output_root(
        default_cache_root(), project_root, output or project_cache_path(project_root)
    )
    output_root.mkdir(parents=True, exist_ok=True)

    # A cache is a single-writer resource: concurrent GUI, CLI or MCP builds
    # must not interleave artifacts or overwrite each other's receipts.
    with exclusive_file_lock(output_root / ".builder-upt.lock"):
        return _run_plan_locked(plan, project_root, output_root, log=log, cancel_event=cancel_event)


def _run_plan_locked(
    plan: BuildPlan,
    project_root: Path,
    output_root: Path,
    *,
    log: LogCallback | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Run a plan after its external output directory has been exclusively locked."""
    cache_directories = (
        "python-cache",
        "cargo-home",
        "cargo-target",
        "go-build-cache",
        "go-module-cache",
        "pip-cache",
        "npm-cache",
        "nuget-packages",
        "maven-repository",
    )
    for cache_name in cache_directories:
        (output_root / cache_name).mkdir(parents=True, exist_ok=True)

    events: list[dict[str, Any]] = []
    artifacts: list[dict[str, Any]] = []
    started = datetime.now(timezone.utc).isoformat()
    run_id = str(uuid.uuid4())
    build_env = clean_environment(cache_root=output_root)
    build_env["BUILDER_UPT_OUTPUT_DIR"] = str(output_root)
    build_env["BUILDER_UPT_PROJECT_DIR"] = str(project_root)

    def fail(message: str, *, cause: Exception | None = None, status: str = "failed") -> None:
        receipt = {
            "schema": "builder-upt.build-receipt.v1", "project_id": plan.project_id,
            "target_id": plan.target_id, "plan_schema": plan.schema,
            "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
            "output_directory": str(output_root), "steps": events, "artifacts": artifacts,
            "status": status, "error": message,
        }
        receipt_path = _write_receipt(output_root, receipt)
        return BuildError(
            message,
            details={
                "run_id": run_id,
                "plan_sha256": plan.plan_sha256,
                "events": events,
                "receipt": str(receipt_path),
            },
        )

    for step in plan.ordered_steps:
        if cancel_event is not None and cancel_event.is_set():
            events.append({"step_id": step.step_id, "status": "cancelled", "exit_code": None})
            fail(f"Build cancelled before step {step.step_id}", status="cancelled")
        argv = _expand_args(step.argv, project_root, output_root)
        validate_command(argv)
        line = "$ " + " ".join(argv)
        if log:
            log(line)
        try:
            outcome = _run_streaming(argv, cwd=project_root, env=build_env,
                                     timeout=step.timeout_seconds, log=log,
                                     cancel_event=cancel_event)
        except BuildError as exc:
            events.append({"step_id": step.step_id, "status": "launch_error", "error": str(exc)})
            fail(f"Cannot launch {step.step_id}: {exc}", cause=exc)
        event_status = (
            "cancelled" if outcome["cancelled"] else
            "timeout" if outcome["timed_out"] else
            "success" if outcome["exit_code"] == 0 else "failed"
        )
        event = {"step_id": step.step_id, "status": event_status,
                 "exit_code": outcome["exit_code"], "duration_seconds": outcome["duration_seconds"],
                 "output_tail": outcome["output_tail"]}
        events.append(event)
        if outcome["cancelled"]:
            fail(f"Build cancelled during step {step.step_id}", status="cancelled")
        if outcome["timed_out"]:
            raise write_failure(
                f"Step {step.step_id} timed out after {step.timeout_seconds} seconds"
            )
        if outcome["exit_code"] != 0:
            raise write_failure(
                f"Step {step.step_id} failed with exit code {outcome['exit_code']}"
            )

    if cancel_event is not None and cancel_event.is_set():
        fail("Build cancelled before artifact verification", status="cancelled")

    for step in plan.ordered_steps:
        for relative in step.expected_artifacts:
            try:
                artifact_path = validate_relative_artifact(output_root, relative)
            except SafetyError as exc:
                raise write_failure(str(exc)) from exc
            if not artifact_path.is_file():
                fail(f"Expected artifact is missing: {relative}")
            artifact_size = artifact_path.stat().st_size
            try:
                artifact_digest = sha256_file(artifact_path)
            except (OSError, ValueError, RuntimeError) as exc:
                fail(f"Artifact extent/hash verification failed for {relative}: {exc}", cause=exc)
            if artifact_path.stat().st_size != artifact_size:
                fail(f"Artifact changed during verification: {relative}")
            artifacts.append({"artifact_id": relative, "target_id": plan.target_id,
                              "path": str(artifact_path), "size": artifact_size,
                              "digest": artifact_digest, "status": "verified"})

    receipt = {
        "schema": _RECEIPT_SCHEMA,
        "run_id": run_id,
        "plan_sha256": plan.plan_sha256,
        "project_id": plan.project_id,
        "target_id": plan.target_id,
        "plan_schema": plan.schema,
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "output_directory": str(output_root),
        "steps": events,
        "artifacts": artifacts,
        "status": "succeeded",
    }
    receipt_path = _write_receipt(output_root, receipt)
    result = dict(receipt)
    result["receipt_sha256"] = _seal_receipt(receipt)["receipt_sha256"]
    result["receipt_path"] = str(receipt_path)
    return result


def run_plan(
    plan: BuildPlan,
    project: Path,
    *,
    output: Path | None = None,
    confirm: bool = False,
    log: LogCallback | None = None,
) -> dict[str, Any]:
    """Execute a reviewed plan under an exclusive output lock."""
    if confirm is not True:
        raise SafetyError("Build execution requires explicit confirmation")
    _validate_plan(plan)

    try:
        project_root = project.expanduser().resolve(strict=True)
    except OSError as exc:
        raise BuildError(f"Project directory is not accessible: {exc}") from exc
    if not project_root.is_dir():
        raise BuildError("Project path must be a directory")

    output_root = safe_output_root(
        default_cache_root(),
        project_root,
        output or project_cache_path(project_root, plan.target_id),
    )
    prepared_steps = _prepare_steps(plan, project_root, output_root)

    try:
        output_root.mkdir(parents=True, exist_ok=True)
        # A lock file is retained deliberately; deleting a locked file can let
        # another process lock a different inode while this build is active.
        with exclusive_file_lock(output_root / ".builder-upt.lock"):
            return _execute_locked(
                plan,
                project_root,
                output_root,
                prepared_steps,
                log=log,
            )
    except SafetyError:
        raise
    except OSError as exc:
        raise BuildError(f"Cannot prepare build output: {exc}") from exc


def hash_regular_file(path: Path) -> tuple[int, str]:
    """Return size and SHA-256 from one no-follow regular-file descriptor."""
    candidate = Path(path)
    if candidate.is_symlink():
        raise OSError(f"Refusing to hash a symbolic link: {candidate}")
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY

    descriptor = os.open(candidate, flags)
    try:
        if candidate.is_symlink():
            raise OSError(f"File was replaced by a symbolic link: {candidate}")
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise OSError(f"Refusing to hash a non-regular file: {candidate}")
        digest = hashlib.sha256()
        size = 0
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                size += len(chunk)
                digest.update(chunk)
        return size, digest.hexdigest()
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def sha256_file(path: Path) -> str:
    """Hash a file while optionally checking each read window against Zig's ABI."""
    digest = hashlib.sha256()
    expected_size = path.stat().st_size
    offset = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            if not _zig_validate_artifact_extent(offset, len(chunk), expected_size):
                raise ValueError(
                    f"Artifact changed or exposed an invalid byte range while hashing: {path.name}"
                )
            digest.update(chunk)
            offset += len(chunk)
    if offset != expected_size:
        raise ValueError(f"Artifact size changed while hashing: {path.name}")
    if expected_size == 0 and not _zig_validate_artifact_extent(0, 0, 0):
        raise ValueError(f"Empty artifact range failed verification: {path.name}")
    return digest.hexdigest()
