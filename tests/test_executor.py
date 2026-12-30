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


def test_concurrent_builds_cannot_share_the_same_output_cache(tmp_path, monkeypatch):
    import threading
    import builder_upt.executor as executor

    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (BuildStep("slow", (), "python", ("python", "--version")),),
    )
    entered = threading.Event()
    release = threading.Event()
    first_errors = []

    def blocking_command(*args, **kwargs):
        entered.set()
        if not release.wait(timeout=5):
            raise AssertionError("test did not release the first build")
        return {
            "exit_code": 0,
            "duration_seconds": 0.01,
            "output_tail": "finished",
            "timed_out": False,
            "cancelled": False,
        }

    monkeypatch.setattr(executor, "_run_streaming", blocking_command)

    def first_build():
        try:
            executor.run_plan(plan, source, output=output, confirm=True)
        except Exception as exc:  # surfaced in the main test thread below
            first_errors.append(exc)

    worker = threading.Thread(target=first_build, daemon=True)
    worker.start()
    assert entered.wait(timeout=3)

    try:
        with pytest.raises(SafetyError, match="already locked"):
            executor.run_plan(plan, source, output=output, confirm=True)
    finally:
        release.set()
        worker.join(timeout=5)

    assert not worker.is_alive()
    assert first_errors == []
    assert (output / "builder-upt-receipt.json").is_file()


def test_cancel_event_stops_command_and_writes_cancelled_receipt(tmp_path):
    import json
    import threading

    source = tmp_path / "src"
    source.mkdir()
    output = tmp_path / "cache"
    cancel_event = threading.Event()
    plan = BuildPlan(
        "builder-upt.build-plan.v1",
        "demo",
        "test",
        "verified",
        (BuildStep("long-running", (), "python", (
            "python", "-c", "import time; print('ready', flush=True); time.sleep(30)"
        )),),
    )

    def cancel_after_start(line):
        if line == "ready":
            cancel_event.set()

    with pytest.raises(BuildError, match="cancelled"):
        run_plan(
            plan,
            source,
            output=output,
            confirm=True,
            log=cancel_after_start,
            cancel_event=cancel_event,
        )

    receipt = json.loads((output / "builder-upt-receipt.json").read_text(encoding="utf-8"))
    assert receipt["status"] == "cancelled"
    assert receipt["steps"][0]["status"] == "cancelled"
