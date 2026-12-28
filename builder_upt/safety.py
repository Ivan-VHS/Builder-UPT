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
    if not argv or not all(isinstance(part, str) and part and "\x00" not in part for part in argv):
        raise SafetyError("Command must be a non-empty argument vector without NUL characters")
    executable = argv[0].replace("\\", "/").rsplit("/", 1)[-1].lower()
    if not allow_shell and executable in SHELL_NAMES:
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
    try:
        project_root = project.expanduser().resolve(strict=True)
    except OSError as exc:
        raise SafetyError(f"Project directory is not accessible: {exc}") from exc
    if not project_root.is_dir():
        raise SafetyError("Project path must be a directory")
    base = (explicit if explicit is not None else cache_root / "Builder-UPT" / "builds" / project_root.name)
    try:
        base = base.expanduser().resolve()
    except OSError as exc:
        raise SafetyError(f"Build output path cannot be resolved: {exc}") from exc
    if base == project_root or project_root in base.parents:
        raise SafetyError("Build output must not be written inside the source tree")
    if base == Path(base.anchor):
        raise SafetyError("Refusing to use a filesystem root as build output")
    return base


def validate_relative_artifact(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\x00" in relative:
        raise SafetyError("Artifact path must be a non-empty relative path")
    win = PureWindowsPath(relative)
    posix = PurePosixPath(relative.replace("\\", "/"))
    if win.is_absolute() or win.drive or posix.is_absolute() or ".." in posix.parts or relative in {"", "."}:
        raise SafetyError(f"Artifact path must stay inside output directory: {relative}")
    root_resolved = root.resolve()
    target = (root_resolved / Path(*posix.parts)).resolve()
    if root_resolved not in target.parents:
        raise SafetyError(f"Artifact escapes output directory: {relative}")
    return target
