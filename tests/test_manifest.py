import copy

import pytest

from builder_upt.errors import ManifestError
from builder_upt.manifest import validate_manifest, starter_manifest
from builder_upt.models import Project
from pathlib import Path


def valid():
    return {
        "schema": "builder-upt.project.v1",
        "project_id": "demo",
        "name": "demo",
        "targets": [
            {
                "target_id": "linux-x64",
                "maturity": "partial",
                "steps": [
                    {
                        "step_id": "build",
                        "argv": ["cmake", "--build", "."],
                        "dependencies": [],
                    }
                ],
            }
        ],
    }



def test_valid_manifest():
    validate_manifest(valid())


def test_duplicate_target_rejected():
    value = valid()
    value["targets"].append(copy.deepcopy(value["targets"][0]))
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_empty_command_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["argv"] = []
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_project_id_must_be_present_and_non_empty():
    value = valid()
    value["project_id"] = "  "
    with pytest.raises(ManifestError):
        validate_manifest(value)


@pytest.mark.parametrize("maturity", [[], {}, True, "unknown"])
def test_maturity_must_be_a_supported_string(maturity):
    value = valid()
    value["targets"][0]["maturity"] = maturity
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_timeout_rejects_boolean_values():
    value = valid()
    value["targets"][0]["steps"][0]["timeout_seconds"] = True
    with pytest.raises(ManifestError):
        validate_manifest(value)


def test_blank_arguments_and_dependency_ids_are_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["argv"] = ["cmake", "   "]
    with pytest.raises(ManifestError):
        validate_manifest(value)

    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["  "]
    with pytest.raises(ManifestError):
        validate_manifest(value)
