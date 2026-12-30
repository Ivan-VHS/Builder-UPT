import pytest
from builder_upt.errors import PlanError
from builder_upt.planner import build_plan, resolve_order


def steps():
    return [
        {"step_id": "configure", "dependencies": [], "toolchain": "cmake", "argv": ["cmake", "-S", "."]},
        {"step_id": "compile", "dependencies": ["configure"], "toolchain": "cmake", "argv": ["cmake", "--build", "."]},
        {"step_id": "package", "dependencies": ["compile"], "toolchain": "zip", "argv": ["python", "-m", "zipfile"]},
    ]

def test_dependency_first_order():
    assert resolve_order(steps()) == ["configure", "compile", "package"]

def test_missing_dependency_is_rejected():
    broken = steps()
    broken[0]["dependencies"] = ["missing"]
    with pytest.raises(PlanError, match="unresolved build dependencies"):
        resolve_order(broken)

def test_cycle_is_rejected():
    cycle = [
        {"step_id": "a", "dependencies": ["b"], "argv": ["a"]},
        {"step_id": "b", "dependencies": ["a"], "argv": ["b"]},
    ]
    with pytest.raises(PlanError, match="cycle"):
        resolve_order(cycle)

def test_duplicate_ids_are_rejected():
    duplicate = steps() + [dict(steps()[0])]
    with pytest.raises(PlanError, match="duplicate"):
        resolve_order(duplicate)

def test_plan_is_only_a_plan():
    plan = build_plan("demo", {"target_id": "linux-x64", "maturity": "verified"}, steps())
    assert plan.execution == "plan_only"
    assert plan.commands_executed is False
    assert plan.ordered_steps[-1].step_id == "package"

def test_experimental_target_is_blocked():
    with pytest.raises(PlanError):
        build_plan("demo", {"target_id": "preview", "maturity": "experimental"}, steps())

def test_duplicate_dependencies_and_self_edges_are_rejected():
    duplicate = steps()
    duplicate[1]["dependencies"] = ["configure", "configure"]
    with pytest.raises(PlanError, match="duplicate dependency"):
        resolve_order(duplicate)

    self_edge = steps()
    self_edge[0]["dependencies"] = ["configure"]
    with pytest.raises(PlanError, match="cannot depend on itself"):
        resolve_order(self_edge)


def test_malformed_step_shape_is_reported_as_plan_error():
    with pytest.raises(PlanError, match="malformed build step"):
        resolve_order([None])

    missing_id = [{"dependencies": [], "argv": ["echo"]}]
    with pytest.raises(PlanError, match="step identifier"):
        resolve_order(missing_id)


def test_build_plan_rejects_non_mapping_target():
    with pytest.raises(PlanError, match="target definition"):
        build_plan("demo", None, steps())



def test_kahn_order_is_stable_when_new_nodes_become_ready():
    graph = [
        {"step_id": "a", "dependencies": ["b"], "argv": ["a"]},
        {"step_id": "b", "dependencies": [], "argv": ["b"]},
        {"step_id": "c", "dependencies": [], "argv": ["c"]},
        {"step_id": "d", "dependencies": ["b", "c"], "argv": ["d"]},
    ]
    assert resolve_order(graph) == ["b", "a", "c", "d"]


def test_large_chain_is_planned_without_recursive_depth():
    graph = []
    for index in range(512):
        graph.append(
            {
                "step_id": f"step-{index}",
                "dependencies": [] if index == 0 else [f"step-{index - 1}"],
                "argv": ["python", "--version"],
            }
        )
    ordered = resolve_order(graph)
    assert len(ordered) == 512
    assert ordered[0] == "step-0"
    assert ordered[-1] == "step-511"


def test_plan_fingerprint_is_stable_and_changes_with_arguments():
    first = build_plan("demo", {"target_id": "linux-x64", "maturity": "verified"}, steps())
    second = build_plan("demo", {"target_id": "linux-x64", "maturity": "verified"}, steps())
    assert first.plan_sha256 == second.plan_sha256
    assert first.as_dict()["plan_sha256"] == first.plan_sha256

    changed = steps()
    changed[-1]["argv"] = ["python", "-m", "zipfile", "-c"]
    third = build_plan("demo", {"target_id": "linux-x64", "maturity": "verified"}, changed)
    assert third.plan_sha256 != first.plan_sha256


def test_plan_rejects_invalid_step_fields_as_plan_error():
    invalid = steps()
    invalid[0]["timeout_seconds"] = True
    with pytest.raises(PlanError, match="malformed build step fields"):
        build_plan("demo", {"target_id": "linux-x64", "maturity": "partial"}, invalid)
