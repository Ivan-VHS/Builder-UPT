from __future__ import annotations

import json

import pytest

from builder_upt.runtime_governor import (
    MAX_RETRY_DELAY_MS,
    POLL_INTERVAL_MS,
    RuntimeSnapshot,
    heat_band,
    retry_delay_ms,
    retry_disposition,
    should_emit_snapshot,
    worker_budget,
)


def test_runtime_snapshot_requires_bounded_finite_values() -> None:
    with pytest.raises(ValueError):
        RuntimeSnapshot(float("nan"), 20.0, 0.0)
    with pytest.raises(ValueError):
        RuntimeSnapshot(20.0, 101.0, 0.0)
    with pytest.raises(ValueError):
        RuntimeSnapshot(20.0, 20.0, 0.0, queue_depth=1.5)  # type: ignore[arg-type]


def test_heat_bands_and_worker_budget_are_deterministic() -> None:
    cool = RuntimeSnapshot(25.0, 40.0, 10.0)
    warm = RuntimeSnapshot(25.0, 70.0, 10.0)
    hot = RuntimeSnapshot(90.0, 40.0, 10.0)
    critical = RuntimeSnapshot(97.0, 40.0, 10.0)

    assert heat_band(cool) == "cool"
    assert heat_band(warm) == "warm"
    assert heat_band(hot) == "hot"
    assert heat_band(critical) == "critical"
    assert worker_budget(cool, cpu_count=8, configured_limit=6) == 6
    assert worker_budget(warm, cpu_count=8, configured_limit=6) == 4
    assert worker_budget(hot, cpu_count=8, configured_limit=6) == 3
    gpu_hot = RuntimeSnapshot(
        20.0, 35.0, 10.0,
        gpu_utilization_percent=90.0,
        gpu_memory_percent=88.0,
        gpu_vendor="nvidia",
    )
    assert heat_band(gpu_hot) == "hot"
    assert worker_budget(gpu_hot, cpu_count=8, configured_limit=6) == 3
    assert worker_budget(critical, cpu_count=8, configured_limit=6) == 1


def test_retry_delay_is_exponential_and_capped() -> None:
    assert retry_delay_ms(1) == 250
    assert retry_delay_ms(5) == 4_000
    assert retry_delay_ms(99) == MAX_RETRY_DELAY_MS
    with pytest.raises(ValueError):
        retry_delay_ms(0)


def test_retry_requires_idempotency_and_reconciliation_for_ambiguity() -> None:
    assert retry_disposition(
        operation="build-command",
        idempotent=False,
        attempt=1,
        max_attempts=3,
        transient_failure=True,
    ) == "stop"
    assert retry_disposition(
        operation="toolchain-query",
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


def test_telemetry_uses_monotonic_730_ms_gate() -> None:
    assert POLL_INTERVAL_MS == 730
    assert should_emit_snapshot(730, 0)
    assert not should_emit_snapshot(729, 0)


def test_runtime_policy_cli_reports_budget_without_execution(capsys: pytest.CaptureFixture[str]) -> None:
    from builder_upt.cli import build_parser

    parser = build_parser()
    args = parser.parse_args([
        "runtime",
        "--cpu-percent", "90",
        "--memory-percent", "50",
        "--io-wait-percent", "10",
        "--cpu-count", "8",
        "--limit", "6",
    ])
    assert args.func(args) == 0
    output = capsys.readouterr().out
    assert '"heat_band": "hot"' in output
    assert '"worker_budget": 3' in output
    assert '"execution_started": false' in output


def test_runtime_cli_rejects_invalid_snapshot_as_builder_error() -> None:
    from builder_upt.cli import build_parser
    from builder_upt.errors import BuilderError

    args = build_parser().parse_args(["runtime", "--cpu-percent", "101"])
    with pytest.raises(BuilderError):
        args.func(args)


def test_gpu_metrics_are_optional_bounded_and_vendor_neutral() -> None:
    snapshot = RuntimeSnapshot(
        10.0, 20.0, 5.0,
        gpu_utilization_percent=99.0,
        gpu_memory_percent=96.0,
        gpu_vendor="amd",
    )
    assert heat_band(snapshot) == "critical"
    for kwargs in (
        {"gpu_utilization_percent": 101.0},
        {"gpu_memory_percent": float("nan")},
        {"gpu_vendor": "unknown"},
    ):
        with pytest.raises(ValueError):
            RuntimeSnapshot(10.0, 20.0, 5.0, **kwargs)  # type: ignore[arg-type]


def test_runtime_cli_accepts_amd_telemetry_and_reports_throttle(capsys: pytest.CaptureFixture[str]) -> None:
    from builder_upt.cli import build_parser

    parser = build_parser()
    args = parser.parse_args([
        "runtime",
        "--cpu-percent", "20",
        "--memory-percent", "30",
        "--io-wait-percent", "5",
        "--gpu-percent", "97",
        "--gpu-memory-percent", "95",
        "--gpu-vendor", "amd",
        "--cpu-count", "12",
        "--limit", "8",
    ])
    assert args.func(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["heat_band"] == "critical"
    assert report["worker_budget"] == 1
    assert report["snapshot"]["gpu_vendor"] == "amd"
    assert report["execution_started"] is False
