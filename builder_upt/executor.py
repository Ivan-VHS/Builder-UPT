from __future__ import annotations

import ctypes
import hashlib
import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .errors import BuildError, SafetyError
from .models import BuildPlan
from .safety import clean_environment, safe_output_root, validate_command, validate_relative_artifact
from .locking import exclusive_file_lock

LogCallback = Callable[[str], None]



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
    if os.name == "posix" and os.uname().sysname == "Darwin":
        return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / "Library" / "Caches"))
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))


def project_cache_path(project: Path) -> Path:
    """Return a stable per-project cache path without same-name project collisions."""
    root = project.expanduser().resolve()
    identity = hashlib.sha256(str(root).encode("utf-8", errors="surrogatepass")).hexdigest()[:10]
    safe_name = "".join(ch if ch.isalnum() or ch in "-_." else "-" for ch in root.name).strip(".-_") or "project"
    return default_cache_root() / "Builder-UPT" / "builds" / f"{safe_name}-{identity}"


def _expand_args(argv: tuple[str, ...], project: Path, output: Path) -> list[str]:
    replacements = {"{project}": str(project), "{output}": str(output)}
    expanded: list[str] = []
    for part in argv:
        value = part
        for token, replacement in replacements.items():
            value = value.replace(token, replacement)
        expanded.append(value)
    return expanded


def _write_receipt(output_root: Path, receipt: dict[str, Any]) -> Path:
    receipt_path = output_root / "builder-upt-receipt.json"
    temporary = receipt_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(receipt_path)
    return receipt_path


def _run_streaming(argv: list[str], *, cwd: Path, env: dict[str, str], timeout: int,
                   log: LogCallback | None,
                   cancel_event: threading.Event | None = None) -> dict[str, Any]:
    """Run a direct command, stream output live, and retain only a bounded tail."""
    started = time.monotonic()
    popen_options: dict[str, Any] = {}
    if os.name == "nt":
        popen_options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_options["start_new_session"] = True
    try:
        process = subprocess.Popen(
            argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1, **popen_options,
        )
    except OSError as exc:
        raise BuildError(f"Cannot launch command: {exc}") from exc

    output_queue: queue.Queue[str | None] = queue.Queue()

    def read_output() -> None:
        assert process.stdout is not None
        try:
            for line in process.stdout:
                output_queue.put(line.rstrip("\r\n"))
        finally:
            output_queue.put(None)

    reader = threading.Thread(target=read_output, name="builder-upt-output", daemon=True)
    reader.start()
    tail: deque[str] = deque()
    tail_length = 0
    reader_done = False
    timed_out = False
    cancelled = False
    kill_deadline: float | None = None
    deadline = started + timeout

    def stop_process_tree(*, force: bool) -> None:
        try:
            if os.name == "nt":
                # taskkill /T includes descendants of a Windows build tool.
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=4, check=False)
                if process.poll() is None:
                    process.kill() if force else process.terminate()
            else:
                os.killpg(process.pid, signal.SIGKILL if force else signal.SIGTERM)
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
            item = "__BUILDER_UPT_EMPTY__"
        if item is None:
            reader_done = True
        elif item != "__BUILDER_UPT_EMPTY__":
            line = str(item)
            if log:
                log(line)
            tail.append(line)
            tail_length += len(line) + 1
            while tail and tail_length > 20000:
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
        "python-cache", "cargo-target", "go-build-cache", "go-module-cache", "pip-cache",
        "npm-cache", "nuget-packages", "maven-repository",
    )
    for cache_name in cache_directories:
        (output_root / cache_name).mkdir(parents=True, exist_ok=True)

    # Validate declared output paths before any command is allowed to run.
    for step in plan.ordered_steps:
        for relative in step.expected_artifacts:
            validate_relative_artifact(output_root, relative)

    events: list[dict[str, Any]] = []
    artifacts: list[dict[str, Any]] = []
    started = datetime.now(timezone.utc).isoformat()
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
        _write_receipt(output_root, receipt)
        error = BuildError(message, details={"events": events, "receipt": str(output_root / "builder-upt-receipt.json")})
        if cause is not None:
            raise error from cause
        raise error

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
            fail(f"Step {step.step_id} timed out after {step.timeout_seconds} seconds")
        if outcome["exit_code"] != 0:
            fail(f"Step {step.step_id} failed with exit code {outcome['exit_code']}")

    if cancel_event is not None and cancel_event.is_set():
        fail("Build cancelled before artifact verification", status="cancelled")

    for step in plan.ordered_steps:
        for relative in step.expected_artifacts:
            try:
                artifact_path = validate_relative_artifact(output_root, relative)
            except SafetyError as exc:
                fail(str(exc), cause=exc)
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
        "schema": "builder-upt.build-receipt.v1", "project_id": plan.project_id,
        "target_id": plan.target_id, "plan_schema": plan.schema,
        "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
        "output_directory": str(output_root), "steps": events, "artifacts": artifacts,
        "status": "succeeded",
    }
    _write_receipt(output_root, receipt)
    return receipt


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
