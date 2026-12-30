from __future__ import annotations

import os
import unittest
from pathlib import Path

from builder_upt.errors import SafetyError
from builder_upt.locking import exclusive_file_lock


class ExclusiveFileLockTests(unittest.TestCase):
    def test_second_owner_is_rejected_until_first_owner_releases(self) -> None:
        with unittest.TestCase.subTest(self, "same lock path"):
            import tempfile
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "output.lock"
                with exclusive_file_lock(path):
                    with self.assertRaises(SafetyError):
                        with exclusive_file_lock(path):
                            self.fail("second build must not enter the locked output directory")
                with exclusive_file_lock(path):
                    self.assertTrue(path.is_file())

    def test_lock_is_released_when_build_context_raises(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "output.lock"
            with self.assertRaisesRegex(RuntimeError, "simulated failure"):
                with exclusive_file_lock(path):
                    raise RuntimeError("simulated failure")
            with exclusive_file_lock(path):
                self.assertTrue(path.is_file())


if __name__ == "__main__":
    unittest.main()
