from __future__ import annotations

import unittest
from unittest.mock import patch

from builder_upt.application import main


class ApplicationEntrypointTests(unittest.TestCase):
    def test_no_arguments_launches_desktop_workbench(self) -> None:
        with patch("builder_upt.application._run_desktop", return_value=0) as launch:
            self.assertEqual(main([]), 0)
        launch.assert_called_once_with()

    def test_explicit_gui_alias_launches_desktop_workbench(self) -> None:
        with patch("builder_upt.application._run_desktop", return_value=0) as launch:
            self.assertEqual(main(["gui"]), 0)
        launch.assert_called_once_with()

    def test_cli_commands_are_forwarded_without_rewriting(self) -> None:
        with patch("builder_upt.cli.main", return_value=7) as cli:
            self.assertEqual(main(["doctor"]), 7)
        cli.assert_called_once_with(["doctor"])

    def test_gui_rejects_unexpected_arguments(self) -> None:
        self.assertEqual(main(["gui", "--unsafe"]), 2)



    def test_gui_module_is_only_a_compatibility_alias(self) -> None:
        from builder_upt.desktop import BuilderWorkbench as canonical
        from builder_upt.gui import BuilderWorkbench as compatibility

        self.assertIs(compatibility, canonical)

    def test_legacy_gui_console_entrypoint_routes_to_application(self) -> None:
        from desktop import builder_upt as legacy

        with patch("desktop.builder_upt.application_main", return_value=0) as launch:
            self.assertEqual(legacy.main(), 0)
        launch.assert_called_once_with(["gui"])


if __name__ == "__main__":
    unittest.main()



def test_gui_module_is_only_a_compatibility_alias() -> None:
    from builder_upt.desktop import BuilderWorkbench as canonical
    from builder_upt.gui import BuilderWorkbench as compatibility
    assert compatibility is canonical


def test_legacy_gui_entrypoint_routes_to_application(monkeypatch) -> None:
    from desktop import builder_upt as legacy
    calls = []
    def fake_application_main(arguments):
        calls.append(arguments)
        return 0
    monkeypatch.setattr(legacy, "application_main", fake_application_main)
    assert legacy.main() == 0
    assert calls == [["gui"]]
