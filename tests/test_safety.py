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



@pytest.mark.parametrize(
    "relative",
    [
        "build/payload:stream.dll",
        "build/CON.txt",
        "build/PRN",
        "build/AUX.data",
        "build/NUL.log",
        "build/COM1.dll",
        "build/LPT9.bin",
        "build/trailing./artifact.bin",
        "build/trailing /artifact.bin",
        "build/bad?.bin",
    ],
)
def test_nonportable_windows_artifact_paths_are_rejected(tmp_path, relative):
    with pytest.raises(SafetyError):
        validate_relative_artifact(tmp_path, relative)


@pytest.mark.parametrize("relative", ["build/control.exe", "build/converter.exe", "build/lpt0.bin"])
def test_valid_windows_compatible_artifact_paths_are_allowed(tmp_path, relative):
    assert validate_relative_artifact(tmp_path, relative) == (tmp_path / relative).resolve()
