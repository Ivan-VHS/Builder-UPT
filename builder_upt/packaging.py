from __future__ import annotations

import json
import os
import zipfile
from datetime import datetime, timezone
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
    manifest_files = []
    native_libraries = []
    for path in files:
        try:
            metadata = inspect_native_artifact(path)
        except NativeArtifactError as exc:
            raise PackageError(str(exc)) from exc
        if metadata is not None:
            native_libraries.append({
                "path": path.relative_to(source_root).as_posix(),
                **metadata,
            })
    package_manifest = {
        "schema": "builder-upt.package-manifest.v1", "name": product_name or source_root.name,
        "version": version, "platform": platform, "architecture": arch,
        "created_at": datetime.now(timezone.utc).isoformat(), "files": manifest_files,
        "native_libraries": native_libraries,
    }
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in files:
                relative = path.relative_to(source_root).as_posix()
                archive.write(path, relative)
                manifest_files.append({"path": relative, "size": path.stat().st_size, "sha256": sha256_file(path)})
            archive.writestr("BUILDER-UPT-MANIFEST.json", json.dumps(package_manifest, indent=2, ensure_ascii=False) + "\n")
        # Re-open before replacement so a truncated archive never replaces a valid prior package.
        with zipfile.ZipFile(temporary, "r") as archive:
            bad_member = archive.testzip()
            if bad_member:
                raise PackageError(f"ZIP verification failed at {bad_member}")
        os.replace(temporary, target)
    except (OSError, zipfile.BadZipFile) as exc:
        temporary.unlink(missing_ok=True)
        raise PackageError(f"Could not create portable archive: {exc}") from exc
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return {"path": str(target), "size": target.stat().st_size, "sha256": sha256_file(target),
            "files": len(files), "manifest": package_manifest}


def write_checksums(directory: Path) -> Path:
    if not directory.exists() or not directory.is_dir():
        raise PackageError(f"Checksum directory does not exist: {directory}")
    rows = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt" and not path.name.endswith(".tmp"):
            rows.append(f"{sha256_file(path)}  {path.name}")
    target = directory / "SHA256SUMS.txt"
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
    os.replace(temporary, target)
    return target
