from __future__ import annotations

from typing import Any

from .errors import PlanError
from .models import BuildPlan, BuildStep


def resolve_order(steps: list[dict[str, Any]]) -> list[str]:
    """Return a stable dependency-first order without executing any command."""
    if not isinstance(steps, list) or not steps:
        raise PlanError("BUILDER-E005 no build steps supplied")

    identifiers: list[str] = []
    dependencies_by_id: dict[str, list[str]] = {}
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise PlanError("BUILDER-E007 malformed build step", details=index)

        step_id = step.get("step_id")
        if not isinstance(step_id, str) or not step_id.strip():
            raise PlanError("BUILDER-E007 missing or invalid step identifier", details=index)
        if step_id in identifiers:
            raise PlanError("BUILDER-E001 duplicate step identifiers", details=step_id)

        dependencies = step.get("dependencies", [])
        if not isinstance(dependencies, list) or not all(
            isinstance(value, str) and value.strip() for value in dependencies
        ):
            raise PlanError("BUILDER-E007 invalid dependency list", details=step_id)
        if len(dependencies) != len(set(dependencies)):
            raise PlanError("BUILDER-E007 duplicate dependency identifiers", details=step_id)
        if step_id in dependencies:
            raise PlanError("BUILDER-E007 a step cannot depend on itself", details=step_id)

        identifiers.append(step_id)
        dependencies_by_id[step_id] = list(dependencies)

    known = set(identifiers)
    missing = [
        [step_id, dependency]
        for step_id, dependencies in dependencies_by_id.items()
        for dependency in dependencies
        if dependency not in known
    ]
    if missing:
        raise PlanError("BUILDER-E006 unresolved build dependencies", details=missing)

    remaining = set(identifiers)
    ordered: list[str] = []
    while remaining:
        selected = next(
            (
                step_id
                for step_id in identifiers
                if step_id in remaining
                and all(dependency not in remaining
                        for dependency in dependencies_by_id[step_id])
            ),
            None,
        )
        if selected is None:
            raise PlanError(
                "BUILDER-E002 dependency cycle or unresolved edge",
                details=ordered,
            )
        ordered.append(selected)
        remaining.remove(selected)
    return ordered


def build_plan(
    project_id: str,
    target: dict[str, Any],
    steps: list[dict[str, Any]],
) -> BuildPlan:
    if not isinstance(project_id, str) or not project_id.strip():
        raise PlanError("BUILDER-E003 project_id is required")
    if not isinstance(target, dict):
        raise PlanError("BUILDER-E004 target definition is required")

    target_id = target.get("target_id", "")
    if not isinstance(target_id, str) or not target_id.strip():
        raise PlanError("BUILDER-E004 target_id is required")

    maturity = target.get("maturity", "partial")
    if not isinstance(maturity, str) or maturity not in {"verified", "partial"}:
        raise PlanError("Target is not eligible for normal build", details=maturity)

    order = resolve_order(steps)
    by_id = {step["step_id"]: step for step in steps}
    ordered_steps = tuple(
        BuildStep(
            step_id=step_id,
            dependencies=tuple(by_id[step_id].get("dependencies", [])),
            toolchain=by_id[step_id].get("toolchain", ""),
            argv=tuple(by_id[step_id]["argv"]),
            expected_artifacts=tuple(by_id[step_id].get("expected_artifacts", [])),
            timeout_seconds=by_id[step_id].get("timeout_seconds", 1800),
        )
        for step_id in order
    )
    return BuildPlan(
        "builder-upt.build-plan.v1",
        project_id,
        target_id,
        maturity,
        ordered_steps,
    )
