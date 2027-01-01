from __future__ import annotations

import os
import sys
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from builder_upt.executor import _run_streaming


class ProcessTreeCleanupTests(unittest.TestCase):
    def test_timeout_marks_and_terminates_the_direct_child(self) -> None:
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

    def test_timeout_is_enforced_after_child_closes_stdout(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory)
            outcome = _run_streaming(
                [sys.executable, "-c", "import os,time; os.close(1); os.close(2); time.sleep(30)"],
                cwd=source,
                env=os.environ.copy(),
                timeout=1,
                log=None,
            )
            self.assertTrue(outcome["timed_out"])
            self.assertNotEqual(outcome["exit_code"], 0)

    @unittest.skipUnless(
        os.name == "posix",
        "process-group descendant test uses POSIX sessions",
    )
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
            self.assertFalse(
                marker.exists(),
                "descendant must not survive the timed-out build",
            )


    @unittest.skipUnless(os.name == "posix", "process-group cancellation test uses POSIX sessions")
    def test_cancel_event_kills_descendant_processes(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root / "cancelled-descendant-survived.txt"
            cancel_event = threading.Event()
            child_code = (
                "import pathlib,sys,time; time.sleep(3); "
                "pathlib.Path(sys.argv[1]).write_text('survived', encoding='utf-8')"
            )
            parent_code = (
                "import subprocess,sys,time; "
                f"subprocess.Popen([sys.executable, '-c', {child_code!r}, sys.argv[1]]); "
                "print('parent-started', flush=True); time.sleep(30)"
            )

            def request_cancel(line: str) -> None:
                if line == "parent-started":
                    cancel_event.set()

            outcome = _run_streaming(
                [sys.executable, "-c", parent_code, str(marker)],
                cwd=root,
                env=os.environ.copy(),
                timeout=20,
                log=request_cancel,
                cancel_event=cancel_event,
            )
            self.assertTrue(outcome["cancelled"])
            time.sleep(3.2)
            self.assertFalse(marker.exists(), "cancelled descendants must not survive the build")


    @unittest.skipUnless(os.name == "nt", "Windows process-tree test requires taskkill")
    def test_windows_timeout_kills_descendant_processes(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root / "windows-descendant-survived.txt"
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
            self.assertFalse(marker.exists(), "taskkill must terminate the full Windows process tree")


if __name__ == "__main__":
    unittest.main()
