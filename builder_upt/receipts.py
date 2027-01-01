from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from .errors import BuildError
from .executor import MAX_BUILD_RECEIPT_BYTES, hash_regular_file
from .safety import validate_relative_artifact

_RECEIPT_SCHEMA = "builder-upt.build-receipt.v1"
_MAX_RECEIPT_BYTES = MAX_BUILD_RECEIPT_BYTES
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_VALID_STEP_STATES = {"success", "failed", "timeout", "launch_error"}


def verify_artifact_receipt(
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> tuple[str, str]:
    """Compare an expected artifact contract with one verified receipt row."""
    if not isinstance(expected, dict) or not isinstance(actual, dict):
        return "mismatch", "artifact receipt values must be objects"
    if expected.get("artifact_id") != actual.get("artifact_id"):
        return "mismatch", "artifact identity differs"
    if expected.get("target_id") != actual.get("target_id"):
        return "mismatch", "target identity differs"
    if actual.get("status") != "verified":
        return "pending", "artifact receipt is not verified"
    if expected.get("digest") != actual.get("digest"):
        return "mismatch", "artifact digest differs"
    return "ok", "artifact receipt matches the declared build contract"


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise BuildError(f"Build receipt has a duplicate JSON key: {key}")
        result[key] = value
    return result


def _read_receipt_bytes(source: Path) -> bytes:
    """Read a bounded regular receipt through one no-follow descriptor."""
    if source.is_symlink():
        raise BuildError("Build receipt must be a regular, non-symlink file")
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    descriptor = os.open(source, flags)
    try:
        if source.is_symlink():
            raise BuildError("Build receipt was replaced by a symbolic link")
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise BuildError("Build receipt must be a regular file")
        if metadata.st_size > _MAX_RECEIPT_BYTES:
            raise BuildError("Build receipt exceeds the configured size limit")
        chunks = bytearray()
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            while True:
                chunk = stream.read(min(64 * 1024, _MAX_RECEIPT_BYTES + 1 - len(chunks)))
                if not chunk:
                    break
                chunks.extend(chunk)
                if len(chunks) > _MAX_RECEIPT_BYTES:
                    raise BuildError("Build receipt exceeds the 16 MiB size limit")
        return bytes(chunks)
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def _parse_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value or len(value) > 64:
        raise BuildError(f"Build receipt {field} timestamp is invalid")
    try:
        normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise BuildError(f"Build receipt {field} timestamp is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise BuildError(f"Build receipt {field} timestamp must include a timezone")
    return parsed


def verify_build_receipt(
    receipt_path: Path,
    *,
    output_root: Path | None = None,
    verify_artifacts: bool = True,
) -> dict[str, Any]:
    """Verify a receipt checksum, plan binding, step states and artifact bytes.

    The receipt checksum detects accidental corruption; it is not a signature
    and does not authenticate who produced the receipt.
    """
    source = receipt_path.expanduser()
    try:
        raw = _read_receipt_bytes(source)
        receipt = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda value: (_ for _ in ()).throw(
                BuildError(f"Non-standard receipt numeric constant: {value}")
            ),
        )
    except BuildError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise BuildError(f"Cannot read build receipt: {exc}") from exc

    if not isinstance(receipt, dict) or receipt.get("schema") != _RECEIPT_SCHEMA:
        raise BuildError("Unsupported or malformed build receipt")
    receipt_status = receipt.get("status")
    if not isinstance(receipt_status, str) or receipt_status not in {"succeeded", "failed"}:
        raise BuildError("Build receipt has an unsupported status")

    run_id = receipt.get("run_id")
    try:
        uuid.UUID(run_id)
    except (TypeError, ValueError, AttributeError) as exc:
        raise BuildError("Build receipt run_id is not a UUID") from exc

    plan_sha = receipt.get("plan_sha256")
    if not isinstance(plan_sha, str) or not _SHA256.fullmatch(plan_sha):
        raise BuildError("Build receipt plan_sha256 is malformed")

    started = _parse_timestamp(receipt.get("started_at"), "started_at")
    finished = _parse_timestamp(receipt.get("finished_at"), "finished_at")
    if finished < started:
        raise BuildError("Build receipt finished_at precedes started_at")

    expected_digest = receipt.get("receipt_sha256")
    if not isinstance(expected_digest, str) or not _SHA256.fullmatch(expected_digest):
        raise BuildError("Build receipt checksum is missing or malformed")
    payload = dict(receipt)
    payload.pop("receipt_sha256", None)
    actual_digest = hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    if actual_digest != expected_digest:
        raise BuildError("Build receipt SHA-256 checksum mismatch")

    steps = receipt.get("steps")
    artifacts = receipt.get("artifacts")
    if not isinstance(steps, list) or len(steps) > 512:
        raise BuildError("Build receipt steps must be an array of at most 512 entries")
    if not isinstance(artifacts, list) or len(artifacts) > 20_000:
        raise BuildError("Build receipt artifacts must be a bounded array")

    seen_steps: set[str] = set()
    for step in steps:
        if not isinstance(step, dict):
            raise BuildError("Build receipt contains a malformed step entry")
        step_id = step.get("step_id")
        status = step.get("status")
        if not isinstance(step_id, str) or not step_id or step_id in seen_steps:
            raise BuildError("Build receipt contains a missing or duplicate step ID")
        if not isinstance(status, str) or status not in _VALID_STEP_STATES:
            raise BuildError(f"Build receipt has an invalid status for step {step_id}")
        seen_steps.add(step_id)

    if receipt_status == "succeeded" and (
        not steps or any(step.get("status") != "success" for step in steps)
    ):
        raise BuildError("Successful receipt contains a non-successful build step")

    verified_artifacts = 0
    root = (output_root or source.parent).expanduser().resolve()
    seen_artifacts: set[str] = set()
    for item in artifacts:
        if not isinstance(item, dict):
            raise BuildError("Build receipt contains a malformed artifact entry")
        if item.get("status") != "verified":
            raise BuildError("Build receipt contains an artifact that is not verified")
        relative = item.get("path")
        artifact_id = item.get("artifact_id")
        step_id = item.get("step_id")
        size = item.get("size")
        digest = item.get("digest")
        if (
            not isinstance(relative, str)
            or relative != artifact_id
            or not isinstance(step_id, str)
            or step_id not in seen_steps
            or type(size) is not int
            or size < 0
            or not isinstance(digest, str)
            or not _SHA256.fullmatch(digest)
        ):
            raise BuildError("Build receipt contains an invalid artifact declaration")
        key = relative.casefold()
        if key in seen_artifacts:
            raise BuildError(f"Build receipt contains a duplicate artifact path: {relative}")
        seen_artifacts.add(key)

        if verify_artifacts:
            path = validate_relative_artifact(root, relative)
            if not path.is_file():
                raise BuildError(f"Receipt artifact is missing: {relative}")
            try:
                actual_size, actual_digest = hash_regular_file(path)
            except OSError as exc:
                raise BuildError(f"Cannot safely hash receipt artifact {relative}: {exc}") from exc
            if actual_size != size:
                raise BuildError(f"Receipt artifact size mismatch: {relative}")
            if actual_digest != digest:
                raise BuildError(f"Receipt artifact SHA-256 mismatch: {relative}")
        verified_artifacts += 1

    if receipt_status == "succeeded" and not artifacts and any(
        item.get("status") != "success" for item in steps
    ):
        raise BuildError("Build receipt is internally inconsistent")

    return {
        "valid": True,
        "status": receipt_status,
        "run_id": run_id,
        "plan_sha256": plan_sha,
        "receipt_sha256": actual_digest,
        "steps": len(steps),
        "artifacts_verified": verified_artifacts,
    }
