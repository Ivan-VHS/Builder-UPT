from __future__ import annotations
import hashlib
import json
import os
import shutil
import signal
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, NoReturn
from .errors import BuildError, SafetyError
from .models import BuildPlan
from .safety import clean_environment, safe_output_root, validate_command, validate_relative_artifact
from .locking import exclusive_file_lock

LogCallback = Callable[[str], None]


def _terminate_process_tree(process: subprocess.Popen[str]) -> None:
    """Terminate the isolated build process group, escalating if it ignores TERM."""
    if process.poll() is not None:
        return
    if os.name == "nt":
        system_root = Path(os.environ.get("WINDIR", os.environ.get("SystemRoot", r"C:\\Windows")))
        taskkill = system_root / "System32" / "taskkill.exe"
        if taskkill.is_file():
            try:
                subprocess.run(
                    [str(taskkill), "/PID", str(process.pid), "/T", "/F"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=10, check=False,
                    shell=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
        if process.poll() is None:
            process.kill()
        return

    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    except OSError:
        process.terminate()
    try:
        process.communicate(timeout=2)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, OSError):
            process.kill()


def _run_step(argv: tuple[str, ...], project: Path, env: dict[str, str],
              timeout_seconds: int) -> subprocess.CompletedProcess[str]:
    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    process = subprocess.Popen(
        list(argv), cwd=project, env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        errors="replace", shell=False,
        creationflags=creationflags,
        start_new_session=(os.name != "nt"),
    )
    try:
        output_text, _ = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        _terminate_process_tree(process)
        output_text, _ = process.communicate()
        raise subprocess.TimeoutExpired(argv, timeout_seconds, output=output_text) from exc
    return subprocess.CompletedProcess(argv, process.returncode, output_text, None)

def default_cache_root() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))

def run_plan(plan: BuildPlan, project: Path, *, output: Path | None = None,
             confirm: bool = False, log: LogCallback | None = None) -> dict[str, Any]:
    if confirm is not True:
        raise SafetyError("Build execution requires explicit confirmation")
    output_root = safe_output_root(default_cache_root(), project, output)
    output_root.mkdir(parents=True, exist_ok=True)
    with exclusive_file_lock(output_root / ".builder-upt.lock"):
        return _run_plan_locked(plan, project, output_root, log=log)


def _write_build_receipt(output_root: Path, receipt: dict[str, Any]) -> Path:
    """Persist a complete build receipt atomically."""
    receipt_path = output_root / "builder-upt-receipt.json"
    temporary = receipt_path.with_suffix(".tmp")
    try:
        if temporary.is_symlink():
            raise OSError(f"Refusing to write through receipt temporary symlink: {temporary}")
        temporary.write_text(
            json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(receipt_path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise
    return receipt_path


def _run_plan_locked(plan: BuildPlan, project: Path, output_root: Path, *,
                     log: LogCallback | None = None) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    artifacts: list[dict[str, Any]] = []
    started = datetime.now(timezone.utc).isoformat()
    build_env = clean_environment()

    def fail(
        message: str,
        error_type: type[BuildError] | type[SafetyError] = BuildError,
    ) -> NoReturn:
        receipt: dict[str, Any] = {
            "schema": "builder-upt.build-receipt.v1",
            "project_id": plan.project_id,
            "target_id": plan.target_id,
            "plan_schema": plan.schema,
            "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "output_directory": str(output_root),
            "steps": events,
            "artifacts": artifacts,
            "status": "failed",
            "failure": {"code": error_type.code, "message": message},
        }
        try:
            _write_build_receipt(output_root, receipt)
        except OSError as receipt_error:
            receipt["receipt_write_error"] = str(receipt_error)
        raise error_type(message, details=receipt)

    for step in plan.ordered_steps:
        try:
            validate_command(step.argv)
        except SafetyError as exc:
            events.append({
                "step_id": step.step_id,
                "status": "rejected",
                "duration_seconds": 0.0,
                "output_tail": "",
                "error": str(exc),
            })
            fail(str(exc), SafetyError)

        line = "$ " + " ".join(step.argv)
        if log:
            log(line)
        begin = time.monotonic()
        try:
            completed = _run_step(step.argv, project, build_env, step.timeout_seconds)
        except subprocess.TimeoutExpired as exc:
            output_text = exc.stdout or ""
            if isinstance(output_text, bytes):
                output_text = output_text.decode("utf-8", errors="replace")
            message = f"Step {step.step_id} timed out"
            events.append({
                "step_id": step.step_id,
                "status": "timeout",
                "duration_seconds": round(time.monotonic() - begin, 3),
                "output_tail": output_text[-20000:],
            })
            fail(message)
        except OSError as exc:
            message = f"Cannot launch {step.step_id}: {exc}"
            events.append({
                "step_id": step.step_id,
                "status": "launch_failed",
                "duration_seconds": round(time.monotonic() - begin, 3),
                "output_tail": "",
                "error": str(exc),
            })
            fail(message)

        output_text = completed.stdout or ""
        if log and output_text:
            for part in output_text.splitlines():
                log(part)
        event = {
            "step_id": step.step_id,
            "status": "success" if completed.returncode == 0 else "failed",
            "exit_code": completed.returncode,
            "duration_seconds": round(time.monotonic() - begin, 3),
            "output_tail": output_text[-20000:],
        }
        events.append(event)
        if completed.returncode != 0:
            fail(f"Step {step.step_id} failed with exit code {completed.returncode}")

    for step in plan.ordered_steps:
        for relative in step.expected_artifacts:
            try:
                artifact_path = validate_relative_artifact(output_root, relative)
            except SafetyError as exc:
                artifacts.append({
                    "artifact_id": relative,
                    "target_id": plan.target_id,
                    "status": "rejected",
                    "error": str(exc),
                })
                fail(str(exc), SafetyError)
            if not artifact_path.is_file():
                artifacts.append({
                    "artifact_id": relative,
                    "target_id": plan.target_id,
                    "status": "missing",
                })
                fail(f"Expected artifact is missing: {relative}")
            try:
                size = artifact_path.stat().st_size
                digest = sha256_file(artifact_path)
            except OSError as exc:
                artifacts.append({
                    "artifact_id": relative,
                    "target_id": plan.target_id,
                    "status": "unreadable",
                    "error": str(exc),
                })
                fail(f"Cannot verify expected artifact {relative}: {exc}")
            artifacts.append({
                "artifact_id": relative,
                "target_id": plan.target_id,
                "path": str(artifact_path),
                "size": size,
                "digest": digest,
                "status": "verified",
            })

    receipt = {
        "schema": "builder-upt.build-receipt.v1",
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
    try:
        _write_build_receipt(output_root, receipt)
    except OSError as exc:
        raise BuildError(
            f"Build succeeded but its receipt could not be persisted: {exc}",
            details=receipt,
        ) from exc
    return receipt

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
