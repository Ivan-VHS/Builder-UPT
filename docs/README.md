# Builder-UPT documentation index

> A map of the build orchestrator's architecture, workflow, quality and release documents. This page is navigation; every linked page must remain understandable when opened directly.

## Start here

- [Repository overview](../README.md) — product purpose, supported project types, requirements, install and launch commands.
- [Documentation profile](DOCUMENTATION_PROFILE_V1.md) — Builder-UPT-specific requirements for manifests, build graphs, approval, execution receipts and artifact integrity.
- [Architecture](ARCHITECTURE.md) — core components and ownership.
- [Build Workbench Experience v1](BUILD_WORKBENCH_EXPERIENCE_V1.md) — desktop workflow and operator experience.
- [Unified application](UNIFIED-APPLICATION.md) — application and CLI integration boundaries.

## Quality and delivery

- [Quality audit](QUALITY_AUDIT.md) — quality findings and remediation context.
- [Validation report](VALIDATION_REPORT.md) — recorded validation and its evidence boundary.
- [Release checklist](RELEASE_CHECKLIST.md) — release gates and artifact checks.
- [UI non-regression policy](UI_NON_REGRESSION_POLICY_V1.md) — UI behavior and regression acceptance.
- [Upstream reconstruction](UPSTREAM_RECONSTRUCTION.md) — retained upstream reconstruction notes.

## How to read technical pages

Follow the operation's lifecycle: discovery → manifest validation → dependency planning → review/approval → execution → artifact verification → packaging. Determine whether a document describes inspection, a proposed plan or a command that actually executes. Requirements for an external compiler or build system must be stated separately from Builder-UPT's own Python/Tk runtime.

## Shared editorial contract

Use the [Ivan-VHS Unified Documentation and Semantics Standard v1.3](https://github.com/Ivan-VHS/DAK/blob/docs/standalone-visual-documentation-v1/docs/UNIFIED_DOCUMENTATION_STANDARD.md) together with the [Builder-UPT documentation profile](DOCUMENTATION_PROFILE_V1.md). Update this index when a major topic hub is added, moved or retired.


## Executable contracts

- [Manifest and build-graph validation v1](MANIFEST_AND_BUILD_GRAPH_V1.md) — strict manifest validation, dependency graph checks, stable planning and the no-execution boundary.
