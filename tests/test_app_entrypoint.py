from __future__ import annotations

import sys
import types
import unittest
from unittest.mock import patch

from builder_upt import app


class UnifiedEntrypointTests(unittest.TestCase):
    def test_cli_commands_use_the_shared_cli(self) -> None:
        with patch("builder_upt.cli.main", return_value=7) as cli_main:
            self.assertEqual(app.main(["inspect", "."]), 7)
        cli_main.assert_called_once_with(["inspect", "."])

    def test_no_arguments_open_the_native_workbench(self) -> None:
        launched = []

        class Workbench:
            def mainloop(self) -> None:
                launched.append(True)

        fake_gui = types.ModuleType("builder_upt.gui")
        fake_gui.BuilderWorkbench = Workbench
        with patch.dict(sys.modules, {"builder_upt.gui": fake_gui}):
            self.assertEqual(app.main([]), 0)
        self.assertEqual(launched, [True])

    def test_gui_alias_opens_the_same_workbench(self) -> None:
        launched = []

        class Workbench:
            def mainloop(self) -> None:
                launched.append(True)

        fake_gui = types.ModuleType("builder_upt.gui")
        fake_gui.BuilderWorkbench = Workbench
        with patch.dict(sys.modules, {"builder_upt.gui": fake_gui}):
            self.assertEqual(app.main(["gui"]), 0)
        self.assertEqual(launched, [True])


if __name__ == "__main__":
    unittest.main()
