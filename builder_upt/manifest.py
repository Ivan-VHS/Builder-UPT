from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .errors import ManifestError

SCHEMA = "builder-upt.project.v1"
VALID_MATURITIES = {"verified", "partial", "experimental"}


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot read project manifest: {exc}") from exc
    validate_manifest(data)
    return data


def _is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_manifest(data: Any) -> None:
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ManifestError(f"Manifest schema must be {SCHEMA}")

    allowed_root = {"schema", "project_id", "name", "version", "description", "targets"}
    unsupported_root = set(data) - allowed_root
    if unsupported_root:
        raise ManifestError(f"Unsupported project manifest fields: {sorted(unsupported_root)}")
    if "description" in data and not isinstance(data["description"], str):
        raise ManifestError("Project description must be a string")

    project_id = data.get("project_id")
    if not isinstance(project_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", project_id):
        raise ManifestError(
            "Project ID must start with a lowercase letter or digit and contain only lowercase letters, digits, '.', '_' or '-'"
        )
    if not _is_non_empty_string(data.get("name")):
        raise ManifestError("Project name is required")
    if not _is_non_empty_string(data.get("version")):
        raise ManifestError("Project version is required")

    targets = data.get("targets")
    if not isinstance(targets, list) or not targets:
        raise ManifestError("At least one target is required")

    target_ids: set[str] = set()
    for target in targets:
        if not isinstance(target, dict):
            raise ManifestError("Target entries must be objects")
        allowed_target = {"target_id", "maturity", "steps"}
        unsupported_target = set(target) - allowed_target
        if unsupported_target:
            raise ManifestError(f"Unsupported target fields: {sorted(unsupported_target)}")

        target_id = target.get("target_id")
        if not _is_non_empty_string(target_id) or target_id in target_ids:
            raise ManifestError("Target IDs must be non-empty and unique")
        target_ids.add(target_id)

        maturity = target.get("maturity", "partial")
        if not isinstance(maturity, str) or maturity not in VALID_MATURITIES:
            raise ManifestError(f"Unsupported target maturity: {maturity!r}")

        steps = target.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ManifestError(f"Target {target_id} must declare build steps")

        step_ids: set[str] = set()
        for step in steps:
            if not isinstance(step, dict):
                raise ManifestError("Build steps must be objects")
            allowed_step = {
                "step_id", "dependencies", "toolchain", "argv",
                "expected_artifacts", "timeout_seconds",
            }
            unsupported_step = set(step) - allowed_step
            if unsupported_step:
                sid = step.get("step_id", "<unknown>")
                raise ManifestError(
                    f"Unsupported fields in step {sid}: {sorted(unsupported_step)}"
                )

            step_id = step.get("step_id")
            if not _is_non_empty_string(step_id) or step_id in step_ids:
                raise ManifestError(f"Step IDs must be non-empty and unique in target {target_id}")
            step_ids.add(step_id)

            if not _is_non_empty_string(step.get("toolchain")):
                raise ManifestError(f"Step {step_id} must declare a non-empty toolchain")

            argv = step.get("argv")
            if not isinstance(argv, list) or not argv or not all(
                _is_non_empty_string(argument) for argument in argv
            ):
                raise ManifestError(f"Step {step_id} must have a non-empty argv string array")

            if "dependencies" not in step:
                raise ManifestError(
                    f"Step {step_id} must declare dependencies explicitly, even when empty"
                )
            dependencies = step["dependencies"]
            if not isinstance(dependencies, list) or not all(
                _is_non_empty_string(dependency) for dependency in dependencies
            ):
                raise ManifestError(f"Step {step_id} dependencies must be a string array")
            if len(dependencies) != len(set(dependencies)):
                raise ManifestError(f"Step {step_id} has duplicate dependencies")

            artifacts = step.get("expected_artifacts", [])
            if not isinstance(artifacts, list) or not all(
                _is_non_empty_string(artifact) for artifact in artifacts
            ):
                raise ManifestError(f"Step {step_id} expected_artifacts must be a string array")
            if len(artifacts) != len(set(artifacts)):
                raise ManifestError(f"Step {step_id} has duplicate expected artifacts")

            timeout = step.get("timeout_seconds", 1800)
            if type(timeout) is not int or not 1 <= timeout <= 86400:
                raise ManifestError(f"Invalid timeout for step {step_id}")


            step_id = step.get("step_id")
            if not _is_non_empty_string(step_id) or step_id in step_ids:
                raise ManifestError(f"Step IDs must be non-empty and unique in target {target_id}")
            step_ids.add(step_id)

            argv = step.get("argv")
            if not isinstance(argv, list) or not argv or not all(_is_non_empty_string(item) for item in argv):
                raise ManifestError(f"Step {step_id} must have a non-empty argv string array")

            dependencies = step.get("dependencies", [])
            if not isinstance(dependencies, list) or not all(_is_non_empty_string(item) for item in dependencies):
                raise ManifestError(f"Step {step_id} dependencies must be a non-empty string array")

            artifacts = step.get("expected_artifacts", [])
            if not isinstance(artifacts, list) or not all(_is_non_empty_string(item) for item in artifacts):
                raise ManifestError(f"Step {step_id} expected_artifacts must be a string array")

            timeout = step.get("timeout_seconds", 1800)
            if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 86400:
                raise ManifestError(f"Invalid timeout for step {step_id}")
