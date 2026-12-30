import json
import tomllib
from pathlib import Path

import pytest
from builder_upt.errors import ManifestError
from builder_upt.manifest import validate_manifest, starter_manifest
from builder_upt.models import Project
from pathlib import Path


def valid():
    return {"schema": "builder-upt.project.v1", "project_id": "demo", "name": "demo", "version": "1.0.0", "targets": [
        {"target_id": "linux-x64", "maturity": "partial", "steps": [
            {"step_id": "build", "argv": ["cmake", "--build", "."], "dependencies": []}
        ]}
    ]}


def test_valid_manifest():
    validate_manifest(valid())


def test_duplicate_target_rejected():
    value = valid()
    value["targets"].append(value["targets"][0])
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_empty_command_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["argv"] = []
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_missing_project_id_rejected():
    value = valid()
    del value["project_id"]
    with pytest.raises(ManifestError, match="project_id"):
        validate_manifest(value)


@pytest.mark.parametrize("bad_path", ["../escape.exe", "/tmp/escape.exe", r"C:\\Windows\\evil.exe", "nested/../../escape"])
def test_unsafe_expected_artifacts_rejected(bad_path):
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = [bad_path]
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_bool_timeout_is_not_accepted_as_integer():
    value = valid()
    value["targets"][0]["steps"][0]["timeout_seconds"] = True
    with pytest.raises(ManifestError, match="timeout"):
        validate_manifest(value)


def test_starter_manifest_uses_external_build_output():
    project = Project(root=Path("/tmp/demo"), name="demo", kind="cmake", manifest=Path("/tmp/demo/CMakeLists.txt"))
    data = starter_manifest(project)
    validate_manifest(data)
    args = data["targets"][0]["steps"][0]["argv"]
    assert "{output}" in args


def test_unknown_dependency_rejected_during_manifest_validation():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["missing"]
    with pytest.raises(ManifestError, match="unresolved dependencies"):
        validate_manifest(value)


def test_duplicate_dependency_rejected():
    value = valid()
    value["targets"][0]["steps"].append(
        {"step_id": "package", "argv": ["python", "-m", "zipfile"],
         "dependencies": ["build", "build"]}
    )
    with pytest.raises(ManifestError, match="duplicate or self dependencies"):
        validate_manifest(value)


def test_self_dependency_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["build"]
    with pytest.raises(ManifestError, match="duplicate or self dependencies"):
        validate_manifest(value)


def test_forward_dependency_is_validated_after_collecting_steps():
    value = valid()
    value["targets"][0]["steps"] = [
        {"step_id": "compile", "argv": ["cmake", "--build", "{output}"], "dependencies": ["configure"]},
        {"step_id": "configure", "argv": ["cmake", "-S", "{project}", "-B", "{output}"], "dependencies": []},
    ]
    validate_manifest(value)


def test_non_string_maturity_rejected_without_type_error():
    value = valid()
    value["targets"][0]["maturity"] = []
    with pytest.raises(ManifestError, match="Unsupported target maturity"):
        validate_manifest(value)


def test_whitespace_dependency_is_rejected_as_unresolved():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["   "]
    with pytest.raises(ManifestError, match="unresolved dependencies"):
        validate_manifest(value)
