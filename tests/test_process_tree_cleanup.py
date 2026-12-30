from __future__ import annotations

import os
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from builder_upt.executor import _run_streaming


class ProcessTreeCleanupTests(unittest.TestCase):
    def test_timeout_kills_the_direct_child(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory)
            outcome = _run_streaming(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                cwd=source,
                env=os.environ.copy(),
                timeout=1,
                log=None,
            )
            self.assertTrue(outcome["timed_out"])
            self.assertNotEqual(outcome["exit_code"], 0)

    @unittest.skipUnless(os.name == "posix", "process-group descendant test uses POSIX sessions")
    def test_timeout_kills_descendant_processes(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root / "descendant-survived.txt"
            child_code = (
                "import pathlib,sys,time; time.sleep(3); "
                "pathlib.Path(sys.argv[1]).write_text('survived', encoding='utf-8')"
            )
            parent_code = (
                "import subprocess,sys,time; "
                f"subprocess.Popen([sys.executable, '-c', {child_code!r}, sys.argv[1]]); "
                "time.sleep(30)"
            )
            outcome = _run_streaming(
                [sys.executable, "-c", parent_code, str(marker)],
                cwd=root,
                env=os.environ.copy(),
                timeout=1,
                log=None,
            )
            self.assertTrue(outcome["timed_out"])
            time.sleep(3.2)
            self.assertFalse(marker.exists(), "descendant must not survive the timed-out build")


if __name__ == "__main__":
    unittest.main()
