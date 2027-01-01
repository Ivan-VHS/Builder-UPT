from __future__ import annotations

import hashlib
import json
import os
import stat
import zipfile
from pathlib import Path
from typing import Any

from . import __version__
from .errors import PackageError
from .executor import sha256_file
from .native_artifacts import NativeArtifactError, inspect_native_artifact

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".venv", "venv", "node_modules", "target", "build", "dist",
    ".tox", ".nox", "__MACOSX",
}
EXCLUDED_NAMES = {
    ".env", "id_rsa", "id_ed25519", "secrets.json", "credentials.json",
    ".npmrc", ".pypirc", "netrc", ".netrc", "credentials", "credentials.txt",
    "builder-upt-manifest.json", "sha256sums.txt",
}
EXCLUDED_SUFFIXES = (
    ".pem", ".pfx", ".p12", ".key", ".keystore", ".jks", ".ppk",
    ".secret", ".secrets",
)
MAX_PACKAGE_FILES = 20_000
MAX_FILE_BYTES = 1024 * 1024 * 1024
MAX_PACKAGE_EXPANDED_BYTES = 2 * 1024 * 1024 * 1024
MAX_MANIFEST_BYTES = 8 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200
_WINDOWS_RESERVED = {
    "con", "prn", "aux", "nul",
    *(f"com{index}" for index in range(1, 10)),
    *(f"lpt{index}" for index in range(1, 10)),
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_MANIFEST_NAME = "BUILDER-UPT-MANIFEST.json"


def _safe_archive_path(value: str) -> bool:
    if not isinstance(value, str) or not value or len(value) > 1024:
        return False
    if (
        value.startswith("/")
        or "\\" in value
        or ":" in value
        or PureWindowsPath(value).is_absolute()
        or PureWindowsPath(value).drive
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        return False
    parts = value.split("/")
    if any(part in {"", ".", ".."} or part.endswith((".", " ")) for part in parts):
        return False
    for part in parts:
        stem = part.split(".", 1)[0].casefold()
        if stem in _WINDOWS_RESERVED:
            return False
    return True


def _open_regular_file(path: Path) -> BinaryIO:
    """Open a regular source file without following POSIX symlinks."""
    if path.is_symlink():
        raise PackageError(f"Symbolic-link source file is not packageable: {path.name}")
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(path, flags)
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            os.close(descriptor)
            raise PackageError(f"Package input is not a regular file: {path.name}")
        return os.fdopen(descriptor, "rb")
    except PackageError:
        raise
    except OSError as exc:
        raise PackageError(f"Cannot safely read package input {path.name}: {exc}") from exc


def collect_files(source: Path, *, include_hidden: bool = False) -> list[Path]:
    source_path = source.expanduser()
    if source_path.is_symlink():
        raise PackageError("Package source root must not be a symbolic link")
    try:
        source_root = source_path.resolve(strict=True)
    except OSError as exc:
        raise PackageError(f"Package source is not accessible: {exc}") from exc
    if not source_root.is_dir():
        raise PackageError("Package source must be a directory")

    files: list[Path] = []
    for current, directories, filenames in os.walk(
        source_root, topdown=True, followlinks=False
    ):
        current_path = Path(current)
        directories[:] = [
            name
            for name in sorted(directories)
            if name.casefold() not in EXCLUDED_DIRS
            and not (current_path / name).is_symlink()
            and (include_hidden or not name.startswith(".") or name == ".github")
        ]
        for filename in sorted(filenames):
            path = current_path / filename
            relative = path.relative_to(source_root)
            if path.is_symlink():
                continue
            if (
                not include_hidden
                and any(part.startswith(".") for part in relative.parts)
                and relative.parts[0] != ".github"
            ):
                continue
            lowered = filename.casefold()
            if (
                lowered in EXCLUDED_NAMES
                or lowered.startswith(".env")
                or lowered.endswith(EXCLUDED_SUFFIXES)
                or lowered == _MANIFEST_NAME.casefold()
            ):
                continue
            if path.is_file():
                if not _safe_archive_path(relative.as_posix()):
                    raise PackageError(
                        f"Source file has a path that is not portable: {relative.as_posix()}"
                    )
                files.append(path)

    return sorted(files, key=lambda item: item.relative_to(source_root).as_posix())


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PackageError(f"Package manifest has a duplicate JSON key: {key}")
        result[key] = value
    return result


def create_portable_zip(source: Path, destination: Path, *, product_name: str | None = None,
                        version: str = "0.0.0", platform: str = "unknown", arch: str = "unknown") -> dict[str, Any]:
    """Create a portable archive with stable ZIP metadata and a content manifest.

    ZIP timestamps are normalized to the DOS epoch and file ordering is stable.
    This makes identical source bytes and metadata produce identical archive
    bytes in the same supported Python/zlib environment.
    """
    try:
        with _open_regular_file(archive_path) as archive_stream:
            if os.fstat(archive_stream.fileno()).st_size > MAX_PACKAGE_EXPANDED_BYTES:
                raise PackageError("Compressed package exceeds the 2 GiB input limit")
            with zipfile.ZipFile(archive_stream, "r") as archive:
                entries = archive.infolist()
                if not entries or len(entries) > MAX_PACKAGE_FILES + 1:
                    raise PackageError("Package has an invalid or excessive number of ZIP entries")

                by_name: dict[str, zipfile.ZipInfo] = {}
                folded_names: set[str] = set()
                for entry in entries:
                    name = entry.filename
                    if not _safe_archive_path(name):
                        raise PackageError(f"Package contains an unsafe ZIP path: {name!r}")
                    folded = name.casefold()
                    if folded in folded_names:
                        raise PackageError(f"Package contains case-colliding ZIP paths: {name}")
                    folded_names.add(folded)
                    by_name[name] = entry

                    if entry.flag_bits & 0x1:
                        raise PackageError(f"Encrypted ZIP entry is not supported: {name}")
                    mode = (entry.external_attr >> 16) & 0xFFFF
                    file_type = stat.S_IFMT(mode)
                    if entry.is_dir() or file_type not in (0, stat.S_IFREG):
                        raise PackageError(f"Package contains a non-regular ZIP entry: {name}")
                    if entry.file_size > MAX_FILE_BYTES:
                        raise PackageError(f"Package file exceeds the 1 GiB limit: {name}")
                    if entry.file_size and not entry.compress_size:
                        raise PackageError(f"Suspicious ZIP entry has no compressed bytes: {name}")
                    if (
                        entry.compress_size
                        and entry.file_size / entry.compress_size > MAX_COMPRESSION_RATIO
                    ):
                        raise PackageError(f"Suspicious ZIP compression ratio: {name}")

                manifest_info = by_name.get(_MANIFEST_NAME)
                if manifest_info is None:
                    raise PackageError("Package manifest is missing")
                raw_manifest = _read_bounded_member(
                    archive, manifest_info, MAX_MANIFEST_BYTES
                )
                try:
                    manifest = json.loads(
                        raw_manifest.decode("utf-8"),
                        object_pairs_hook=_reject_duplicate_json_keys,
                        parse_constant=lambda value: (_ for _ in ()).throw(
                            PackageError(f"Invalid JSON constant: {value}")
                        ),
                    )
                except PackageError:
                    raise
                except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
                    raise PackageError("Package manifest is not valid UTF-8 JSON") from exc

                if (
                    not isinstance(manifest, dict)
                    or manifest.get("schema") != "builder-upt.package-manifest.v1"
                ):
                    raise PackageError("Unsupported or malformed package manifest")
                for field in ("name", "version", "platform", "architecture"):
                    value = manifest.get(field)
                    if not isinstance(value, str) or not value.strip() or len(value) > 256:
                        raise PackageError(f"Package manifest field {field!r} is invalid")
                created_at = manifest.get("created_at")
                if created_at is not None and (
                    not isinstance(created_at, str) or len(created_at) > 64
                ):
                    raise PackageError("Package manifest created_at field is invalid")

                declared = manifest.get("files")
                if not isinstance(declared, list) or not declared:
                    raise PackageError("Package manifest files must be a non-empty array")
                if len(declared) > MAX_PACKAGE_FILES:
                    raise PackageError("Package manifest exceeds the file-count limit")

                expected: dict[str, dict[str, Any]] = {}
                folded_expected: set[str] = set()
                declared_total = 0
                for item in declared:
                    if not isinstance(item, dict) or set(item) != {"path", "size", "sha256"}:
                        raise PackageError("Package manifest contains a malformed file entry")
                    name = item.get("path")
                    size = item.get("size")
                    digest = item.get("sha256")
                    if (
                        not isinstance(name, str)
                        or not _safe_archive_path(name)
                        or name == _MANIFEST_NAME
                    ):
                        raise PackageError("Package manifest contains an unsafe file path")
                    folded = name.casefold()
                    if folded in folded_expected:
                        raise PackageError(f"Package manifest duplicates a path: {name}")
                    folded_expected.add(folded)
                    if type(size) is not int or not 0 <= size <= MAX_FILE_BYTES:
                        raise PackageError(f"Package manifest has an invalid size for {name}")
                    if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                        raise PackageError(f"Package manifest has an invalid SHA-256 for {name}")
                    declared_total += size
                    if declared_total > MAX_PACKAGE_EXPANDED_BYTES:
                        raise PackageError("Package exceeds the 2 GiB expanded-size limit")
                    expected[name] = item

                actual_names = set(by_name) - {_MANIFEST_NAME}
                if actual_names != set(expected):
                    missing = sorted(set(expected) - actual_names)
                    extra = sorted(actual_names - set(expected))
                    raise PackageError(
                        f"Package inventory mismatch; missing={missing}, extra={extra}"
                    )

                verified_bytes = 0
                for name, item in expected.items():
                    info = by_name[name]
                    if info.file_size != item["size"]:
                        raise PackageError(f"Package file size metadata mismatch: {name}")
                    digest = hashlib.sha256()
                    size = 0
                    with archive.open(info, "r") as member:
                        for chunk in iter(lambda: member.read(1024 * 1024), b""):
                            size += len(chunk)
                            if size > item["size"]:
                                raise PackageError(f"Package file exceeds declared size: {name}")
                            digest.update(chunk)
                    if size != item["size"]:
                        raise PackageError(f"Package file size mismatch: {name}")
                    if digest.hexdigest() != item["sha256"]:
                        raise PackageError(f"Package SHA-256 mismatch: {name}")
                    verified_bytes += size

                return {
                    "valid": True,
                    "files": len(expected),
                    "bytes": verified_bytes,
                    "manifest": manifest,
                }
    except PackageError:
        raise
    except (OSError, EOFError, RuntimeError, ValueError, NotImplementedError, zipfile.BadZipFile) as exc:
        raise PackageError(f"Could not verify portable archive: {exc}") from exc


def _zip_timestamp(path: Path, *, reproducible: bool) -> tuple[int, int, int, int, int, int]:
    if reproducible:
        return (1980, 1, 1, 0, 0, 0)
    timestamp = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    year = min(2107, max(1980, timestamp.year))
    return (year, timestamp.month, timestamp.day, timestamp.hour, timestamp.minute, timestamp.second)


def create_portable_zip(
    source: Path,
    destination: Path,
    *,
    product_name: str | None = None,
    version: str = __version__,
    platform: str = "unknown",
    arch: str = "unknown",
    reproducible: bool = False,
) -> dict[str, Any]:
    """Build a filtered ZIP and verify its contents before atomic replacement."""
    source_path = source.expanduser()
    if source_path.is_symlink():
        raise PackageError("Package source root must not be a symbolic link")
    try:
        source_root = source_path.resolve(strict=True)
    except OSError as exc:
        raise PackageError(f"Package source is not accessible: {exc}") from exc
    if not source_root.is_dir():
        raise PackageError("Package source must be a directory")

    files = collect_files(source_root)
    if not files:
        raise PackageError("No eligible files found to package")
    if len(files) > MAX_PACKAGE_FILES:
        raise PackageError(f"Package exceeds the {MAX_PACKAGE_FILES}-file limit")

    total_source_bytes = sum(path.stat().st_size for path in files)
    if total_source_bytes > MAX_PACKAGE_EXPANDED_BYTES:
        raise PackageError("Package exceeds the 2 GiB expanded-size limit")
    if any(path.stat().st_size > MAX_FILE_BYTES for path in files):
        raise PackageError("A package input file exceeds the 1 GiB per-file limit")

    destination_path = destination.expanduser()
    if destination_path.is_symlink():
        raise PackageError("Package destination must not be a symbolic link")
    target = destination_path.resolve()
    if target == source_root or source_root in target.parents:
        raise PackageError("Package archive must be written outside the source tree")
    if target == Path(target.anchor):
        raise PackageError("Refusing to replace a filesystem root with a package")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    manifest_files: list[dict[str, Any]] = []
    package_manifest = {
        "schema": "builder-upt.package-manifest.v1",
        "name": product_name or source_root.name,
        "version": version,
        "platform": platform,
        "architecture": arch,
        "files": manifest_files,
    }

    def archive_info(name: str, mode: int = 0o644) -> zipfile.ZipInfo:
        info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 3
        info.external_attr = (stat.S_IFREG | (mode & 0o777)) << 16
        info.flag_bits |= 0x800
        return info

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{target.name}.",
            suffix=".tmp",
            dir=target.parent,
            delete=False,
        ) as placeholder:
            temporary_path = Path(placeholder.name)

        written_total = 0
        with zipfile.ZipFile(
            temporary_path,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
            strict_timestamps=False,
        ) as archive:
            for path in files:
                relative = path.relative_to(source_root).as_posix()
                file_stat = path.stat()
                digest = hashlib.sha256()
                size = 0
                with path.open("rb") as source_stream, archive.open(
                    archive_info(relative, stat.S_IMODE(file_stat.st_mode)), "w", force_zip64=True
                ) as archive_stream:
                    for chunk in iter(lambda: source_stream.read(1024 * 1024), b""):
                        archive_stream.write(chunk)
                        digest.update(chunk)
                        size += len(chunk)
                manifest_files.append({
                    "path": relative,
                    "size": size,
                    "sha256": digest.hexdigest(),
                })

            archive.writestr(
                archive_info("BUILDER-UPT-MANIFEST.json"),
                json.dumps(package_manifest, indent=2, ensure_ascii=False) + "\n",
            )

        # Validate membership, paths, sizes and digests before replacing a valid prior archive.
        verify_portable_zip(temporary)
        os.replace(temporary, target)
    except (OSError, zipfile.BadZipFile) as exc:
        temporary.unlink(missing_ok=True)
        raise PackageError(f"Could not create portable archive: {exc}") from exc
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise PackageError(f"Could not create portable archive: {exc}") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return {
        "path": str(target),
        "size": target.stat().st_size,
        "sha256": sha256_file(target),
        "files": len(files),
        "manifest": package_manifest,
    }


def _checksum_files(directory: Path) -> list[tuple[str, Path]]:
    """Return a deterministic regular-file inventory, rejecting symlinks/special files."""
    source = directory.expanduser()
    if source.is_symlink():
        raise PackageError("Checksum root must not be a symbolic link")
    root = source.resolve(strict=True)
    if not root.is_dir():
        raise PackageError(f"Checksum path is not a directory: {root}")

    manifest = root / "SHA256SUMS.txt"
    files: list[tuple[str, Path]] = []
    total_bytes = 0
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        accepted_directories: list[str] = []
        for name in sorted(directories):
            path = current_path / name
            if path.is_symlink():
                raise PackageError(f"Checksum tree contains a symbolic-link directory: {path.relative_to(root)}")
            if not path.is_dir():
                raise PackageError(f"Checksum tree contains a non-directory entry: {path.relative_to(root)}")
            accepted_directories.append(name)
        directories[:] = accepted_directories

        for filename in sorted(filenames):
            path = current_path / filename
            if path == manifest:
                continue
            if filename.startswith(".SHA256SUMS.") and filename.endswith(".tmp"):
                continue
            try:
                metadata = path.lstat()
            except OSError as exc:
                raise PackageError(f"Cannot inspect checksum input {path.relative_to(root)}: {exc}") from exc
            if stat.S_ISLNK(metadata.st_mode):
                raise PackageError(f"Checksum tree contains a symbolic link: {path.relative_to(root)}")
            if not stat.S_ISREG(metadata.st_mode):
                raise PackageError(f"Checksum tree contains a special file: {path.relative_to(root)}")
            if metadata.st_size > MAX_FILE_BYTES:
                raise PackageError(f"Checksum file exceeds the 1 GiB limit: {path.relative_to(root)}")
            total_bytes += metadata.st_size
            if total_bytes > MAX_PACKAGE_EXPANDED_BYTES:
                raise PackageError("Checksum tree exceeds the 2 GiB total-size limit")
            relative = path.relative_to(root).as_posix()
            if not _safe_archive_path(relative):
                raise PackageError(f"Unsafe path cannot be checksummed: {relative!r}")
            files.append((relative, path))

    if len(files) > MAX_PACKAGE_FILES:
        raise PackageError(f"Checksum inventory exceeds {MAX_PACKAGE_FILES} files")
    return sorted(files, key=lambda item: item[0])

def write_checksums(directory: Path) -> Path:
    """Write a deterministic recursive SHA-256 inventory for regular files."""
    if not directory.exists() or not directory.is_dir():
        raise PackageError(f"Checksum directory does not exist: {directory}")
    rows = [
        f"{sha256_file(path)}  {relative}"
        for relative, path in _checksum_files(directory)
    ]
    target = directory / "SHA256SUMS.txt"
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
    os.replace(temporary, target)
    return target


def verify_checksums(directory: Path) -> dict[str, Any]:
    """Verify the exact recursive file inventory and each SHA-256 entry."""
    try:
        root = directory.expanduser().resolve(strict=True)
    except OSError as exc:
        raise PackageError(f"Checksum directory is not accessible: {exc}") from exc
    if not root.is_dir():
        raise PackageError("Checksum source must be a directory")

    manifest_path = root / "SHA256SUMS.txt"
    try:
        lines = manifest_path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise PackageError(f"Checksum manifest is missing or unreadable: {exc}") from exc

    declared: dict[str, str] = {}
    for line_number, line in enumerate(lines, start=1):
        if not line:
            continue
        digest, separator, relative = line.partition("  ")
        if not separator or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise PackageError(f"Invalid checksum record at line {line_number}")
        if not _safe_archive_path(relative):
            raise PackageError(f"Unsafe checksum path at line {line_number}: {relative!r}")
        if relative in declared:
            raise PackageError(f"Duplicate checksum path: {relative}")
        declared[relative] = digest

    actual_files = _checksum_files(root)
    actual = {relative: path for relative, path in actual_files}
    if set(declared) != set(actual):
        missing = sorted(set(actual) - set(declared))
        extra = sorted(set(declared) - set(actual))
        raise PackageError(f"Checksum inventory mismatch; missing={missing}, extra={extra}")

    verified_bytes = 0
    for relative, path in actual_files:
        size = path.stat().st_size
        if sha256_file(path) != declared[relative]:
            raise PackageError(f"Checksum mismatch: {relative}")
        verified_bytes += size

    return {"valid": True, "files": len(actual_files), "bytes": verified_bytes}
