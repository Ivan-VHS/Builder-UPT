"""Resource-aware runtime policies for Builder-UPT.

The module is intentionally side-effect free. It helps the planner/executor decide
when to throttle and whether a retry is safe; it does not launch commands or turn
the local build runner into a sandbox.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal

POLL_INTERVAL_MS = 730
DEFAULT_RETRY_BASE_MS = 250
MAX_RETRY_DELAY_MS = 30_000


@dataclass(frozen=True, slots=True)
class RuntimeSnapshot:
    cpu_percent: float
    memory_percent: float
    io_wait_percent: float
    queue_depth: int = 0
    gpu_utilization_percent: float | None = None
    gpu_memory_percent: float | None = None
    gpu_vendor: Literal["nvidia", "amd", "other"] | None = None

    def __post_init__(self) -> None:
        for label, value in (
            ("cpu_percent", self.cpu_percent),
            ("memory_percent", self.memory_percent),
            ("io_wait_percent", self.io_wait_percent),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0.0 <= value <= 100.0
            ):
                raise ValueError(f"{label} must be a finite number in the range 0..100")
        for label, value in (
            ("gpu_utilization_percent", self.gpu_utilization_percent),
            ("gpu_memory_percent", self.gpu_memory_percent),
        ):
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0.0 <= value <= 100.0
            ):
                raise ValueError(f"{label} must be None or a finite number in the range 0..100")
        if self.gpu_vendor not in {None, "nvidia", "amd", "other"}:
            raise ValueError("gpu_vendor must be nvidia, amd, other or None")
        if isinstance(self.queue_depth, bool) or not isinstance(self.queue_depth, int) or self.queue_depth < 0:
            raise ValueError("queue_depth must be a non-negative integer")


def heat_band(snapshot: RuntimeSnapshot) -> Literal["cool", "warm", "hot", "critical"]:
    """Return the hottest observed resource band."""
    observed = [
        snapshot.cpu_percent,
        snapshot.memory_percent,
        snapshot.io_wait_percent,
    ]
    if snapshot.gpu_utilization_percent is not None:
        observed.append(snapshot.gpu_utilization_percent)
    if snapshot.gpu_memory_percent is not None:
        observed.append(snapshot.gpu_memory_percent)
    peak = max(observed)
    if peak >= 95.0:
        return "critical"
    if peak >= 85.0:
        return "hot"
    if peak >= 65.0:
        return "warm"
    return "cool"


def worker_budget(
    snapshot: RuntimeSnapshot,
    *,
    cpu_count: int,
    configured_limit: int,
) -> int:
    """Calculate a deterministic worker ceiling; never returns less than one."""
    if isinstance(cpu_count, bool) or not isinstance(cpu_count, int) or cpu_count < 1:
        raise ValueError("cpu_count must be a positive integer")
    if isinstance(configured_limit, bool) or not isinstance(configured_limit, int) or configured_limit < 1:
        raise ValueError("configured_limit must be a positive integer")

    ceiling = min(cpu_count, configured_limit)
    band = heat_band(snapshot)
    if band == "critical":
        return 1
    if band == "hot":
        return max(1, ceiling // 2)
    if band == "warm":
        return max(1, (ceiling * 3) // 4)
    return ceiling


def retry_delay_ms(
    attempt: int,
    *,
    base_delay_ms: int = DEFAULT_RETRY_BASE_MS,
    max_delay_ms: int = MAX_RETRY_DELAY_MS,
) -> int:
    """Capped exponential backoff. attempt=1 returns the base delay."""
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 1:
        raise ValueError("attempt must be a positive integer")
    if (
        isinstance(base_delay_ms, bool) or not isinstance(base_delay_ms, int)
        or isinstance(max_delay_ms, bool) or not isinstance(max_delay_ms, int)
        or base_delay_ms < 0 or max_delay_ms < 0
    ):
        raise ValueError("retry delays must be non-negative integers")
    delay = min(base_delay_ms, max_delay_ms)
    for _ in range(attempt - 1):
        if delay >= max_delay_ms:
            break
        delay = min(delay * 2, max_delay_ms)
    return delay


def retry_disposition(
    *,
    operation: str,
    idempotent: bool,
    attempt: int,
    max_attempts: int,
    transient_failure: bool,
    ambiguous_side_effect: bool = False,
) -> Literal["retry", "stop", "reconcile-first"]:
    """Only retry operations explicitly declared idempotent.

    An ambiguous side effect always requires reconciliation before retrying.
    Build commands remain non-retryable unless their manifest explicitly opts in.
    """
    if not isinstance(operation, str) or not operation.strip():
        raise ValueError("operation is required")
    if not isinstance(idempotent, bool) or not isinstance(transient_failure, bool) or not isinstance(ambiguous_side_effect, bool):
        raise ValueError("retry policy flags must be booleans")
    if (
        isinstance(attempt, bool) or not isinstance(attempt, int)
        or isinstance(max_attempts, bool) or not isinstance(max_attempts, int)
        or attempt < 1 or max_attempts < 1 or attempt > max_attempts
    ):
        raise ValueError("attempt counters are outside the configured integer budget")
    if ambiguous_side_effect:
        return "reconcile-first"
    if not idempotent or not transient_failure or attempt >= max_attempts:
        return "stop"
    return "retry"


def should_emit_snapshot(now_ms: int, last_emit_ms: int | None) -> bool:
    """Throttle local telemetry to 730 ms; callers must use monotonic time."""
    if isinstance(now_ms, bool) or not isinstance(now_ms, int) or now_ms < 0:
        raise ValueError("now_ms must be a non-negative integer")
    if last_emit_ms is not None and (
        isinstance(last_emit_ms, bool) or not isinstance(last_emit_ms, int) or last_emit_ms < 0
    ):
        raise ValueError("last_emit_ms must be a non-negative integer")
    return last_emit_ms is None or now_ms - last_emit_ms >= POLL_INTERVAL_MS


def _self_test() -> None:
    cool = RuntimeSnapshot(20.0, 35.0, 10.0, 0)
    hot = RuntimeSnapshot(92.0, 70.0, 30.0, 4)
    assert heat_band(cool) == "cool"
    assert heat_band(hot) == "hot"
    accelerator_hot = RuntimeSnapshot(
        20.0, 35.0, 10.0,
        gpu_utilization_percent=96.0,
        gpu_memory_percent=92.0,
        gpu_vendor="amd",
    )
    assert heat_band(accelerator_hot) == "critical"
    assert worker_budget(accelerator_hot, cpu_count=16, configured_limit=8) == 1
    assert worker_budget(cool, cpu_count=8, configured_limit=6) == 6
    assert worker_budget(hot, cpu_count=8, configured_limit=6) == 3
    assert retry_delay_ms(5) == 4_000
    assert retry_delay_ms(99) == MAX_RETRY_DELAY_MS
    assert retry_disposition(
        operation="cmake-build",
        idempotent=False,
        attempt=1,
        max_attempts=3,
        transient_failure=True,
    ) == "stop"
    assert retry_disposition(
        operation="read-toolchain-version",
        idempotent=True,
        attempt=1,
        max_attempts=3,
        transient_failure=True,
    ) == "retry"
    assert retry_disposition(
        operation="publish-artifact",
        idempotent=True,
        attempt=1,
        max_attempts=3,
        transient_failure=True,
        ambiguous_side_effect=True,
    ) == "reconcile-first"
    assert should_emit_snapshot(730, 0)
    assert not should_emit_snapshot(729, 0)


if __name__ == "__main__":
    _self_test()
    print("BUILDER_UPT_RUNTIME_GOVERNOR:PASS")
