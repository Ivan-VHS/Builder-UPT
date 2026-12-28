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


if __name__ == "__main__":
    unittest.main()
