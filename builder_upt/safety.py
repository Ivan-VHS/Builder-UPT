from __future__ import annotations

import os
from pathlib import Path, PurePosixPath, PureWindowsPath

from .errors import SafetyError

ENV_BLOCKLIST = (
    "LD_PRELOAD", "LD_LIBRARY_PATH", "DYLD_INSERT_LIBRARIES", "DYLD_LIBRARY_PATH",
    "PYTHONPATH", "PYTHONHOME", "NODE_OPTIONS", "RUBYOPT", "PERL5OPT",
)
SHELL_NAMES = {"sh", "bash", "zsh", "cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe", "fish"}


def validate_command(argv: list[str] | tuple[str, ...], *, allow_shell: bool = False) -> None:
    if not argv or not all(isinstance(part, str) and part.strip() for part in argv):
        raise SafetyError("Command must be a non-empty argument vector")
    if any("\x00" in part for part in argv):
        raise SafetyError("Command arguments must not contain NUL bytes")
    command = argv[0].strip()
    executable = Path(command).name.lower()
    windows_executable = PureWindowsPath(command).name.lower()
    if not allow_shell and (
        executable in SHELL_NAMES or windows_executable in SHELL_NAMES
    ):
        raise SafetyError("Shell invocation is disabled by default; use a direct toolchain command")
    if len(argv) > 256 or sum(len(x) for x in argv) > 32768:
        raise SafetyError("Command exceeds safe size limits")


def clean_environment(base: dict[str, str] | None = None, *, cache_root: Path | None = None) -> dict[str, str]:
    env = dict(os.environ if base is None else base)
    for key in ENV_BLOCKLIST:
        env.pop(key, None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if cache_root is not None:
        python_cache = cache_root / "python-cache"
        env["PYTHONPYCACHEPREFIX"] = str(python_cache)
        env["CARGO_TARGET_DIR"] = str(cache_root / "cargo-target")
        env["GOCACHE"] = str(cache_root / "go-build-cache")
        env["GOMODCACHE"] = str(cache_root / "go-module-cache")
        env["PIP_CACHE_DIR"] = str(cache_root / "pip-cache")
        env["npm_config_cache"] = str(cache_root / "npm-cache")
        env["NUGET_PACKAGES"] = str(cache_root / "nuget-packages")
        env["MAVEN_OPTS"] = (env.get("MAVEN_OPTS", "") + f" -Dmaven.repo.local={cache_root / 'maven-repository'}").strip()
    return env


def safe_output_root(cache_root: Path, project: Path, explicit: Path | None = None) -> Path:
    base = (explicit or (cache_root / "Builder-UPT" / "builds" / project.name)).expanduser().resolve()
    project_root = project.resolve()
    if base == project_root or project_root in base.parents or base in project_root.parents:
        raise SafetyError("Build output must not overlap the source tree")
    if base == Path(base.anchor):
        raise SafetyError("Refusing to use a filesystem root as build output")
    return base


def _portable_windows_segment(segment: str) -> bool:
    """Reject path segments that become aliases or streams on Windows hosts."""
    if not segment or segment.endswith((".", " ")):
        return False
    if any(ord(character) < 32 or ord(character) == 127 or character in '<>:"|?*' for character in segment):
        return False

    device_name = segment.split(".", 1)[0].rstrip(" ").upper()
    if device_name in {"CON", "PRN", "AUX", "NUL"}:
        return False
    if len(device_name) == 4 and device_name[:3] in {"COM", "LPT"} and device_name[3] in "123456789":
        return False
    return True


def validate_relative_artifact(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or relative != relative.strip():
        raise SafetyError("Artifact path must be a non-empty canonical relative path")
    raw = Path(relative)
    windows_raw = PureWindowsPath(relative)
    if (
        "\\" in relative
        or raw.is_absolute()
        or windows_raw.is_absolute()
        or windows_raw.drive
        or any(part in ("", ".", "..") for part in relative.split("/"))
        or any(not _portable_windows_segment(part) for part in relative.split("/"))
    ):
        raise SafetyError(f"Artifact path must be a canonical relative path: {relative}")
    target = (root / raw).resolve()
    if root.resolve() not in target.parents and target != root.resolve():
        raise SafetyError(f"Artifact escapes output directory: {relative}")
    return target
