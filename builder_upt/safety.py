from __future__ import annotations
import os
import re
from pathlib import Path, PureWindowsPath
from .errors import SafetyError

ENV_BLOCKLIST = ("LD_PRELOAD", "DYLD_INSERT_LIBRARIES", "PYTHONPATH", "PYTHONHOME", "NODE_OPTIONS", "RUBYOPT", "PERL5OPT")
SHELL_NAMES = {"sh", "bash", "zsh", "cmd", "cmd.exe", "powershell", "pwsh", "fish"}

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

def clean_environment(base: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base is None else base)
    for key in ENV_BLOCKLIST:
        env.pop(key, None)
    env["PYTHONNOUSERSITE"] = "1"
    return env

def safe_output_root(cache_root: Path, project: Path, explicit: Path | None = None) -> Path:
    base = (explicit or (cache_root / "Builder-UPT" / "builds" / project.name)).expanduser().resolve()
    project_root = project.resolve()
    if base == project_root or project_root in base.parents or base in project_root.parents:
        raise SafetyError("Build output must not overlap the source tree")
    if base == Path(base.anchor):
        raise SafetyError("Refusing to use a filesystem root as build output")
    return base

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
        or any(ord(character) < 32 or ord(character) == 127 for character in relative)
    ):
        raise SafetyError(f"Artifact path must be a canonical relative path: {relative}")
    target = (root / raw).resolve()
    if root.resolve() not in target.parents and target != root.resolve():
        raise SafetyError(f"Artifact escapes output directory: {relative}")
    return target
