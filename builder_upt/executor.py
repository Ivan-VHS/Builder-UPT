from __future__ import annotations

import hashlib
import json
import os
import queue
import signal
import stat
import subprocess
import tempfile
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


def _redact_output(value: str) -> str:
    """Redact common credential-shaped output before it enters the receipt."""
    import re

    patterns = (
        (re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[^\s]+"), r"\1[REDACTED]"),
        (re.compile(r"(?i)((?:token|password|secret|api[_-]?key)\s*[=:]\s*)[^\s,;]+"), r"\1[REDACTED]"),
        (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[REDACTED_GITHUB_TOKEN]"),
        (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_ACCESS_KEY]"),
    )
    result = value
    for pattern, replacement in patterns:
        result = pattern.sub(replacement, result)
    return result


def _run_streaming(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: int,
    log: LogCallback | None,
) -> dict[str, Any]:
    """Run direct argv, stream bounded chunks and terminate the process tree on timeout."""
    if type(timeout) is not int or timeout < 1:
        raise BuildError("Step timeout must be a positive integer")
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
    timeout_at: float | None = None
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
        now = time.monotonic()
        if not timed_out and now >= deadline:
            timed_out = True
            timeout_at = now
            stop_process_tree(force=False)
        if (
            timed_out
            and timeout_at is not None
            and now >= timeout_at + 2.0
            and (process.poll() is None or not reader_done)
        ):
            stop_process_tree(force=True)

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

    return {
        "exit_code": return_code,
        "duration_seconds": round(time.monotonic() - started, 3),
        "output_tail": "\n".join(tail),
        "timed_out": timed_out,
        "log_callback_errors": callback_errors,
    }


def _validate_plan(plan: BuildPlan) -> None:
    import re

    identifier = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
    if not isinstance(plan, BuildPlan):
        raise SafetyError("Execution requires a BuildPlan object")
    if plan.schema != _PLAN_SCHEMA:
        raise SafetyError(f"Unsupported build plan schema: {plan.schema!r}")
    if plan.execution != "plan_only" or plan.commands_executed is not False:
        raise SafetyError("Only an unexecuted plan-only BuildPlan may be submitted")
    if not isinstance(plan.target_maturity, str) or plan.target_maturity not in {"verified", "partial"}:
        raise SafetyError("Experimental or invalid targets are not eligible for normal execution")
    if (
        not isinstance(plan.project_id, str)
        or not identifier.fullmatch(plan.project_id)
        or not isinstance(plan.target_id, str)
        or not identifier.fullmatch(plan.target_id)
    ):
        raise SafetyError("Build plan has a missing or non-canonical identity")
    if (
        not isinstance(plan.ordered_steps, (tuple, list))
        or not 1 <= len(plan.ordered_steps) <= 512
    ):
        raise SafetyError("Build plan must contain 1..512 ordered steps")

    seen: set[str] = set()
    artifact_paths: set[str] = set()
    artifact_count = 0
    for step in plan.ordered_steps:
        if (
            not isinstance(step, BuildStep)
            or not isinstance(step.step_id, str)
            or not identifier.fullmatch(step.step_id)
            or step.step_id in seen
        ):
            raise SafetyError("Build plan contains a malformed or duplicate step")
        if type(step.timeout_seconds) is not int or not 1 <= step.timeout_seconds <= 86400:
            raise SafetyError(f"Invalid timeout for step {step.step_id}")
        if (
            not isinstance(step.toolchain, str)
            or not step.toolchain.strip()
            or len(step.toolchain) > 64
        ):
            raise SafetyError(f"Invalid toolchain for step {step.step_id}")
        if (
            not isinstance(step.argv, (tuple, list))
            or not 1 <= len(step.argv) <= 256
            or not all(isinstance(item, str) and item.strip() for item in step.argv)
        ):
            raise SafetyError(f"Invalid argv for step {step.step_id}")
        if (
            not isinstance(step.dependencies, (tuple, list))
            or not all(isinstance(dependency, str) for dependency in step.dependencies)
        ):
            raise SafetyError(f"Invalid dependencies for step {step.step_id}")
        if len(step.dependencies) != len(set(step.dependencies)):
            raise SafetyError(f"Step {step.step_id} contains duplicate dependency edges")
        for dependency in step.dependencies:
            if not isinstance(dependency, str) or dependency not in seen:
                raise SafetyError(
                    f"Plan is not dependency-first: {step.step_id} depends on {dependency!r}"
                )
        if not isinstance(step.expected_artifacts, (tuple, list)):
            raise SafetyError(f"Invalid expected_artifacts for step {step.step_id}")
        for relative in step.expected_artifacts:
            artifact_count += 1
            if artifact_count > 20_000:
                raise SafetyError("Build plan exceeds the 20,000-artifact execution limit")
            validate_relative_artifact_name(relative)
            key = relative.casefold()
            if key in artifact_paths:
                raise SafetyError(f"Build plan declares an artifact more than once: {relative}")
            if any(
                key.startswith(existing + "/") or existing.startswith(key + "/")
                for existing in artifact_paths
            ):
                raise SafetyError(f"Build plan declares overlapping artifact paths: {relative}")
            artifact_paths.add(key)
        seen.add(step.step_id)


def _prepare_steps(
    plan: BuildPlan,
    project_root: Path,
    output_root: Path,
) -> list[tuple[BuildStep, list[str]]]:
    prepared: list[tuple[BuildStep, list[str]]] = []
    for step in plan.ordered_steps:
        argv = _expand_args(step.argv, project_root, output_root)
        validate_command(argv)
        for relative in step.expected_artifacts:
            validate_relative_artifact_name(relative)
        prepared.append((step, argv))
    return prepared


def _remove_stale_outputs(output_root: Path, step: BuildStep) -> None:
    for relative in step.expected_artifacts:
        artifact_path = validate_relative_artifact(output_root, relative)
        if artifact_path.exists():
            if not artifact_path.is_file():
                raise SafetyError(
                    f"Expected artifact path is occupied by a non-file: {relative}"
                )
            artifact_path.unlink()
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        # Re-check after directory creation in case a parent was replaced.
        validate_relative_artifact(output_root, relative)


def _execute_locked(
    plan: BuildPlan,
    project_root: Path,
    output_root: Path,
    prepared_steps: list[tuple[BuildStep, list[str]]],
    *,
    log: LogCallback | None,
) -> dict[str, Any]:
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

    def write_failure(message: str) -> BuildError:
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
            "status": "failed",
            "error": message,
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

    for step, argv in prepared_steps:
        try:
            _remove_stale_outputs(output_root, step)
        except (OSError, SafetyError) as exc:
            raise write_failure(f"Cannot prepare outputs for {step.step_id}: {exc}") from exc

        if log is not None:
            try:
                log(f"[{step.step_id}] starting ({step.toolchain})")
            except Exception:
                pass
        try:
            outcome = _run_streaming(
                argv,
                cwd=project_root,
                env=build_env,
                timeout=step.timeout_seconds,
                log=log,
            )
        except BuildError as exc:
            events.append({
                "step_id": step.step_id,
                "toolchain": step.toolchain,
                "status": "launch_error",
                "error": str(exc),
            })
            raise write_failure(f"Cannot launch {step.step_id}: {exc}") from exc

        event = {
            "step_id": step.step_id,
            "toolchain": step.toolchain,
            "status": (
                "timeout"
                if outcome["timed_out"]
                else ("success" if outcome["exit_code"] == 0 else "failed")
            ),
            "exit_code": outcome["exit_code"],
            "duration_seconds": outcome["duration_seconds"],
            "output_tail": outcome["output_tail"],
            "log_callback_errors": outcome["log_callback_errors"],
        }
        events.append(event)

        if outcome["timed_out"]:
            raise write_failure(
                f"Step {step.step_id} timed out after {step.timeout_seconds} seconds"
            )
        if outcome["exit_code"] != 0:
            raise write_failure(
                f"Step {step.step_id} failed with exit code {outcome['exit_code']}"
            )

        for relative in step.expected_artifacts:
            try:
                artifact_path = validate_relative_artifact(output_root, relative)
            except SafetyError as exc:
                raise write_failure(str(exc)) from exc
            if not artifact_path.is_file():
                raise write_failure(f"Expected artifact is missing from this run: {relative}")
            stat_result = artifact_path.stat()
            artifacts.append({
                "artifact_id": relative,
                "target_id": plan.target_id,
                "step_id": step.step_id,
                "path": relative,
                "size": stat_result.st_size,
                "digest": sha256_file(artifact_path),
                "status": "verified",
            })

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
    return hash_regular_file(path)[1]
