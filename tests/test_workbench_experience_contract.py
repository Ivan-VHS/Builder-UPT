from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "builder_upt" / "desktop.py"
EXECUTOR = ROOT / "builder_upt" / "executor.py"


def _source(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _method(source: str, name: str) -> str:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return ast.get_source_segment(source, node) or ""
    raise AssertionError(f"method not found: {name}")


def test_native_workbench_exposes_the_full_pipeline() -> None:
    source = _source(DESKTOP)
    layout = _method(source, "_layout")
    for stage in ("INSPECT", "PLAN", "REVIEW", "BUILD", "VERIFY", "PACKAGE"):
        assert f'"{stage}"' in layout
    pipeline = _method(source, "_set_pipeline")
    assert "completed" in pipeline and "active" in pipeline


def test_step_graph_exposes_dependencies_toolchain_and_timeout() -> None:
    source = _source(DESKTOP)
    layout = _method(source, "_layout")
    assert 'columns=("step", "dependencies", "toolchain", "timeout")' in layout
    details = _method(source, "_show_step_details")
    assert "step.dependencies" in details
    assert "step.toolchain" in details
    assert "step.timeout_seconds" in details
    assert "enumerate(step.argv)" in details
    assert "step.expected_artifacts" in details


def test_exact_argument_vector_is_reviewed_and_copyable() -> None:
    source = _source(DESKTOP)
    start = _method(source, "start_build")
    assert "messagebox.askyesno" in start
    assert "json.dumps(list(step.argv)" in start
    copy = _method(source, "copy_selected_argv")
    assert "json.dumps(list(step.argv)" in copy
    assert "clipboard_append" in copy


def test_build_cancellation_is_connected_to_the_executor() -> None:
    source = _source(DESKTOP)
    assert "self.cancel_event = threading.Event()" in source
    cancel = _method(source, "cancel_build")
    assert "self.cancel_event.set()" in cancel
    worker = _method(source, "_build_worker")
    assert "cancel_event=self.cancel_event" in worker
    executor = _source(EXECUTOR)
    assert "cancel_event: threading.Event | None = None" in executor
    assert '"cancelled": cancelled' in executor
    assert 'status="cancelled"' in executor


def test_artifact_inspector_reports_path_size_and_digest() -> None:
    render = _method(_source(DESKTOP), "_populate_artifacts")
    assert "item.get('path'" in render
    assert "item.get('size'" in render
    assert "item.get('digest'" in render
    assert "item.get('status'" in render


def test_packaging_requires_content_review_and_generates_checksums() -> None:
    package = _method(_source(DESKTOP), "package_project")
    assert "collect_files(source_root)" in package
    assert "messagebox.askyesno" in package
    assert "create_portable_zip" in package
    assert "write_checksums" in package


def test_console_output_is_bounded_and_application_uses_native_tk() -> None:
    source = _source(DESKTOP)
    append = _method(source, "_append")
    assert "200_000" in append
    assert "150_000" in append
    assert "import tkinter as tk" in source
    assert "from tkinter import" in source


def test_failed_or_cancelled_build_requires_fresh_plan_before_retry() -> None:
    source = _source(DESKTOP)
    poll = _method(source, "_poll")
    assert "self.plan = None" in poll
    assert 'self.build_button.configure(state="disabled")' in poll
    assert "REVALIDATE PLAN BEFORE RETRY" in poll
