from __future__ import annotations

import json
import os
import re
import stat
from pathlib import Path
from typing import Any

from .errors import ManifestError

SCHEMA = "builder-upt.project.v1"
VALID_MATURITIES = {"verified", "partial", "experimental"}

MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_TARGETS = 128
MAX_STEPS_PER_TARGET = 512
MAX_TOTAL_STEPS = 2048
MAX_ARGUMENTS = 256
MAX_ARGUMENT_BYTES = 32_768
MAX_TEXT_LENGTH = 4096
MAX_ARTIFACT_PATH_LENGTH = 1024

_PROJECT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_TARGET_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_STEP_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_TOOLCHAIN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")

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


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_non_json_constant(value: str) -> None:
    raise ManifestError(f"Non-standard JSON numeric constant is not allowed: {value}")


def load_manifest(path: Path) -> dict[str, Any]:
    """Read a bounded UTF-8 manifest and reject ambiguous/non-standard JSON."""
    source = Path(path).expanduser()
    try:
        if source.is_symlink():
            raise ManifestError("Manifest path must be a regular, non-symlink file")
        flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY
        descriptor = os.open(source, flags)
        try:
            if source.is_symlink():
                raise ManifestError("Manifest path was replaced by a symbolic link")
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise ManifestError("Manifest path must be a regular, non-symlink file")
            if metadata.st_size > MAX_MANIFEST_BYTES:
                raise ManifestError(
                    f"Manifest exceeds the {MAX_MANIFEST_BYTES}-byte size limit"
                )
            chunks = bytearray()
            with os.fdopen(descriptor, "rb", closefd=True) as stream:
                descriptor = -1
                while True:
                    chunk = stream.read(min(64 * 1024, MAX_MANIFEST_BYTES + 1 - len(chunks)))
                    if not chunk:
                        break
                    chunks.extend(chunk)
                    if len(chunks) > MAX_MANIFEST_BYTES:
                        raise ManifestError(
                            f"Manifest exceeds the {MAX_MANIFEST_BYTES}-byte size limit"
                        )
            raw = bytes(chunks)
        finally:
            if descriptor >= 0:
                os.close(descriptor)
        text = raw.decode("utf-8")
        data = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_json_constant,
        )
    except ManifestError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ManifestError(f"Cannot read project manifest: {exc}") from exc
    validate_manifest(data)
    return data


def _non_empty_text(value: Any, *, maximum: int = MAX_TEXT_LENGTH) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value) <= maximum
        and not any(ord(character) < 32 or ord(character) == 127 for character in value)
    )


def _text_array(
    value: Any,
    field: str,
    *,
    allow_empty: bool,
    maximum_items: int,
    maximum_item_length: int = MAX_TEXT_LENGTH,
) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value):
        qualifier = "an array" if allow_empty else "a non-empty array"
        raise ManifestError(f"{field} must be {qualifier} of non-empty strings")
    if len(value) > maximum_items:
        raise ManifestError(f"{field} exceeds the {maximum_items}-item limit")
    for index, item in enumerate(value):
        if not _non_empty_text(item, maximum=maximum_item_length):
            raise ManifestError(f"{field}[{index}] must be a bounded non-empty string")
    return value


def _validate_artifact_path(value: str, field: str) -> str:
    if (
        len(value) > MAX_ARTIFACT_PATH_LENGTH
        or value != value.strip()
        or "\\" in value
        or value.startswith("/")
        or ":" in value
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        raise ManifestError(f"{field} must be a canonical relative artifact path")
    parts = value.split("/")
    if any(part in {"", ".", ".."} or part.endswith((".", " ")) for part in parts):
        raise ManifestError(f"{field} must not contain empty, dot or non-canonical path segments")
    windows_reserved = {"con", "prn", "aux", "nul"}
    windows_reserved.update(f"com{index}" for index in range(1, 10))
    windows_reserved.update(f"lpt{index}" for index in range(1, 10))
    if any(part.split(".", 1)[0].casefold() in windows_reserved for part in parts):
        raise ManifestError(f"{field} contains a Windows-reserved path component")
    reserved = {"builder-upt-receipt.json", ".builder-upt.lock"}
    if any(part.casefold() in reserved for part in parts):
        raise ManifestError(f"{field} uses a Builder-UPT reserved output name")
    return value


def validate_manifest(data: Any) -> None:
    """Validate structure, bounded values, unique outputs and dependency references.

    Dependency ordering and cycle reporting belong to the planner. This layer
    guarantees that every declared edge points to a step in the same target.
    """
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
    if len(targets) > MAX_TARGETS:
        raise ManifestError(f"Manifest exceeds the {MAX_TARGETS}-target limit")

    target_ids: set[str] = set()
    total_steps = 0
    for target_index, target in enumerate(targets):
        if not isinstance(target, dict):
            raise ManifestError("Target entries must be objects")

        allowed_target = {"target_id", "maturity", "steps"}
        unsupported_target = set(target) - allowed_target
        if unsupported_target:
            raise ManifestError(f"Unsupported target fields: {sorted(unsupported_target)}")

        target_id = target.get("target_id")
        if not isinstance(target_id, str) or not _TARGET_ID.fullmatch(target_id):
            raise ManifestError("Target ID is missing or is not canonical")
        if target_id in target_ids:
            raise ManifestError(f"Target IDs must be unique: {target_id}")
        target_ids.add(target_id)

        maturity = target.get("maturity", "partial")
        if not isinstance(maturity, str) or maturity not in VALID_MATURITIES:
            raise ManifestError(f"Unsupported target maturity: {maturity!r}")

        steps = target.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ManifestError(f"Target {target_id} must declare build steps")
        if len(steps) > MAX_STEPS_PER_TARGET:
            raise ManifestError(
                f"Target {target_id} exceeds the {MAX_STEPS_PER_TARGET}-step limit"
            )
        total_steps += len(steps)
        if total_steps > MAX_TOTAL_STEPS:
            raise ManifestError(f"Manifest exceeds the {MAX_TOTAL_STEPS}-step total limit")

        step_ids: set[str] = set()
        dependencies_by_step: dict[str, list[str]] = {}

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
            if not isinstance(step_id, str) or not _STEP_ID.fullmatch(step_id):
                raise ManifestError(f"Step ID in target {target_id} is missing or not canonical")
            if step_id in step_ids:
                raise ManifestError(f"Step IDs must be unique in target {target_id}: {step_id}")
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

        for step_id, dependencies in dependencies_by_step.items():
            missing = sorted(set(dependencies) - step_ids)
            if missing:
                raise ManifestError(
                    f"Step {step_id} references unknown dependencies: {missing}"
                )
