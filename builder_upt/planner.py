from __future__ import annotations

import heapq
import re
from typing import Any

from .errors import PlanError
from .models import BuildPlan, BuildStep

_IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_PLAN_SCHEMA = "builder-upt.build-plan.v1"


def resolve_order(steps: list[dict[str, Any]]) -> list[str]:
    """Return a stable heap-prioritized dependency-first order in O((V+E) log V) without executing commands."""
    if not isinstance(steps, list) or not steps:
        raise PlanError("BUILDER-E005 no build steps supplied")
    if len(steps) > 512:
        raise PlanError("BUILDER-E007 target exceeds the 512-step planning limit")

    identifiers: list[str] = []
    position_by_id: dict[str, int] = {}
    dependencies_by_id: dict[str, tuple[str, ...]] = {}
    dependents: dict[str, list[str]] = {}

    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise PlanError("BUILDER-E007 malformed build step", details=index)

        step_id = step.get("step_id")
        if not isinstance(step_id, str) or not _IDENTIFIER.fullmatch(step_id):
            raise PlanError("BUILDER-E007 missing or invalid step identifier", details=index)
        if step_id in position_by_id:
            raise PlanError("BUILDER-E001 duplicate step identifiers", details=step_id)

        dependencies = step.get("dependencies")
        if not isinstance(dependencies, list) or not all(
            isinstance(value, str) and _IDENTIFIER.fullmatch(value)
            for value in dependencies
        ):
            raise PlanError("BUILDER-E007 invalid dependency list", details=step_id)
        if len(dependencies) != len(set(dependencies)):
            raise PlanError("BUILDER-E007 duplicate dependency identifiers", details=step_id)
        if step_id in dependencies:
            raise PlanError("BUILDER-E007 a step cannot depend on itself", details=step_id)

        identifiers.append(step_id)
        position_by_id[step_id] = index
        dependencies_by_id[step_id] = tuple(dependencies)
        dependents[step_id] = []

    known = set(identifiers)
    indegree: dict[str, int] = {}
    for step_id, dependencies in dependencies_by_id.items():
        missing = [dependency for dependency in dependencies if dependency not in known]
        if missing:
            raise PlanError("BUILDER-E006 unresolved build dependencies", details={step_id: missing})
        indegree[step_id] = len(dependencies)
        for dependency in dependencies:
            dependents[dependency].append(step_id)

    ready = [
        (position_by_id[step_id], step_id)
        for step_id in identifiers
        if indegree[step_id] == 0
    ]
    heapq.heapify(ready)
    ordered: list[str] = []

    while ready:
        _, selected = heapq.heappop(ready)
        ordered.append(selected)
        for dependent in dependents[selected]:
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, (position_by_id[dependent], dependent))

    if len(ordered) != len(identifiers):
        cyclic = [step_id for step_id in identifiers if indegree[step_id] > 0]
        raise PlanError("BUILDER-E002 dependency cycle detected", details=cyclic)
    return ordered


def build_plan(
    project_id: str,
    target: dict[str, Any],
    steps: list[dict[str, Any]],
) -> BuildPlan:
    if not isinstance(project_id, str) or not _IDENTIFIER.fullmatch(project_id):
        raise PlanError("BUILDER-E003 project_id is required and must be canonical")
    if not isinstance(target, dict):
        raise PlanError("BUILDER-E004 target definition is required")

    target_id = target.get("target_id")
    if not isinstance(target_id, str) or not _IDENTIFIER.fullmatch(target_id):
        raise PlanError("BUILDER-E004 target_id is required and must be canonical")

    maturity = target.get("maturity", "partial")
    if not isinstance(maturity, str) or maturity not in {"verified", "partial"}:
        raise PlanError("Target is not eligible for normal build", details=maturity)

    order = resolve_order(steps)
    by_id = {step["step_id"]: step for step in steps}
    ordered_steps: list[BuildStep] = []

    for step_id in order:
        raw = by_id[step_id]
        argv = raw.get("argv")
        toolchain = raw.get("toolchain")
        expected_artifacts = raw.get("expected_artifacts", [])
        timeout = raw.get("timeout_seconds", 1800)
        if (
            not isinstance(argv, list)
            or not argv
            or not all(isinstance(item, str) and item.strip() for item in argv)
            or not isinstance(toolchain, str)
            or not toolchain.strip()
            or not isinstance(expected_artifacts, list)
            or not all(isinstance(item, str) and item for item in expected_artifacts)
            or type(timeout) is not int
            or not 1 <= timeout <= 86400
        ):
            raise PlanError("BUILDER-E007 malformed build step fields", details=step_id)
        ordered_steps.append(
            BuildStep(
                step_id=step_id,
                dependencies=tuple(raw.get("dependencies", [])),
                toolchain=toolchain,
                argv=tuple(argv),
                expected_artifacts=tuple(expected_artifacts),
                timeout_seconds=timeout,
            )
        )

    return BuildPlan(
        _PLAN_SCHEMA,
        project_id,
        target_id,
        maturity,
        tuple(ordered_steps),
    )
