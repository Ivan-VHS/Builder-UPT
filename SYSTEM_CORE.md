# Builder-UPT — System Core

**Canonical graph:** `.architecture/system-core.v1.json`  
**Schema:** `.architecture/system-core.v1.schema.json`  
**Validation:** `python tools/validate_system_core.py`

This repository is organized as a domain-owned modular monolith. The composition root coordinates the subsystems below; it does not reimplement their algorithms or absorb responsibilities owned by another project.

## Composition root

`composition` is the sole declared composition entrypoint. Every subsystem must be reachable through its dependency graph; cyclic dependencies are rejected.

## Owned subsystems

### `manifest-admission`

Strict schema, bounds, duplicate-key and path admission.

Sources: `builder_upt/manifest.py`

Verification: `tests/test_manifest.py`
### `build-graph`

Deterministic dependency graph and reviewable execution plan.

Sources: `builder_upt/planner.py`, `reaper-ops/application_core.rpr`

Verification: `tests/test_planner.py`, `reaper-ops/test_build_graph.rpr`
### `execution-safety`

Approval-gated subprocess execution, cancellation and process-tree cleanup.

Sources: `builder_upt/executor.py`, `builder_upt/receipts.py`

Verification: `tests/test_executor.py`, `tests/test_receipts.py`
### `artifact-proof`

Output inventory, checksums and immutable build receipts.

Sources: `builder_upt/manifest.py`, `builder_upt/receipts.py`

Verification: `tests/test_packaging.py`

## Lifecycle and evidence

Initial state: `cold`. Readiness is granted only after required dependencies complete their own initialization and verification. The validator checks module identity, dependency closure, cycle freedom, lifecycle references and the existence of every declared source and test file.

## Architecture authority

The system-core graph is the active source of subsystem ownership, dependency order, lifecycle and evidence references. Older numbered catalogues and rule registers are historical input, not independent backlogs or completion scores. A future capability belongs in the owning subsystem with a versioned contract and executable verification; it is not added as another top-level checklist item.

## Boundaries

- The composition root orchestrates owned modules; it does not duplicate their domain algorithms.
- Cross-repository capabilities are consumed through versioned contracts and explicit adapters, never shared mutable state.
- A declared capability is not evidence of execution, hardware access, safety, or production readiness.
