from pathlib import Path
import os

import pytest

from builder_upt.errors import SafetyError
from builder_upt.safety import (
    clean_environment,
    safe_output_root,
    validate_command,
    validate_relative_artifact,
)


def test_shell_is_blocked_by_default():
    with pytest.raises(SafetyError):
        validate_command(["bash", "-c", "echo unsafe"])


def test_direct_tool_is_allowed():
    validate_command(["cmake", "--build", "."])


def test_source_tree_cannot_be_used_as_output(tmp_path):
    project = tmp_path / "source"
    project.mkdir()
    with pytest.raises(SafetyError):
        safe_output_root(tmp_path / "cache", project, project / "build")


def test_output_ancestor_of_project_is_rejected(tmp_path):
    project = tmp_path / "workspace" / "source"
    project.mkdir(parents=True)
    with pytest.raises(SafetyError):
        safe_output_root(tmp_path / "cache", project, tmp_path / "workspace")


def test_sibling_output_is_allowed(tmp_path):
    project = tmp_path / "workspace" / "source"
    project.mkdir(parents=True)
    output = tmp_path / "workspace-build"
    assert safe_output_root(tmp_path / "cache", project, output) == output.resolve()


def test_env_injection_variables_are_removed():
    env = clean_environment({"PATH": "/bin", "LD_PRELOAD": "evil.so", "PYTHONPATH": "/tmp"})
    assert "LD_PRELOAD" not in env and "PYTHONPATH" not in env
    assert env["PYTHONNOUSERSITE"] == "1"


def test_artifact_path_traversal_is_blocked(tmp_path):
    with pytest.raises(SafetyError): validate_relative_artifact(tmp_path, "../../outside")


def test_windows_shell_path_is_blocked_on_posix():
    with pytest.raises(SafetyError):
        validate_command([r"C:\Windows\System32\cmd.exe", "/c", "echo unsafe"])


def test_whitespace_only_command_argument_is_rejected():
    with pytest.raises(SafetyError):
        validate_command(["cmake", "   "])


def test_output_ancestor_of_source_tree_is_rejected(tmp_path):
    project = tmp_path / "workspace" / "source"
    project.mkdir(parents=True)
    with pytest.raises(SafetyError, match="overlap"):
        safe_output_root(tmp_path / "cache", project, project.parent)



def test_null_byte_in_command_argument_is_rejected():
    with pytest.raises(SafetyError, match="NUL"):
        validate_command(["python", "-c", "print('safe')" + chr(0)])


def test_control_characters_in_artifact_path_are_rejected(tmp_path):
    from builder_upt.safety import validate_relative_artifact

    for control in (chr(0), chr(10), chr(127)):
        with pytest.raises(SafetyError):
            validate_relative_artifact(tmp_path, "build" + control + "artifact.bin")



def test_build_environment_is_an_allowlist_not_an_ambient_environment():
    env = clean_environment({
        "PATH": "/usr/bin",
        "HOME": "/home/test",
        "SystemRoot": "C:/Windows",
        "GITHUB_TOKEN": "ghp_very-secret",
        "AWS_SECRET_ACCESS_KEY": "aws-secret",
        "NPM_TOKEN": "npm-secret",
        "LD_PRELOAD": "evil.so",
        "PYTHONPATH": "/tmp/inject",
        "RANDOM_PRIVATE_SETTING": "keep-me-out",
    })
    assert env["PATH"] == "/usr/bin"
    assert env["HOME"] == "/home/test"
    assert "SystemRoot" in env
    assert "GITHUB_TOKEN" not in env
    assert "AWS_SECRET_ACCESS_KEY" not in env
    assert "NPM_TOKEN" not in env
    assert "LD_PRELOAD" not in env
    assert "PYTHONPATH" not in env
    assert "RANDOM_PRIVATE_SETTING" not in env
    assert env["GIT_TERMINAL_PROMPT"] == "0"


def test_artifact_symlink_and_symlink_parent_are_rejected(tmp_path):
    root = tmp_path / "output"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "payload.bin"
    target.write_text("outside", encoding="utf-8")

    direct_link = root / "direct.bin"
    try:
        direct_link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(SafetyError, match="symbolic link"):
        validate_relative_artifact(root, "direct.bin")

    linked_directory = root / "linked"
    linked_directory.symlink_to(outside, target_is_directory=True)
    with pytest.raises(SafetyError, match="symbolic link"):
        validate_relative_artifact(root, "linked/payload.bin")


def test_artifact_reserved_and_prefix_conflict_paths_are_rejected(tmp_path):
    from builder_upt.safety import validate_relative_artifact_name

    with pytest.raises(SafetyError, match="reserved"):
        validate_relative_artifact_name("builder-upt-receipt.json")
    assert validate_relative_artifact_name("release/app.bin") == "release/app.bin"



def test_build_environment_disables_user_and_system_git_configuration():
    env = clean_environment({"PATH": "/usr/bin", "HOME": "/home/test"})
    assert env["GIT_CONFIG_NOSYSTEM"] == "1"
    assert env["GIT_CONFIG_SYSTEM"] == os.devnull
    assert env["GIT_CONFIG_GLOBAL"] == os.devnull
    assert env["GIT_TERMINAL_PROMPT"] == "0"



def test_artifact_path_rejects_windows_device_names_and_trailing_dot_space():
    from builder_upt.safety import validate_relative_artifact_name

    for path in ("CON.txt", "directory/NUL", "COM1.log", "LPT9.data", "trailing.", "trailing "):
        with pytest.raises(SafetyError):
            validate_relative_artifact_name(path)
