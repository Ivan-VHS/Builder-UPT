from __future__ import annotations

import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .errors import PackageError
from .executor import sha256_file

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
    package_manifest = {
        "schema": "builder-upt.package-manifest.v1", "name": product_name or source_root.name,
        "version": version, "platform": platform, "architecture": arch,
        "created_at": datetime.now(timezone.utc).isoformat(), "files": manifest_files,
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
