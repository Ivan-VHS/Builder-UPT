from __future__ import annotations

import os
import unittest
import os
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


    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW") or os.name == "nt", "platform has no symlink support")
    def test_symlink_lock_path_is_rejected(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real.lock"
            target.write_bytes(b"safe")
            link = root / "linked.lock"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are unavailable on this platform")
            with self.assertRaisesRegex(SafetyError, "symbolic link"):
                with exclusive_file_lock(link):
                    self.fail("a symlink lock target must not be opened")


if __name__ == "__main__":
    unittest.main()



