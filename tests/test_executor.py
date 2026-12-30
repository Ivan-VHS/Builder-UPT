from pathlib import Path
import pytest
from builder_upt.errors import BuildError, SafetyError
from builder_upt.models import BuildPlan, BuildStep
from builder_upt.executor import run_plan
from builder_upt.safety import validate_relative_artifact

def test_execution_requires_explicit_confirmation(tmp_path):
    plan=BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (BuildStep("version", (), "python", ("python", "--version")),))
    source=tmp_path/"src"; source.mkdir()
    with pytest.raises(SafetyError): run_plan(plan, source, output=tmp_path/"cache", confirm=False)

def test_execution_writes_receipt_to_external_cache(tmp_path):
    plan=BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (BuildStep("version", (), "python", ("python", "--version")),))
    source=tmp_path/"src"; source.mkdir()
    output=tmp_path/"cache"
    receipt=run_plan(plan, source, output=output, confirm=True)
    assert receipt["status"] == "succeeded"
    assert (output/"builder-upt-receipt.json").is_file()

def test_expected_artifact_is_verified_by_sha256(tmp_path):
    plan=BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (
        BuildStep("make", (), "python", ("python", "-c", "from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(b'abc')", str(tmp_path/"cache"/"sample.bin")), ("sample.bin",)),
    ))
    source=tmp_path/"src"; source.mkdir()
    output=tmp_path/"cache"
    receipt=run_plan(plan, source, output=output, confirm=True)
    assert receipt["artifacts"][0]["status"] == "verified"
    assert receipt["artifacts"][0]["digest"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

def test_missing_expected_artifact_fails(tmp_path):
    plan=BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (
        BuildStep("noop", (), "python", ("python", "-c", "print('done')"), ("missing.bin",)),
    ))
    source=tmp_path/"src"; source.mkdir()
    output = tmp_path / "cache"
    with pytest.raises(BuildError, match="Expected artifact is missing"):
        run_plan(plan, source, output=output, confirm=True)
    import json
    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["artifacts"][0]["status"] == "missing"


@pytest.mark.parametrize("relative", [
    "../escape.bin",
    "C:/outside.bin",
    "folder\\\\nested.bin",
    "./artifact.bin",
    "folder//artifact.bin",
    "",
])
def test_artifact_paths_must_be_portable_and_canonical(tmp_path, relative):
    root = tmp_path / "cache"
    root.mkdir()
    with pytest.raises(SafetyError):
        validate_relative_artifact(root, relative)


def test_artifact_symlink_cannot_escape_output_root(tmp_path):
    root = tmp_path / "cache"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = root / "linked"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")
    with pytest.raises(SafetyError):
        validate_relative_artifact(root, "linked/artifact.bin")



def test_nonzero_exit_persists_a_failed_build_receipt(tmp_path):
    import json
    from builder_upt.errors import BuildError

    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan(
        "builder-upt.build-plan.v1", "demo", "test", "verified",
        (BuildStep("fail", (), "python", ("python", "-c", "raise SystemExit(9)")),),
    )

    with pytest.raises(BuildError, match="exit code 9"):
        run_plan(plan, source, output=output, confirm=True)

    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["failure"]["code"] == "BUILDER-E040"
    assert receipt["steps"][0]["exit_code"] == 9
    assert receipt["steps"][0]["status"] == "failed"


def test_rejected_shell_command_persists_a_failed_build_receipt(tmp_path):
    import json
    from builder_upt.errors import SafetyError

    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan(
        "builder-upt.build-plan.v1", "demo", "test", "verified",
        (BuildStep("unsafe", (), "shell", ("bash", "-c", "echo unsafe")),),
    )

    with pytest.raises(SafetyError):
        run_plan(plan, source, output=output, confirm=True)

    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["failure"]["code"] == "BUILDER-E050"
    assert receipt["steps"][0]["status"] == "rejected"



def test_timeout_persists_a_failed_build_receipt(tmp_path):
    import json

    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan(
        "builder-upt.build-plan.v1", "demo", "test", "verified",
        (BuildStep("wait", (), "python", ("python", "-c", "import time; time.sleep(10)"),
                   timeout_seconds=1),),
    )

    with pytest.raises(BuildError, match="timed out"):
        run_plan(plan, source, output=output, confirm=True)

    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["steps"][0]["status"] == "timeout"


def test_launch_failure_persists_a_failed_build_receipt(tmp_path):
    import json

    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "cache"
    missing_executable = str(tmp_path / "missing-tool")
    plan = BuildPlan(
        "builder-upt.build-plan.v1", "demo", "test", "verified",
        (BuildStep("launch", (), "missing", (missing_executable,)),),
    )

    with pytest.raises(BuildError, match="Cannot launch"):
        run_plan(plan, source, output=output, confirm=True)

    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["steps"][0]["status"] == "launch_failed"
