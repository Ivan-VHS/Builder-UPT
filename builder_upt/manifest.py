from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from .errors import ManifestError

SCHEMA = "builder-upt.project.v1"
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot read project manifest: {exc}") from exc
    validate_manifest(data)
    return data


def _require_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise ManifestError(f"{label} must use 1-96 letters, digits, dots, underscores or hyphens")
    return value


def _validate_relative_path(value: str, label: str) -> None:
    win = PureWindowsPath(value)
    posix = PurePosixPath(value.replace("\\", "/"))
    if "\x00" in value or win.is_absolute() or win.drive or posix.is_absolute() or ".." in posix.parts or value in {"", "."}:
        raise ManifestError(f"{label} must be a non-empty relative path without '..': {value!r}")


def starter_manifest(project: Any) -> dict[str, Any]:
    """Create a conservative, review-required manifest for a detected project."""
    import platform
    import sys

    project_id = re.sub(r"[^A-Za-z0-9._-]+", "-", project.name.lower()).strip("-._") or "project"
    target_id = f"{platform.system().lower()}-{platform.machine().lower()}"
    if project.kind == "cmake":
        steps = [
            {"step_id": "configure", "dependencies": [], "toolchain": "cmake",
             "argv": ["cmake", "-S", "{project}", "-B", "{output}", "-DCMAKE_BUILD_TYPE=Release"]},
            {"step_id": "compile", "dependencies": ["configure"], "toolchain": "cmake",
             "argv": ["cmake", "--build", "{output}", "--config", "Release", "--parallel"]},
        ]
    elif project.kind == "cargo":
        steps = [{"step_id": "compile", "dependencies": [], "toolchain": "cargo",
                  "argv": ["cargo", "build", "--manifest-path", "{project}/Cargo.toml", "--release"]}]
    elif project.kind == "dotnet":
        manifest = str(project.manifest)
        steps = [{"step_id": "publish", "dependencies": [], "toolchain": "dotnet",
                  "argv": ["dotnet", "publish", manifest, "-c", "Release", "--no-self-contained", "-o", "{output}",
                           "-p:BaseIntermediateOutputPath={output}/obj/", "-p:MSBuildProjectExtensionsPath={output}/obj/"]}]
    elif project.kind == "go":
        steps = [{"step_id": "test", "dependencies": [], "toolchain": "go",
                  "argv": ["go", "test", "-mod=readonly", "./..."]}]
    elif project.kind == "python":
        steps = [{"step_id": "test", "dependencies": [], "toolchain": "python",
                  "argv": [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]}]
    elif project.kind == "node":
        steps = [{"step_id": "test", "dependencies": [], "toolchain": "npm",
                  "argv": ["npm", "test", "--if-present"]}]
    elif project.kind == "java":
        steps = [{"step_id": "test", "dependencies": [], "toolchain": "maven",
                  "argv": ["mvn", "-B", "test"]}]
    else:
        steps = [{"step_id": "build", "dependencies": [], "toolchain": "make",
                  "argv": ["make", "-j2"]}]
    return {"schema": SCHEMA, "project_id": project_id, "name": project.name,
            "version": "0.1.0", "description": "", "targets": [
                {"target_id": target_id, "maturity": "partial", "steps": steps}]}


def write_starter_manifest(project: Any, destination: Path | None = None, *, overwrite: bool = False) -> Path:
    target = destination or (project.root / "builder-upt.json")
    if target.exists() and not overwrite:
        raise ManifestError(f"Manifest already exists: {target}")
    data = starter_manifest(project)
    validate_manifest(data)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(target)
    return target


def validate_manifest(data: Any) -> None:
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ManifestError(f"Manifest schema must be {SCHEMA}")

    _require_id(data.get("project_id"), "project_id")
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        raise ManifestError("Project name is required")
    if len(data["name"]) > 160:
        raise ManifestError("Project name is too long (maximum 160 characters)")
    version = data.get("version")
    if version is not None and (not isinstance(version, str) or not _VERSION_RE.fullmatch(version)):
        raise ManifestError("version must follow MAJOR.MINOR.PATCH SemVer syntax")
    description = data.get("description", "")
    if not isinstance(description, str) or len(description) > 4000:
        raise ManifestError("description must be a string of at most 4000 characters")

    targets = data.get("targets")
    if not isinstance(targets, list) or not targets:
        raise ManifestError("At least one target is required")
    if len(targets) > 64:
        raise ManifestError("A manifest may declare at most 64 targets")

    target_ids: set[str] = set()
    for target in targets:
        if not isinstance(target, dict):
            raise ManifestError("Target entries must be objects")
        target_id = _require_id(target.get("target_id"), "target_id")
        if target_id in target_ids:
            raise ManifestError(f"Duplicate target ID: {target_id}")
        target_ids.add(target_id)

        maturity = target.get("maturity", "partial")
        if not isinstance(maturity, str) or maturity not in {"verified", "partial", "experimental"}:
            raise ManifestError(f"Unsupported target maturity: {maturity}")
        steps = target.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ManifestError(f"Target {target_id} must declare build steps")
        if len(steps) > 256:
            raise ManifestError(f"Target {target_id} declares too many build steps")

        step_ids: set[str] = set()
        for step in steps:
            if not isinstance(step, dict):
                raise ManifestError("Build steps must be objects")
            sid = _require_id(step.get("step_id"), "step_id")
            if sid in step_ids:
                raise ManifestError(f"Duplicate step ID {sid} in target {target_id}")
            step_ids.add(sid)

            toolchain = step.get("toolchain", "")
            if not isinstance(toolchain, str) or len(toolchain) > 80:
                raise ManifestError(f"Invalid toolchain name for step {sid}")
            argv = step.get("argv")
            if not isinstance(argv, list) or not argv or len(argv) > 256:
                raise ManifestError(f"Step {sid} must have a non-empty argv string array")
            if not all(isinstance(x, str) and x and "\x00" not in x for x in argv):
                raise ManifestError(f"Step {sid} argv must contain non-empty strings without NUL characters")
            if sum(len(x) for x in argv) > 32768:
                raise ManifestError(f"Step {sid} command exceeds the 32768-character limit")

            dependencies = step.get("dependencies", [])
            if not isinstance(dependencies, list) or not all(isinstance(x, str) and x for x in dependencies):
                raise ManifestError(f"Step {sid} dependencies must be a string array")
            if len(set(dependencies)) != len(dependencies) or sid in dependencies:
                raise ManifestError(f"Step {sid} has duplicate or self dependencies")

            artifacts = step.get("expected_artifacts", [])
            if not isinstance(artifacts, list) or not all(isinstance(x, str) for x in artifacts):
                raise ManifestError(f"Step {sid} expected_artifacts must be a string array")
            for artifact in artifacts:
                _validate_relative_path(artifact, f"Expected artifact in step {sid}")

            timeout = step.get("timeout_seconds", 1800)
            if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout < 1 or timeout > 86400:
                raise ManifestError(f"Invalid timeout for step {sid}")

        unknown = [[step["step_id"], dep] for step in steps for dep in step.get("dependencies", []) if dep not in step_ids]
        if unknown:
            raise ManifestError(f"Target {target_id} has unresolved dependencies: {unknown}")
