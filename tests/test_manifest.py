import copy
import json
import re
import tomllib
from pathlib import Path

import pytest

from builder_upt.errors import ManifestError
from builder_upt.manifest import load_manifest, validate_manifest


def valid():
    return {"schema":"builder-upt.project.v1", "project_id":"demo", "name":"demo", "version":"1.0.0", "targets":[
        {"target_id":"linux-x64", "maturity":"partial", "steps":[
            {"step_id":"build", "toolchain":"cmake", "argv":["cmake", "--build", "."], "dependencies":[]}
        ]}
    ]}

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


def test_duplicate_dependencies_are_rejected():
    value = valid()
    value["targets"][0]["steps"].append(
        {"step_id": "package", "toolchain": "python", "argv": ["python", "-m", "zipfile"],
         "dependencies": ["build", "build"]}
    )
    with pytest.raises(ManifestError, match="duplicate dependencies"):
        validate_manifest(value)

def test_unknown_and_self_dependencies_are_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["missing"]
    with pytest.raises(ManifestError, match="unknown dependencies"):
        validate_manifest(value)

    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["build"]
    with pytest.raises(ManifestError, match="cannot depend on itself"):
        validate_manifest(value)

def test_duplicate_step_identifiers_are_rejected_once():
    value = valid()
    value["targets"][0]["steps"].append(
        {"step_id": "build", "toolchain": "cmake", "argv": ["cmake", "--build", "."],
         "dependencies": []}
    )
    with pytest.raises(ManifestError, match="Step IDs must be unique"):
        validate_manifest(value)

def test_multiple_independent_steps_validate_successfully():
    value = valid()
    value["targets"][0]["steps"].append(
        {"step_id": "package", "toolchain": "python", "argv": ["python", "-m", "zipfile"],
         "dependencies": ["build"]}
    )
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


def test_project_id_must_be_present_and_canonical():
    value = valid()
    del value["project_id"]
    with pytest.raises(ManifestError, match="Project ID"):
        validate_manifest(value)

    value = valid()
    value["project_id"] = "Not Canonical"
    with pytest.raises(ManifestError, match="Project ID"):
        validate_manifest(value)


def test_project_version_is_required():
    value = valid()
    value["version"] = "   "
    with pytest.raises(ManifestError, match="Project version"):
        validate_manifest(value)


def test_build_step_requires_toolchain():
    value = valid()
    del value["targets"][0]["steps"][0]["toolchain"]
    with pytest.raises(ManifestError, match="toolchain"):
        validate_manifest(value)



def test_repository_self_build_manifest_is_valid_and_matches_package_version():
    root = Path(__file__).resolve().parents[1]
    manifest = load_manifest(root / "builder-upt.json")
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]

    assert manifest["project_id"] == "builder-upt"
    assert manifest["version"] == project["version"]


def test_repository_self_build_schema_documents_the_runtime_contract():
    root = Path(__file__).resolve().parents[1]
    schema = json.loads(
        (root / "schemas" / "builder-upt.project.v1.schema.json").read_text(encoding="utf-8")
    )

    assert schema["properties"]["schema"]["const"] == "builder-upt.project.v1"
    assert schema["properties"]["project_id"]["pattern"] == "^[a-z0-9][a-z0-9._-]*$"
    assert schema["properties"]["name"]["pattern"] == "\\S"
    assert schema["properties"]["targets"]["items"]["properties"]["steps"]["items"]["required"] == [
        "step_id", "dependencies", "toolchain", "argv"
    ]


def test_unknown_manifest_fields_are_rejected_at_each_level():
    value = valid()
    value["mystery"] = True
    with pytest.raises(ManifestError, match="Unsupported project manifest fields"):
        validate_manifest(value)

    value = valid()
    value["targets"][0]["mystery"] = True
    with pytest.raises(ManifestError, match="Unsupported target fields"):
        validate_manifest(value)

    value = valid()
    value["targets"][0]["steps"][0]["mystery"] = True
    with pytest.raises(ManifestError, match="Unsupported fields in step"):
        validate_manifest(value)





def test_duplicate_step_ids_are_rejected():
    value = valid()
    value["targets"][0]["steps"].append(
        {"step_id": "build", "toolchain": "python", "argv": ["python", "-V"], "dependencies": []}
    )
    with pytest.raises(ManifestError, match="Step IDs must be non-empty and unique"):
        validate_manifest(value)


def test_unknown_step_dependencies_are_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["missing"]
    with pytest.raises(ManifestError, match="unknown dependencies"):
        validate_manifest(value)


def test_step_cannot_depend_on_itself():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["build"]
    with pytest.raises(ManifestError, match="cannot depend on itself"):
        validate_manifest(value)


def test_dependencies_must_be_declared_even_when_empty():
    value = valid()
    del value["targets"][0]["steps"][0]["dependencies"]
    with pytest.raises(ManifestError, match="must declare dependencies"):
        validate_manifest(value)


def test_duplicate_step_ids_rejected():
    value = valid()
    value["targets"][0]["steps"].append({
        "step_id": "build",
        "toolchain": "python",
        "argv": ["python", "--version"],
        "dependencies": [],
    })
    with pytest.raises(ManifestError, match="Step IDs must be non-empty and unique"):
        validate_manifest(value)


def test_duplicate_dependencies_are_rejected():
    value = valid()
    value["targets"][0]["steps"].append({
        "step_id": "package",
        "toolchain": "python",
        "argv": ["python", "-m", "zipfile"],
        "dependencies": ["build", "build"],
    })
    with pytest.raises(ManifestError, match="duplicate dependencies"):
        validate_manifest(value)


def test_forward_dependencies_remain_valid_and_are_ordered_by_planner():
    from builder_upt.planner import build_plan

    value = valid()
    value["targets"][0]["steps"] = [
        {
            "step_id": "package",
            "toolchain": "python",
            "argv": ["python", "-m", "zipfile"],
            "dependencies": ["build"],
        },
        {
            "step_id": "build",
            "toolchain": "cmake",
            "argv": ["cmake", "--build", "."],
            "dependencies": [],
        },
    ]
    validate_manifest(value)
    target = value["targets"][0]
    plan = build_plan(value["project_id"], target, target["steps"])
    assert [step.step_id for step in plan.ordered_steps] == ["build", "package"]
