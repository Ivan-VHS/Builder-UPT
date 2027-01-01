from pathlib import Path

from builder_upt.manifest import load_manifest, validate_manifest
from builder_upt.planner import build_plan
from builder_upt.safety import validate_command


def suite_manifest():
    root = Path(__file__).resolve().parents[1]
    return load_manifest(root / "examples" / "ivan-vhs-seven-app-suite" / "builder-upt.json")


def test_ivan_vhs_suite_manifest_is_valid():
    manifest = suite_manifest()
    validate_manifest(manifest)
    assert manifest["project_id"] == "ivan-vhs-app-suite"
    assert {target["target_id"] for target in manifest["targets"]} == {
        "dak-native-desktop",
        "ventusample-workstation",
    }


def test_ivan_vhs_suite_targets_have_deterministic_configure_build_test_order():
    manifest = suite_manifest()
    expected = {
        "dak-native-desktop": ["configure", "compile", "contract-tests"],
        "ventusample-workstation": ["configure", "compile", "contract-tests"],
    }
    for target in manifest["targets"]:
        plan = build_plan(manifest["project_id"], target, target["steps"])
        assert [step.step_id for step in plan.ordered_steps] == expected[target["target_id"]]


def test_ivan_vhs_suite_uses_direct_commands_without_shell_launchers():
    manifest = suite_manifest()
    for target in manifest["targets"]:
        for step in target["steps"]:
            validate_command(list(step["argv"]))
            assert step["argv"][0] not in {"sh", "bash", "cmd", "powershell", "pwsh"}
