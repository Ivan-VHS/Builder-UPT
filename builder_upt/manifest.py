from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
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
    if not _is_non_empty_string(data.get("project_id")):
        raise ManifestError("Project ID is required")
    if not _is_non_empty_string(data.get("name")):
        raise ManifestError("Project name is required")

    targets = data.get("targets")
    if not isinstance(targets, list) or not targets:
        raise ManifestError("At least one target is required")

    target_ids: set[str] = set()
    for target in targets:
        if not isinstance(target, dict):
            raise ManifestError("Target entries must be objects")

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
