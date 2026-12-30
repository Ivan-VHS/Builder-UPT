from builder_upt.receipts import verify_artifact_receipt, verify_build_receipt
import hashlib
import json
import uuid
import pytest
from builder_upt.errors import BuildError

def test_receipt_identity_target_digest_and_status():
    expected={"artifact_id":"app.exe", "target_id":"windows-x64", "digest":"abc"}
    assert verify_artifact_receipt(expected, {**expected, "status":"verified"})[0] == "ok"
    assert verify_artifact_receipt(expected, {**expected, "digest":"other", "status":"verified"})[0] == "mismatch"
    assert verify_artifact_receipt(expected, {**expected, "status":"pending"})[0] == "pending"



def test_build_receipt_verifier_detects_receipt_tampering(tmp_path):
    receipt = {
        "schema": "builder-upt.build-receipt.v1",
        "run_id": str(uuid.uuid4()),
        "plan_sha256": "a" * 64,
        "project_id": "demo",
        "target_id": "linux-x64",
        "plan_schema": "builder-upt.build-plan.v1",
        "started_at": "2026-12-30T10:00:00+00:00",
        "finished_at": "2026-12-30T10:00:01+00:00",
        "output_directory": str(tmp_path),
        "steps": [
            {"step_id": "build", "status": "success", "exit_code": 0}
        ],
        "artifacts": [],
        "status": "succeeded",
    }
    receipt["receipt_sha256"] = hashlib.sha256(
        json.dumps(
            receipt,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    path = tmp_path / "builder-upt-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")

    assert verify_build_receipt(path)["valid"] is True

    receipt["target_id"] = "other-target"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(BuildError, match="checksum mismatch"):
        verify_build_receipt(path)


def test_build_receipt_verifier_rejects_failed_step_in_success_receipt(tmp_path):
    receipt = {
        "schema": "builder-upt.build-receipt.v1",
        "run_id": str(uuid.uuid4()),
        "plan_sha256": "b" * 64,
        "project_id": "demo",
        "target_id": "linux-x64",
        "plan_schema": "builder-upt.build-plan.v1",
        "started_at": "2026-12-30T10:00:00+00:00",
        "finished_at": "2026-12-30T10:00:01+00:00",
        "output_directory": str(tmp_path),
        "steps": [{"step_id": "build", "status": "failed", "exit_code": 1}],
        "artifacts": [],
        "status": "succeeded",
    }
    receipt["receipt_sha256"] = hashlib.sha256(
        json.dumps(
            receipt,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    path = tmp_path / "builder-upt-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(BuildError, match="non-successful build step"):
        verify_build_receipt(path)



def test_receipt_verifier_rejects_symlink_receipt_paths(tmp_path):
    real = tmp_path / "real-receipt.json"
    real.write_text("{}", encoding="utf-8")
    link = tmp_path / "builder-upt-receipt.json"
    try:
        link.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(BuildError, match="non-symlink"):
        verify_build_receipt(link)


def test_receipt_verifier_enforces_input_size_limit(tmp_path, monkeypatch):
    import builder_upt.receipts as receipts

    path = tmp_path / "builder-upt-receipt.json"
    path.write_text(" " * 17, encoding="utf-8")
    monkeypatch.setattr(receipts, "_MAX_RECEIPT_BYTES", 16)
    with pytest.raises(BuildError, match="configured size limit"):
        verify_build_receipt(path)
