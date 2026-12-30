"""Cross-platform advisory locks for Builder-UPT output ownership."""

from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .errors import SafetyError


@contextmanager
def exclusive_file_lock(path: Path) -> Iterator[None]:
    """Hold a non-blocking OS lock until the context exits.

    The lock file is retained to avoid inode replacement races. On POSIX,
    O_NOFOLLOW prevents opening a symlink supplied in the output directory.
    The first byte is reserved for the OS lock; process metadata follows it.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY

    try:
        if path.is_symlink():
            raise SafetyError(f"Build lock must not be a symbolic link: {path}")
        descriptor = os.open(path, flags, 0o600)
        if path.is_symlink():
            os.close(descriptor)
            raise SafetyError(f"Build lock was replaced by a symbolic link: {path}")
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            os.close(descriptor)
            raise SafetyError(f"Build lock must be a regular file: {path}")
        stream = os.fdopen(descriptor, "r+b", buffering=0)
    except SafetyError:
        raise
    except OSError as exc:
        raise SafetyError(f"Cannot safely open build lock: {path}") from exc

    locked = False
    try:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
        except (ImportError, OSError) as exc:
            raise SafetyError(f"Build output is already locked: {path}") from exc

        stream.seek(1)
        stream.truncate()
        stream.write(f"pid={os.getpid()}\n".encode("ascii"))
        stream.flush()
        yield
    finally:
        if locked:
            try:
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
            finally:
                stream.close()
        else:
            stream.close()
