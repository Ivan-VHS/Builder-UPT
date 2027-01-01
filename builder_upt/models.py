from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Toolchain:
    name: str
    executable: str | None
    version: str | None = None
    available: bool = False


@dataclass(frozen=True)
class Project:
    root: Path
    name: str
    kind: str
    manifest: Path | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BuildStep:
    step_id: str
    dependencies: tuple[str, ...]
    toolchain: str
    argv: tuple[str, ...]
    expected_artifacts: tuple[str, ...] = ()
    timeout_seconds: int = 1800


@dataclass(frozen=True)
class BuildPlan:
    schema: str
    project_id: str
    target_id: str
    target_maturity: str
    ordered_steps: tuple[BuildStep, ...]
    execution: str = "plan_only"
    commands_executed: bool = False

    def _payload(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "project_id": self.project_id,
            "target_id": self.target_id,
            "target_maturity": self.target_maturity,
            "ordered_steps": [
                {
                    "step_id": step.step_id,
                    "dependencies": list(step.dependencies),
                    "toolchain": step.toolchain,
                    "argv": list(step.argv),
                    "expected_artifacts": list(step.expected_artifacts),
                    "timeout_seconds": step.timeout_seconds,
                    "execution": "not_started",
                }
                for step in self.ordered_steps
            ],
            "execution": self.execution,
            "commands_executed": self.commands_executed,
        }

    @property
    def plan_sha256(self) -> str:
        canonical = json.dumps(
            self._payload(), ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def as_dict(self) -> dict[str, Any]:
        payload = self._payload()
        payload["plan_sha256"] = self.plan_sha256
        return payload
