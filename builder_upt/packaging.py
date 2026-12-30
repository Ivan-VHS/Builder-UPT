from __future__ import annotations
import hashlib
import json
import os
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .errors import PackageError
from .safety import validate_relative_artifact
from .executor import sha256_file

EXCLUDED_DIRS = {".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "node_modules", "target", "build", "dist"}
EXCLUDED_NAMES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519", "secrets.json", "credentials.json"}

def collect_files(source: Path, *, include_hidden: bool = False) -> list[Path]:
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise PackageError("Package source must be a directory")
    files: list[Path] = []
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        hidden_parts = [part for part in rel.parts if part.startswith(".")]
        # Keep the repository CI workflow in the source release; continue to omit other dotfiles by default.
        if not include_hidden and hidden_parts and not (rel.parts[0] == ".github"):
            continue
        lowered = path.name.lower()
        if lowered in EXCLUDED_NAMES or lowered.startswith(".env") or lowered.endswith((".pem", ".pfx", ".p12", ".key", ".keystore")):
            continue
        if lowered in {".npmrc", ".pypirc", "netrc", ".netrc", "credentials", "credentials.txt"}:
            continue
        if path.is_symlink():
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
    source = source.resolve(strict=True)
    destination = destination.expanduser().resolve()
    if destination == source or source in destination.parents:
        raise PackageError("Package destination must stay outside the source tree")
    files = collect_files(source)
    if not files:
        raise PackageError("No eligible files found to package")
    destination.parent.mkdir(parents=True, exist_ok=True)
    manifest_files = []
    temp = destination.with_suffix(destination.suffix + ".tmp")
    try:
        if temp.is_symlink():
            raise PackageError(f"Refusing to write through package temporary symlink: {temp}")
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in files:
                relative = path.relative_to(source).as_posix()
                info = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                payload = path.read_bytes()
                info.file_size = len(payload)
                archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                manifest_files.append({"path": relative, "size": len(payload), "sha256": hashlib.sha256(payload).hexdigest()})
            source_date_epoch = os.environ.get("SOURCE_DATE_EPOCH")
            if source_date_epoch is not None:
                try:
                    epoch = int(source_date_epoch)
                    if epoch < 0:
                        raise ValueError("negative epoch")
                    created_at = datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()
                except (ValueError, OverflowError, OSError) as exc:
                    raise PackageError("SOURCE_DATE_EPOCH must be a valid non-negative Unix timestamp") from exc
            else:
                epoch = None
                created_at = None
            package_manifest = {"schema": "builder-upt.package-manifest.v1", "name": product_name or source.name,
                                "version": version, "platform": platform, "architecture": arch,
                                "created_at": created_at, "source_date_epoch": epoch,
                                "reproducible": True, "files": manifest_files}
            manifest_info = zipfile.ZipInfo("BUILDER-UPT-MANIFEST.json", date_time=(1980, 1, 1, 0, 0, 0))
            manifest_info.compress_type = zipfile.ZIP_DEFLATED
            manifest_info.external_attr = 0o100644 << 16
            archive.writestr(manifest_info, json.dumps(package_manifest, indent=2, ensure_ascii=False),
                             compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        verify_portable_zip(temp)
        temp.replace(destination)
    except PackageError:
        temp.unlink(missing_ok=True)
        raise
    except (OSError, zipfile.BadZipFile) as exc:
        temp.unlink(missing_ok=True)
        raise PackageError(f"Could not create portable archive: {exc}") from exc
    return {"path": str(destination), "size": destination.stat().st_size, "sha256": sha256_file(destination),
            "files": len(files), "manifest": package_manifest}

def verify_checksums(directory: Path) -> dict[str, Any]:
    """Verify the checksum manifest against the exact set of regular files."""
    directory = directory.resolve(strict=True)
    manifest_path = directory / "SHA256SUMS.txt"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise PackageError("SHA256SUMS.txt is missing or is not a regular file")
    try:
        rows = manifest_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise PackageError(f"Cannot read SHA256SUMS.txt: {exc}") from exc
    expected: dict[str, str] = {}
    for row in rows:
        if len(row) < 67 or row[64:66] != "  ":
            raise PackageError("SHA256SUMS.txt contains a malformed row")
        digest, name = row[:64], row[66:]
        if (any(ch not in "0123456789abcdef" for ch in digest)
                or not _safe_archive_path(name) or name == manifest_path.name
                or name in expected):
            raise PackageError("SHA256SUMS.txt contains an invalid or duplicate entry")
        expected[name] = digest
    actual_files = {name for name, _ in _checksum_files(directory)}
    if actual_files != set(expected):
        missing = sorted(set(expected) - actual_files)
        extra = sorted(actual_files - set(expected))
        raise PackageError(f"Checksum inventory mismatch; missing={missing}, extra={extra}")
    for name, expected_digest in expected.items():
        candidate = directory / Path(*name.split("/"))
        if candidate.is_symlink() or not candidate.is_file():
            raise PackageError(f"Checksum entry is not a regular file: {name}")
        actual_digest = sha256_file(candidate)
        if actual_digest != expected_digest:
            raise PackageError(f"SHA-256 mismatch for {name}")
    return {"valid": True, "files": len(expected)}


def write_checksums(directory: Path) -> Path:
    try:
        directory = directory.expanduser().resolve(strict=True)
        if not directory.is_dir():
            raise PackageError("Checksum source must be a directory")
        rows = [
            f"{sha256_file(path)}  {relative}"
            for relative, path in _checksum_files(directory)
        ]
        target = directory / "SHA256SUMS.txt"
        temp = target.with_suffix(".tmp")
        if temp.is_symlink():
            raise PackageError(f"Refusing to write through checksum temporary symlink: {temp}")
        temp.write_text("\n".join(rows) + "\n", encoding="utf-8")
        temp.replace(target)
        return target
    except PackageError:
        raise
    except (OSError, UnicodeError) as exc:
        raise PackageError(f"Could not write SHA256SUMS.txt: {exc}") from exc
