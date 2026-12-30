"""Cross-platform advisory file locks for Builder-UPT output ownership."""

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

    The file is intentionally retained: deleting a locked file can let a
    second process lock a new inode while the first still owns the old one.
    Operating-system locks are released automatically if a process crashes.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        existing = path.lstat()
        if not stat.S_ISREG(existing.st_mode):
            raise SafetyError(f"Build lock path must be a regular file: {path}")
    except FileNotFoundError:
        pass

    flags = os.O_RDWR | os.O_CREAT
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor: int | None = None
    try:
        descriptor = os.open(path, flags, 0o600)
        descriptor_info = os.fstat(descriptor)
        path_info = path.lstat()
        if (
            not stat.S_ISREG(path_info.st_mode)
            or (descriptor_info.st_dev, descriptor_info.st_ino)
            != (path_info.st_dev, path_info.st_ino)
        ):
            raise SafetyError(f"Build lock path changed while opening: {path}")
        stream = os.fdopen(descriptor, "r+b")
        descriptor = None
    except SafetyError:
        if descriptor is not None:
            os.close(descriptor)
        raise
    except OSError as exc:
        if descriptor is not None:
            os.close(descriptor)
        raise SafetyError(f"Cannot safely open build lock file: {path}") from exc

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
            stream.seek(0)
            stream.truncate()
            stream.write(f"pid={os.getpid()}\n".encode("ascii"))
            stream.flush()
        except (ImportError, OSError) as exc:
            raise SafetyError(f"Build output is already locked: {path}") from exc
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
