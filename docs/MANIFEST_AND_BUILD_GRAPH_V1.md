# Builder-UPT manifest and build-graph validation v1

**Manifest schema:** builder-upt.project.v1  
**Validation:** builder_upt/manifest.py  
**Planner:** builder_upt/planner.py  
**Tests:** tests/test_manifest.py, tests/test_planner.py

## Responsibility split

| Layer | Responsibility | It does not do |
|---|---|---|
| Manifest validator | JSON shape, allowed fields, required values, unique IDs, maturity, argv, timeout and dependency references. | Launch build commands or choose an execution environment. |
| Planner | Stable topological order and graph-cycle rejection; returns a plan-only model. | Spawn processes or mutate project files. |
| Executor | Requires explicit confirmation, validates artifact paths, executes direct argument arrays and records receipts. | Claim to sandbox the invoked compiler or build scripts. |
| Packager | Builds a portable archive, excludes known secret/cache paths and verifies declared sizes and SHA-256 hashes. | Sign a release or publish it automatically. |

## Manifest invariants

- Top-level, target and step objects reject unknown keys.
- Project IDs use the canonical lowercase identifier pattern.
- Target IDs and step IDs are unique in their respective scopes.
- Every step declares its dependencies, including an empty array for a root step.
- A step cannot list duplicate dependencies, depend on itself or reference a missing step.
- argv is a non-empty array of non-empty argument strings; commands are never parsed as shell text by the planner.
- Target maturity is one of verified, partial or experimental. Normal build plans allow only verified and partial.
- Timeouts are integers from 1 to 86,400 seconds; booleans are not accepted as integers.

Manifest validation checks graph references; the planner separately detects cycles and computes a stable dependency-first order.

## Graph model

    configure
        |
        v
    compile
        |
        v
    package

For each iteration, the planner chooses the first still-pending step in manifest order whose dependencies have all been placed. This preserves deterministic ordering for independent steps. Missing edges, duplicate IDs, duplicate edges, self-edges and cycles fail with a typed PlanError.

## Verification

The test suite covers valid manifests, duplicate target/step IDs, strict field sets, maturity and timeout types, explicit empty dependency arrays, duplicate/missing/self dependency references, malformed graph input, cycle rejection and stable plan-only behavior.

Run:

    python -m pytest tests/test_manifest.py tests/test_planner.py

## Safety boundary

The planner never executes a command. Execution remains a separate opt-in path that requires explicit confirmation. A validated manifest is a well-formed plan description; it is not proof that the toolchain exists, that a build will succeed, or that the invoked build process is sandboxed.
