# Builder-UPT Reaper Provider v1

Builder-UPT is Reaper-native at this boundary: its provider is a Reaper module rather than a C wrapper. The provider imports scripts/reaper-ops/build_graph.rpr and delegates all operations to that source of truth.

| Operation | Canonical implementation |
| --- | --- |
| build.resolve_order | scripts/reaper-ops/build_graph.rpr: resolve_order |
| build.plan | scripts/reaper-ops/build_graph.rpr: build_plan |
| build.receipt.verify | scripts/reaper-ops/build_graph.rpr: verify_artifact_receipt |

The common module shape is provider_open, provider_call, provider_close. Calls are selected by operation name and positional argument list, returning OK or a stable ERR code.

The provider is plan-only and does not execute build commands. Build execution still requires explicit Builder-UPT approval and its own safety checks.

tests/reaper_provider_v1.rpr covers module import, delegation, dependency ordering, cycle rejection, plan-only behavior and artifact receipt verification.

This is a Reaper-module transport, not a native DLL. It uses the repository's existing .rpr domain logic directly; native process and filesystem boundaries remain explicit and capability-gated.