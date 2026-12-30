from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "builder_upt" / "desktop.py"
CLI = ROOT / "builder_upt" / "cli.py"


def test_runtime_policy_command_is_exposed_in_native_workbench() -> None:
    source = DESKTOP.read_text(encoding="utf-8")
    assert '("RUNTIME POLICY", self.show_runtime_policy)' in source
    assert 'label="Runtime policy calculator…"' in source
    assert "def show_runtime_policy(self)" in source
    assert 'arguments = ["runtime"]' in source
    assert 'self._run_cli_action(arguments, "Runtime policy")' in source


def test_runtime_policy_ui_does_not_start_a_build_or_mutate_host_state() -> None:
    source = DESKTOP.read_text(encoding="utf-8")
    method = source[source.index("def show_runtime_policy"):source.index("def _run_cli_action")]
    assert "scheduler" in method.lower() or "priority" in method.lower()
    assert "self.start_build" not in method
    assert "subprocess" not in method


def test_runtime_policy_cli_is_a_report_only_operation() -> None:
    source = CLI.read_text(encoding="utf-8")
    assert 'sub.add_parser("runtime"' in source
    assert '"execution_started": False' in source
