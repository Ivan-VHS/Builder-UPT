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
    with pytest.raises(Exception, match="Expected artifact is missing"):
        run_plan(plan, source, output=tmp_path/"cache", confirm=True)


def test_failed_build_writes_failure_receipt(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (
        BuildStep("fail", (), "python", ("python", "-c", "raise SystemExit(9)")),
    ))
    with pytest.raises(Exception, match="exit code 9"):
        run_plan(plan, source, output=output, confirm=True)
    import json
    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["steps"][0]["exit_code"] == 9


def test_output_and_project_tokens_are_expanded(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    code = "from pathlib import Path; import sys; Path(sys.argv[1]).write_text(sys.argv[2])"
    plan = BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (
        BuildStep("write", (), "python", ("python", "-c", code, "{output}/value.txt", "{project}"), ("value.txt",)),
    ))
    receipt = run_plan(plan, source, output=output, confirm=True)
    assert (output / "value.txt").read_text(encoding="utf-8") == str(source.resolve())
    assert receipt["artifacts"][0]["status"] == "verified"


def test_default_cache_paths_do_not_collide_for_same_named_projects(tmp_path):
    from builder_upt.executor import project_cache_path
    first = tmp_path / "one" / "same"
    second = tmp_path / "two" / "same"
    first.mkdir(parents=True)
    second.mkdir(parents=True)
    assert project_cache_path(first) != project_cache_path(second)


def test_timeout_writes_receipt_and_stops_command(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (
        BuildStep("sleep", (), "python", ("python", "-c", "import time; time.sleep(5)"), timeout_seconds=1),
    ))
    with pytest.raises(Exception, match="timed out"):
        run_plan(plan, source, output=output, confirm=True)
    import json
    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "failed"
    assert receipt["steps"][0]["status"] == "timeout"


def test_streaming_build_logs_command_output(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    logged = []
    plan = BuildPlan("builder-upt.build-plan.v1", "demo", "test", "verified", (
        BuildStep("say", (), "python", ("python", "-c", "print('live-output')")),
    ))
    run_plan(plan, source, output=output, confirm=True, log=logged.append)
    assert "live-output" in logged



def test_stale_expected_artifact_is_removed_before_step_execution(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    output.mkdir()
    stale = output / "stale.bin"
    stale.write_bytes(b"previous successful build")

    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (
            BuildStep(
                "noop",
                (),
                "python",
                ("python", "-c", "print('no new artifact')"),
                ("stale.bin",),
            ),
        ),
    )
    with pytest.raises(BuildError, match="missing from this run"):
        run_plan(plan, source, output=output, confirm=True)
    assert not stale.exists()


def test_build_child_does_not_receive_ambient_credentials(tmp_path, monkeypatch):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    monkeypatch.setenv("GITHUB_TOKEN", "must-not-leak")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "must-not-leak-either")

    code = (
        "import os; "
        "print('GITHUB_TOKEN=' + str('GITHUB_TOKEN' in os.environ)); "
        "print('AWS_SECRET_ACCESS_KEY=' + str('AWS_SECRET_ACCESS_KEY' in os.environ))"
    )
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (BuildStep("environment", (), "python", ("python", "-c", code)),),
    )
    receipt = run_plan(plan, source, output=output, confirm=True)
    tail = receipt["steps"][0]["output_tail"]
    assert "GITHUB_TOKEN=False" in tail
    assert "AWS_SECRET_ACCESS_KEY=False" in tail


def test_same_output_directory_is_exclusively_locked(tmp_path):
    import threading

    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    started = threading.Event()
    result: list[object] = []

    def log(line: str) -> None:
        if line.startswith("[sleep] starting"):
            started.set()

    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (BuildStep("sleep", (), "python", ("python", "-c", "import time; time.sleep(2)")),),
    )

    def first_build() -> None:
        try:
            result.append(run_plan(plan, source, output=output, confirm=True, log=log))
        except Exception as error:
            result.append(error)

    worker = threading.Thread(target=first_build, daemon=True)
    worker.start()
    assert started.wait(timeout=4)

    with pytest.raises(SafetyError, match="already locked"):
        run_plan(plan, source, output=output, confirm=True)

    worker.join(timeout=6)
    assert not worker.is_alive()
    assert len(result) == 1
    assert isinstance(result[0], dict)
    assert result[0]["status"] == "succeeded"


