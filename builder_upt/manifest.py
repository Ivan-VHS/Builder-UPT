from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .errors import ManifestError

SCHEMA = "builder-upt.project.v1"
VALID_MATURITIES = {"verified", "partial", "experimental"}
_PROJECT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]*$")

_ALLOWED_ROOT = {"schema", "project_id", "name", "version", "description", "targets"}
_ALLOWED_TARGET = {"target_id", "maturity", "steps"}
_ALLOWED_STEP = {
    "step_id",
    "dependencies",
    "toolchain",
    "argv",
    "expected_artifacts",
    "timeout_seconds",
}


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot read project manifest: {exc}") from exc
    validate_manifest(data)
    return data


def _non_empty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


def _text_array(value: Any, field: str, *, allow_empty: bool) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value):
        qualifier = "an array" if allow_empty else "a non-empty array"
        raise ManifestError(f"{field} must be {qualifier} of non-empty strings")
    for index, item in enumerate(value):
        if not _non_empty_text(item):
            raise ManifestError(f"{field}[{index}] must be a non-empty string")
        if "\n" in item or "\r" in item:
            raise ManifestError(f"{field}[{index}] must not contain line breaks")
    return value


def validate_manifest(data: Any) -> None:
    """Validate the complete builder-upt.project.v1 manifest contract.

    Graph ordering and cycle reporting remain the planner's responsibility;
    this layer checks shape, identifiers, duplicate/missing edges and bounds.
    """
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ManifestError(f"Manifest schema must be {SCHEMA}")

    unknown_root = set(data) - _ALLOWED_ROOT
    if unknown_root:
        raise ManifestError(f"Unsupported project manifest fields: {sorted(unknown_root)}")

    project_id = data.get("project_id")
    if not isinstance(project_id, str) or not _PROJECT_ID.fullmatch(project_id):
        raise ManifestError(
            "Project ID must start with a lowercase letter or digit and contain only lowercase letters, digits, '.', '_' or '-'"
        )
    if not _non_empty_text(data.get("name")):
        raise ManifestError("Project name is required")
    if not _non_empty_text(data.get("version")):
        raise ManifestError("Project version is required")
    if "description" in data and not isinstance(data["description"], str):
        raise ManifestError("Project description must be a string")

    targets = data.get("targets")
    if not isinstance(targets, list) or not targets:
        raise ManifestError("At least one target is required")

    target_ids: set[str] = set()
    for target_index, target in enumerate(targets):
        if not isinstance(target, dict):
            raise ManifestError("Target entries must be objects")
        unknown_target = set(target) - _ALLOWED_TARGET
        if unknown_target:
            raise ManifestError(f"Unsupported target fields: {sorted(unknown_target)}")

        target_id = target.get("target_id")
        if not _non_empty_text(target_id) or target_id in target_ids:
            raise ManifestError("Target IDs must be non-empty and unique")
        target_ids.add(target_id)

        maturity = target.get("maturity", "partial")
        if not isinstance(maturity, str) or maturity not in VALID_MATURITIES:
            raise ManifestError(f"Unsupported target maturity: {maturity!r}")

        steps = target.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ManifestError(f"Target {target_id} must declare build steps")

        step_ids: set[str] = set()
        parsed_steps: list[tuple[str, list[str]]] = []
        for step_index, step in enumerate(steps):
            if not isinstance(step, dict):
                raise ManifestError("Build steps must be objects")
            unknown_step = set(step) - _ALLOWED_STEP
            if unknown_step:
                step_label = step.get("step_id", f"index {step_index}")
                raise ManifestError(
                    f"Unsupported fields in step {step_label}: {sorted(unknown_step)}"
                )

            step_id = step.get("step_id")
            if not _non_empty_text(step_id) or step_id != step_id.strip():
                raise ManifestError(
                    f"Step IDs must be non-empty canonical strings in target {target_id}"
                )
            if step_id in step_ids:
                raise ManifestError(
                    f"Step IDs must be unique in target {target_id}: {step_id}"
                )
            step_ids.add(step_id)

            toolchain = step.get("toolchain")
            if not _non_empty_text(toolchain):
                raise ManifestError(f"Step {step_id} must declare a non-empty toolchain")

            argv = _text_array(step.get("argv"), f"Step {step_id} argv", allow_empty=False)
            if "dependencies" not in step:
                raise ManifestError(
                    f"Step {step_id} must declare dependencies explicitly, even when empty"
                )
            dependencies = _text_array(
                step["dependencies"], f"Step {step_id} dependencies", allow_empty=True
            )
            if len(dependencies) != len(set(dependencies)):
                raise ManifestError(f"Step {step_id} has duplicate dependencies")
            if step_id in dependencies:
                raise ManifestError(f"Step {step_id} cannot depend on itself")

            artifacts = step.get("expected_artifacts", [])
            _text_array(
                artifacts, f"Step {step_id} expected_artifacts", allow_empty=True
            )

            timeout = step.get("timeout_seconds", 1800)
            if type(timeout) is not int or not 1 <= timeout <= 86400:
                raise ManifestError(f"Invalid timeout for step {step_id}")

            parsed_steps.append((step_id, dependencies))

        for step_id, dependencies in parsed_steps:
            missing = [dependency for dependency in dependencies if dependency not in step_ids]
            if missing:
                raise ManifestError(
                    f"Step {step_id} references unknown dependencies: {missing}"
                )
