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



def test_dependencies_must_be_declared_even_when_empty():
    value = valid()
    del value["targets"][0]["steps"][0]["dependencies"]
    with pytest.raises(ManifestError, match="must declare dependencies"):
        validate_manifest(value)



def test_manifest_rejects_duplicate_json_object_keys(tmp_path):
    raw = '{"schema":"builder-upt.project.v1","schema":"builder-upt.project.v1"}'
    path = tmp_path / "builder-upt.json"
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(ManifestError, match="Duplicate JSON object key"):
        load_manifest(path)


def test_manifest_rejects_non_standard_nan_and_infinity(tmp_path):
    raw = json.dumps(valid()).replace('"version": "1.0.0"', '"version": NaN')
    path = tmp_path / "builder-upt.json"
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(ManifestError, match="Non-standard JSON"):
        load_manifest(path)


def test_manifest_size_limit_is_checked_before_json_parsing(tmp_path, monkeypatch):
    import builder_upt.manifest as manifest_module

    monkeypatch.setattr(manifest_module, "MAX_MANIFEST_BYTES", 16)
    path = tmp_path / "builder-upt.json"
    path.write_text(" " * 17, encoding="utf-8")
    with pytest.raises(ManifestError, match="size limit"):
        load_manifest(path)


@pytest.mark.parametrize(
    "artifact",
    [
        "../outside.bin",
        "/absolute.bin",
        r"..\\outside.bin",
        "C:/outside.bin",
        "folder//output.bin",
        "folder/./output.bin",
        "folder/../output.bin",
        "folder\\output.bin",
    ],
)
def test_manifest_rejects_unsafe_artifact_paths(artifact):
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = [artifact]
    with pytest.raises(ManifestError, match="canonical relative artifact path|path segments"):
        validate_manifest(value)


def test_manifest_rejects_case_colliding_artifact_paths_across_steps():
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = ["release/App.bin"]
    value["targets"][0]["steps"].append(
        {
            "step_id": "package",
            "toolchain": "python",
            "argv": ["python", "-m", "zipfile"],
            "dependencies": ["build"],
            "expected_artifacts": ["release/app.BIN"],
        }
    )
    with pytest.raises(ManifestError, match="more than once"):
        validate_manifest(value)


def test_manifest_rejects_file_directory_artifact_prefix_collisions():
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = ["release"]
    value["targets"][0]["steps"].append(
        {
            "step_id": "package",
            "toolchain": "python",
            "argv": ["python", "-m", "zipfile"],
            "dependencies": ["build"],
            "expected_artifacts": ["release/app.zip"],
        }
    )
    with pytest.raises(ManifestError, match="overlapping artifact paths"):
        validate_manifest(value)


def test_manifest_enforces_argument_and_target_count_bounds():
    value = valid()
    value["targets"][0]["steps"][0]["argv"] = ["python"] * 257
    with pytest.raises(ManifestError, match="item limit"):
        validate_manifest(value)

    value = valid()
    value["targets"] = [
        {"target_id": f"target-{index}", "maturity": "partial",
         "steps": [{"step_id": "build", "toolchain": "python",
                    "argv": ["python", "--version"], "dependencies": []}]}
        for index in range(129)
    ]
    with pytest.raises(ManifestError, match="target limit"):
        validate_manifest(value)


def test_manifest_rejects_reserved_builder_output_names():
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = [
        "builder-upt-receipt.json"
    ]
    with pytest.raises(ManifestError, match="reserved output name"):
        validate_manifest(value)


def test_manifest_schema_patterns_match_runtime_identifiers():
    root = Path(__file__).resolve().parents[1]
    schema = json.loads(
        (root / "schemas" / "builder-upt.project.v1.schema.json").read_text(encoding="utf-8")
    )
    target = schema["properties"]["targets"]["items"]["properties"]
    step = target["steps"]["items"]["properties"]
    assert target["target_id"]["maxLength"] == 64
    assert step["step_id"]["maxLength"] == 64
    assert step["toolchain"]["pattern"] == "^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$"
    assert step["argv"]["maxItems"] == 256
    assert step["expected_artifacts"]["maxItems"] == 256



@pytest.mark.parametrize("artifact", ["CON.txt", "folder/NUL", "COM1.log", "LPT9.data", "trailing.", "trailing "])
def test_manifest_rejects_windows_reserved_and_noncanonical_names(artifact):
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = [artifact]
    with pytest.raises(ManifestError, match="Windows-reserved|non-canonical"):
        validate_manifest(value)



def test_json_schema_artifact_pattern_matches_windows_and_path_runtime_rules():
    root = Path(__file__).resolve().parents[1]
    schema = json.loads(
        (root / "schemas" / "builder-upt.project.v1.schema.json").read_text(encoding="utf-8")
    )
    pattern = re.compile(
        schema["properties"]["targets"]["items"]["properties"]["steps"]["items"]
        ["properties"]["expected_artifacts"]["items"]["pattern"]
    )
    for invalid in (
        "../outside.bin",
        "folder/./file.bin",
        "folder/../file.bin",
        "CON.txt",
        "folder/NUL",
        "COM1.log",
        "LPT9.data",
        "trailing.",
        "trailing ",
        "folder\\\\escape.bin",
        "C:/absolute.bin",
    ):
        assert pattern.match(invalid) is None, invalid
    assert pattern.match("release/application.bin")



def test_manifest_loader_rejects_symbolic_link_files(tmp_path):
    import pytest

    target = tmp_path / "real.json"
    target.write_text(json.dumps(valid()), encoding="utf-8")
    link = tmp_path / "builder-upt.json"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(ManifestError, match="non-symlink"):
        load_manifest(link)



def test_runtime_version_matches_pyproject_and_self_build_manifest():
    from builder_upt import __version__

    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads(
        (root / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    manifest = load_manifest(root / "builder-upt.json")
    assert __version__ == project["version"]
    assert manifest["version"] == project["version"]
