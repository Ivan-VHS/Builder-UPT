from __future__ import annotations

import hashlib
import json
import os
import stat
import zipfile
from pathlib import Path
from typing import Any

from .errors import PackageError
from .executor import sha256_file
from .native_artifacts import NativeArtifactError, inspect_native_artifact

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".venv", "venv", "node_modules", "target", "build", "dist", ".tox", ".nox",
}
EXCLUDED_NAMES = {
    ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519", "secrets.json",
    "credentials.json", ".npmrc", ".pypirc", "netrc", ".netrc", "credentials", "credentials.txt",
}
EXCLUDED_SUFFIXES = (".pem", ".pfx", ".p12", ".key", ".keystore", ".jks")


def collect_files(source: Path, *, include_hidden: bool = False) -> list[Path]:
    try:
        source_root = source.expanduser().resolve(strict=True)
    except OSError as exc:
        raise PackageError(f"Package source is not accessible: {exc}") from exc
    if not source_root.is_dir():
        raise PackageError("Package source must be a directory")

    files: list[Path] = []
    for current, directories, filenames in os.walk(source_root, topdown=True, followlinks=False):
        current_path = Path(current)
        relative_dir = current_path.relative_to(source_root)
        directories[:] = [
            name for name in sorted(directories)
            if name.lower() not in EXCLUDED_DIRS
            and not (current_path / name).is_symlink()
            and (include_hidden or name == ".github" or not name.startswith("."))
        ]
        for filename in sorted(filenames):
            path = current_path / filename
            relative = path.relative_to(source_root)
            if path.is_symlink():
                continue
            if not include_hidden and any(part.startswith(".") for part in relative.parts) and relative.parts[0] != ".github":
                continue
            lowered = filename.lower()
            if lowered in EXCLUDED_NAMES or lowered.startswith(".env") or lowered.endswith(EXCLUDED_SUFFIXES):
                continue
            if path.is_file():
                files.append(path)
    return files

def verify_portable_zip(archive_path: Path) -> dict[str, Any]:
    """Verify exact archive membership and every declared file size/SHA-256."""
    try:
        with zipfile.ZipFile(archive_path, "r") as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(names) != len(set(names)):
                raise PackageError("Package contains duplicate ZIP paths")
            if any(not _safe_archive_path(name) for name in names):
                raise PackageError("Package contains an unsafe archive path")
            manifest_name = "BUILDER-UPT-MANIFEST.json"
            if names.count(manifest_name) != 1:
                raise PackageError("Package manifest is missing or duplicated")
            try:
                manifest = json.loads(archive.read(manifest_name).decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise PackageError("Package manifest is not valid UTF-8 JSON") from exc
            if not isinstance(manifest, dict) or manifest.get("schema") != "builder-upt.package-manifest.v1":
                raise PackageError("Unsupported or malformed package manifest")
            declared = manifest.get("files")
            if not isinstance(declared, list):
                raise PackageError("Package manifest files must be an array")
            expected: dict[str, dict[str, Any]] = {}
            for item in declared:
                if not isinstance(item, dict):
                    raise PackageError("Package manifest contains a non-object file entry")
                name = item.get("path")
                size = item.get("size")
                digest = item.get("sha256")
                if not isinstance(name, str) or not _safe_archive_path(name) or name == manifest_name:
                    raise PackageError("Package manifest contains an unsafe file path")
                if name in expected:
                    raise PackageError(f"Package manifest duplicates file path: {name}")
                if type(size) is not int or size < 0:
                    raise PackageError(f"Package manifest has an invalid size for {name}")
                if (not isinstance(digest, str) or len(digest) != 64
                        or any(ch not in "0123456789abcdef" for ch in digest)):
                    raise PackageError(f"Package manifest has an invalid SHA-256 for {name}")
                expected[name] = item
            actual_names = set(names) - {manifest_name}
            if actual_names != set(expected):
                missing = sorted(set(expected) - actual_names)
                extra = sorted(actual_names - set(expected))
                raise PackageError(f"Package file inventory mismatch; missing={missing}, extra={extra}")
            verified_bytes = 0
            for name, item in expected.items():
                digest = hashlib.sha256()
                size = 0
                with archive.open(name, "r") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        size += len(chunk)
                        if size > item["size"]:
                            raise PackageError(f"Package file exceeds declared size: {name}")
                        digest.update(chunk)
                if size != item["size"]:
                    raise PackageError(f"Package file size mismatch: {name}")
                if digest.hexdigest() != item["sha256"]:
                    raise PackageError(f"Package SHA-256 mismatch: {name}")
                verified_bytes += size
            return {"valid": True, "files": len(expected), "bytes": verified_bytes,
                    "manifest": manifest}
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        if isinstance(exc, PackageError):
            raise
        raise PackageError(f"Could not verify portable archive: {exc}") from exc


def _safe_archive_path(value: str) -> bool:
    if not isinstance(value, str) or not value:
        return False
    if (
        value.startswith("/")
        or "\\" in value
        or ":" in value
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        return False
    return all(part not in {"", ".", ".."} for part in value.split("/"))


def _checksum_files(directory: Path) -> list[tuple[str, Path]]:
    """Return the exact regular-file inventory covered by SHA256SUMS.txt."""
    manifest = directory / "SHA256SUMS.txt"
    temporary = manifest.with_suffix(".tmp")
    result: list[tuple[str, Path]] = []
    for path in sorted(directory.rglob("*")):
        if path in {manifest, temporary} or path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(directory).as_posix()
        if not _safe_archive_path(relative):
            raise PackageError(f"Unsafe path cannot be added to SHA256SUMS.txt: {relative!r}")
        result.append((relative, path))
    return result


def create_portable_zip(source: Path, destination: Path, *, product_name: str | None = None,
                        version: str = "0.0.0", platform: str = "unknown", arch: str = "unknown") -> dict[str, Any]:
    """Create a portable archive with stable ZIP metadata and a content manifest.

    ZIP timestamps are normalized to the DOS epoch and file ordering is stable.
    This makes identical source bytes and metadata produce identical archive
    bytes in the same supported Python/zlib environment.
    """
    try:
        source_root = source.expanduser().resolve(strict=True)
    except OSError as exc:
        raise PackageError(f"Package source is not accessible: {exc}") from exc
    if not source_root.is_dir():
        raise PackageError("Package source must be a directory")
    files = collect_files(source_root)
    if not files:
        raise PackageError("No eligible files found to package")

    target = destination.expanduser().resolve()
    if target == source_root or source_root in target.parents:
        raise PackageError("Package archive must be written outside the source tree")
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
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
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

    return {
        "path": str(target),
        "size": target.stat().st_size,
        "sha256": sha256_file(target),
        "files": len(files),
        "manifest": package_manifest,
    }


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
