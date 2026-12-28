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
        temp.replace(destination)
    except (OSError, zipfile.BadZipFile) as exc:
        temp.unlink(missing_ok=True)
        raise PackageError(f"Could not create portable archive: {exc}") from exc
    return {"path": str(destination), "size": destination.stat().st_size, "sha256": sha256_file(destination),
            "files": len(files), "manifest": package_manifest}

def write_checksums(directory: Path) -> Path:
    rows = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt" and not path.name.endswith(".tmp"):
            rows.append(f"{sha256_file(path)}  {path.name}")
    target = directory / "SHA256SUMS.txt"
    temp = target.with_suffix(".tmp")
    temp.write_text("\n".join(rows) + "\n", encoding="utf-8")
    temp.replace(target)
    return target
