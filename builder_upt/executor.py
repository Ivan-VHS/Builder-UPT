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
from typing import Any, Callable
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


def _run_plan_locked(plan: BuildPlan, project: Path, output_root: Path, *,
                     log: LogCallback | None = None) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    started = datetime.now(timezone.utc).isoformat()
    build_env = clean_environment()
    for step in plan.ordered_steps:
        validate_command(step.argv)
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
            events.append({"step_id": step.step_id, "status": "timeout", "duration_seconds": time.monotonic()-begin,
                           "output": output_text[-20000:]})
            raise BuildError(f"Step {step.step_id} timed out", details=events) from exc
        except OSError as exc:
            raise BuildError(f"Cannot launch {step.step_id}: {exc}", details=events) from exc
        output_text = completed.stdout or ""
        if log and output_text:
            for part in output_text.splitlines():
                log(part)
        event = {"step_id": step.step_id, "status": "success" if completed.returncode == 0 else "failed",
                 "exit_code": completed.returncode, "duration_seconds": round(time.monotonic()-begin, 3),
                 "output_tail": output_text[-20000:]}
        events.append(event)
        if completed.returncode != 0:
            raise BuildError(f"Step {step.step_id} failed with exit code {completed.returncode}", details=events)
    artifacts: list[dict[str, Any]] = []
    for step in plan.ordered_steps:
        for relative in step.expected_artifacts:
            artifact_path = validate_relative_artifact(output_root, relative)
            if not artifact_path.is_file():
                raise BuildError(f"Expected artifact is missing: {relative}", details=events)
            artifacts.append({"artifact_id": relative, "target_id": plan.target_id,
                              "path": str(artifact_path), "size": artifact_path.stat().st_size,
                              "digest": sha256_file(artifact_path), "status": "verified"})
    finished = datetime.now(timezone.utc).isoformat()
    receipt = {"schema": "builder-upt.build-receipt.v1", "project_id": plan.project_id,
               "target_id": plan.target_id, "plan_schema": plan.schema,
               "started_at": started, "finished_at": finished,
               "output_directory": str(output_root), "steps": events,
               "artifacts": artifacts, "status": "succeeded"}
    receipt_path = output_root / "builder-upt-receipt.json"
    temporary = receipt_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(receipt_path)
    return receipt

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
