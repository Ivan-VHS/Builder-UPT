from __future__ import annotations

import os
from pathlib import Path, PureWindowsPath

from .errors import SafetyError

# Build children receive a deliberately small host environment. In particular,
# tokens, cloud credentials, package registry credentials and user Python/Node
# injection paths are not inherited by default.
SAFE_ENV_KEYS = frozenset({
    "PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "LC_CTYPE",
    "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT",
    "APPDATA", "LOCALAPPDATA", "USERPROFILE", "PROGRAMDATA", "PROGRAMFILES",
    "PROGRAMFILES(X86)", "COMMONPROGRAMFILES", "SYSTEMDRIVE", "HOMEDRIVE",
    "HOMEPATH", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
    "PROCESSOR_IDENTIFIER", "PROCESSOR_LEVEL", "PROCESSOR_REVISION", "OS",
    "TERM", "CI", "NO_COLOR", "FORCE_COLOR", "SDKROOT", "DEVELOPER_DIR",
    "JAVA_HOME", "DOTNET_ROOT", "ANDROID_HOME", "ANDROID_SDK_ROOT",
    "VCToolsInstallDir", "VSINSTALLDIR", "VCINSTALLDIR", "WindowsSdkDir",
    "WindowsSDKVersion", "UniversalCRTSdkDir", "UCRTVersion",
    "CC", "CXX", "AR", "LD", "CMAKE_GENERATOR", "CMAKE_PREFIX_PATH",
    "CMAKE_TOOLCHAIN_FILE", "CMAKE_MAKE_PROGRAM", "XDG_CACHE_HOME",
    "GIT_CONFIG_NOSYSTEM", "GIT_TERMINAL_PROMPT",
})
SAFE_ENV_PREFIXES = ("VSCMD_ARG_",)
SHELL_NAMES = {
    "sh", "bash", "zsh", "cmd", "cmd.exe", "powershell", "powershell.exe",
    "pwsh", "pwsh.exe", "fish",
}
_RESERVED_ARTIFACT_NAMES = {
    "builder-upt-receipt.json",
    ".builder-upt.lock",
}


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
        raise SafetyError(
            "Shell invocation is disabled by default; use a direct toolchain command"
        )
    if len(argv) > 256 or sum(len(value.encode("utf-8")) for value in argv) > 32768:
        raise SafetyError("Command exceeds safe size limits")


def clean_environment(
    base: dict[str, str] | None = None,
    *,
    cache_root: Path | None = None,
    extra_allowlist: tuple[str, ...] = (),
) -> dict[str, str]:
    """Return a minimal child environment without ambient credentials.

    Only known platform/toolchain variables are copied. Applications that need
    additional non-secret variables must opt them in explicitly; secret-bearing
    variables are never part of the default allowlist.
    """
    source = dict(os.environ if base is None else base)
    allowed = {key.upper() for key in SAFE_ENV_KEYS | frozenset(extra_allowlist)}
    prefixes = tuple(prefix.upper() for prefix in SAFE_ENV_PREFIXES)
    env = {
        key: value
        for key, value in source.items()
        if key.upper() in allowed or any(key.upper().startswith(prefix) for prefix in prefixes)
    }
    if not any(key.upper() == "PATH" for key in env):
        env["PATH"] = os.defpath
    if os.name == "nt" and not any(key.upper() == "SYSTEMROOT" for key in env):
        raise SafetyError("SYSTEMROOT is required to launch Windows build tools")

    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_SYSTEM"] = os.devnull
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_TERMINAL_PROMPT"] = "0"

    if cache_root is not None:
        env["PYTHONPYCACHEPREFIX"] = str(cache_root / "python-cache")
        env["CARGO_HOME"] = str(cache_root / "cargo-home")
        env["CARGO_TARGET_DIR"] = str(cache_root / "cargo-target")
        env["GOCACHE"] = str(cache_root / "go-build-cache")
        env["GOMODCACHE"] = str(cache_root / "go-module-cache")
        env["PIP_CACHE_DIR"] = str(cache_root / "pip-cache")
        env["PIP_CONFIG_FILE"] = os.devnull
        env["npm_config_cache"] = str(cache_root / "npm-cache")
        env["npm_config_userconfig"] = os.devnull
        env["NUGET_PACKAGES"] = str(cache_root / "nuget-packages")
        env["MAVEN_OPTS"] = f"-Dmaven.repo.local={cache_root / 'maven-repository'}"
    return env


def safe_output_root(cache_root: Path, project: Path, explicit: Path | None = None) -> Path:
    candidate = (explicit or (cache_root / "Builder-UPT" / "builds" / project.name)).expanduser()
    if candidate.is_symlink():
        raise SafetyError("Build output root must not be a symbolic link")
    base = candidate.resolve()
    project_root = project.resolve()
    if (
        base == project_root
        or project_root in base.parents
        or base in project_root.parents
    ):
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
    windows_path = PureWindowsPath(relative)
    if (
        "\\" in relative
        or relative.startswith("/")
        or windows_path.is_absolute()
        or windows_path.drive
        or ":" in relative
        or any(part in ("", ".", "..") for part in relative.split("/"))
        or any(not _portable_windows_segment(part) for part in relative.split("/"))
    ):
        raise SafetyError(f"Artifact path must be a canonical relative path: {relative}")
    if any(part.casefold() in _RESERVED_ARTIFACT_NAMES for part in relative.split("/")):
        raise SafetyError(f"Artifact path uses a Builder-UPT reserved name: {relative}")
    return relative


def validate_relative_artifact(root: Path, relative: str) -> Path:
    """Resolve an output path while rejecting symlinks in every existing segment."""
    validate_relative_artifact_name(relative)
    root_resolved = root.resolve()
    candidate = root_resolved
    for part in relative.split("/"):
        candidate = candidate / part
        if candidate.is_symlink():
            raise SafetyError(f"Artifact path must not traverse a symbolic link: {relative}")
    target = candidate.resolve()
    if root_resolved not in target.parents:
        raise SafetyError(f"Artifact escapes output directory: {relative}")
    return target