def test_success_receipt_is_self_checksummed_and_verifiable(tmp_path):
    from builder_upt.receipts import verify_build_receipt

    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    code = (
        "from pathlib import Path; import sys; "
        "Path(sys.argv[1]).write_bytes(b'verified bytes')"
    )
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (
            BuildStep(
                "build",
                (),
                "python",
                ("python", "-c", code, "{output}/artifact.bin"),
                ("artifact.bin",),
            ),
        ),
    )
    result = run_plan(plan, source, output=output, confirm=True)
    assert len(result["plan_sha256"]) == 64
    assert len(result["receipt_sha256"]) == 64
    verified = verify_build_receipt(output / "builder-upt-receipt.json")
    assert verified["valid"] is True
    assert verified["status"] == "succeeded"
    assert verified["artifacts_verified"] == 1

    (output / "artifact.bin").write_bytes(b"tampered")
    with pytest.raises(BuildError, match="SHA-256 mismatch"):
        verify_build_receipt(output / "builder-upt-receipt.json")


def test_invalid_plan_is_rejected_before_output_is_created(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "preview",
        "experimental",
        (BuildStep("noop", (), "python", ("python", "--version")),),
    )
    with pytest.raises(SafetyError, match="Experimental"):
        run_plan(plan, source, output=output, confirm=True)
    assert not output.exists()


def test_log_callback_failure_does_not_orphan_the_build_process(tmp_path):
    from builder_upt.executor import _run_streaming
    from builder_upt.safety import clean_environment
    import os
    import sys

    def broken_log(_line: str) -> None:
        raise RuntimeError("closed UI")

    result = _run_streaming(
        [sys.executable, "-c", "print('done')"],
        cwd=tmp_path,
        env=clean_environment(os.environ.copy()),
        timeout=5,
        log=broken_log,
    )
    assert result["exit_code"] == 0
    assert result["log_callback_errors"] >= 1



def test_streaming_output_redacts_secrets_before_log_callbacks(tmp_path):
    from builder_upt.executor import _run_streaming
    from builder_upt.safety import clean_environment
    import os
    import sys

    logged = []
    code = "print('GITHUB_TOKEN=ghp_" + "x" * 30 + "')"
    result = _run_streaming(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env=clean_environment(os.environ.copy()),
        timeout=5,
        log=logged.append,
    )
    assert result["exit_code"] == 0
    output = "\\n".join(logged)
    assert "ghp_" not in output
    assert "[REDACTED]" in output



def test_executor_rejects_excessive_artifact_declarations_before_output_creation(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    expected = tuple(f"artifact-{index}.bin" for index in range(20_001))
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (BuildStep("build", (), "python", ("python", "--version"), expected),),
    )
    with pytest.raises(SafetyError, match="20,000-artifact"):
        run_plan(plan, source, output=output, confirm=True)
    assert not output.exists()



def test_default_cache_paths_are_isolated_per_target(tmp_path):
    from builder_upt.executor import project_cache_path

    project = tmp_path / "same-project"
    project.mkdir()
    linux = project_cache_path(project, "linux-x64")
    windows = project_cache_path(project, "windows-x64")
    same = project_cache_path(project, "linux-x64")

    assert linux != windows
    assert linux == same
    assert linux.parent == windows.parent



def test_hash_regular_file_returns_size_and_digest_from_one_descriptor(tmp_path):
    import hashlib
    from builder_upt.executor import hash_regular_file

    payload = b"same-open-file"
    source = tmp_path / "artifact.bin"
    source.write_bytes(payload)
    size, digest = hash_regular_file(source)
    assert size == len(payload)
    assert digest == hashlib.sha256(payload).hexdigest()


def test_hash_regular_file_rejects_symlink_inputs(tmp_path):
    from builder_upt.executor import hash_regular_file

    target = tmp_path / "real.bin"
    target.write_bytes(b"real")
    link = tmp_path / "linked.bin"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(OSError, match="symbolic link"):
        hash_regular_file(link)



def test_executor_rejects_unhashable_dependency_values_as_safety_errors(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (BuildStep("build", ([{"not": "a dependency"}],), "python", ("python", "--version")),),
    )
    with pytest.raises(SafetyError, match="Invalid dependencies"):
        run_plan(plan, source, output=tmp_path / "cache", confirm=True)
    assert not (tmp_path / "cache").exists()
