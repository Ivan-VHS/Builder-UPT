import pytest
from builder_upt.errors import ManifestError
from builder_upt.manifest import validate_manifest


def valid():
    return {"schema":"builder-upt.project.v1", "name":"demo", "targets":[
        {"target_id":"linux-x64", "maturity":"partial", "steps":[
            {"step_id":"build", "argv":["cmake", "--build", "."], "dependencies":[]}
        ]}
    ]}

def test_valid_manifest():
    validate_manifest(valid())

def test_duplicate_target_rejected():
    value=valid(); value["targets"].append(value["targets"][0])
    with pytest.raises(ManifestError): validate_manifest(value)

def test_empty_command_rejected():
    value=valid(); value["targets"][0]["steps"][0]["argv"]=[]
    with pytest.raises(ManifestError): validate_manifest(value)

def test_unknown_dependency_rejected_during_manifest_validation():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["missing"]
    with pytest.raises(ManifestError, match="unknown dependency"):
        validate_manifest(value)


def test_duplicate_dependency_rejected():
    value = valid()
    value["targets"][0]["steps"].append(
        {"step_id": "package", "argv": ["python", "-m", "zipfile"],
         "dependencies": ["build", "build"]}
    )
    with pytest.raises(ManifestError, match="duplicate dependencies"):
        validate_manifest(value)


def test_self_dependency_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["dependencies"] = ["build"]
    with pytest.raises(ManifestError, match="cannot depend on itself"):
        validate_manifest(value)


def test_boolean_timeout_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["timeout_seconds"] = True
    with pytest.raises(ManifestError, match="Invalid timeout"):
        validate_manifest(value)


def test_non_string_maturity_rejected_without_type_error():
    value = valid()
    value["targets"][0]["maturity"] = []
    with pytest.raises(ManifestError, match="Unsupported target maturity"):
        validate_manifest(value)



def test_whitespace_only_command_argument_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["argv"] = ["cmake", "   "]
    with pytest.raises(ManifestError, match="argv string array"):
        validate_manifest(value)


def test_whitespace_only_artifact_path_rejected():
    value = valid()
    value["targets"][0]["steps"][0]["expected_artifacts"] = ["   "]
    with pytest.raises(ManifestError, match="expected_artifacts"):
        validate_manifest(value)
