# Builder-UPT — Portfolio Roadmap 2027

**Task:** 2027-01-01-portfolio-roadmap-auto-realization
**Role:** Local build/release orchestration, toolchain discovery, guarded execution and artifact verification.

## Baseline
Builder-UPT shares discovery, declarative planning, safety review, execution receipts and packaging between CLI and desktop workbench. Commands use argument arrays, limits and path checks. A reviewed plan is not a security guarantee for arbitrary third-party build scripts.

## Stages
1. **P0 — Project discovery.** Detect manifests, languages, toolchains and existing verification entry points. Gate: deterministic inventory and explicit unknown-toolchain state.
2. **P1 — Dependency-aware plan.** Validate IDs, dependencies, cycles, target names, expected outputs and commands. Gate: malformed and cyclic plans fail closed.
3. **P2 — Execution authorization.** Require reviewed intent, safe workspace, bounded arguments/time/output and explicit adapter capability. Gate: no shell-launcher or unapproved side effect by default.
4. **P3 — Incremental build/test.** Pin source/base revision, toolchain version, environment and cache inputs; make retry idempotent. Gate: reproducible receipt and clean failure handling.
5. **P4 — Artifact qualification.** Check paths, symlinks, hashes, file inventory, licenses and secret/private-key exclusion. Gate: corrupt/traversal/secret fixtures rejected.
6. **P5 — Packaging and delivery.** Create reproducible archives and hand receipts to SAM for review/merge policy. Gate: package verify round-trip and immutable manifest.

## First slice
Add a portfolio-roadmap manifest example; validate dependency-ready step selection; emit bounded execution receipts; do not automatically deploy or publish.

## Cross-repository boundaries
Reaper owns step policy and planning. SAM owns GitHub PR/merge actuator and remote reconciliation. Each project owns its build/test commands. No tool may silently bypass repository checks.

## Completion
A successful build is not a release. Release, publication, firmware and destructive cleanup remain separately authorized operations.