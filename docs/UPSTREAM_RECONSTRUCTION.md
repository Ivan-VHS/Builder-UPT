# Upstream and conversation reconstruction

Research performed 2026-12-28 against the available ChatGPT Library/search results and `Ivan-VHS/Builder-UPT` GitHub history.

## Confirmed repository material

- `main` at initial reconstruction: `bbb86ca1075fd42f7428fdf6bfc2a69802495e390d58ac91660f4664a60a9d1b`.
- The initial repository tree was limited to a short README and `reaper-ops/{README.md,build_graph.rpr,test_build_graph.rpr}`.
- Merged PR #1 added a Reaper declarative planner with dependency ordering, duplicate/missing dependency and cycle rejection, plan-only semantics, and artifact-receipt comparison. The original `.rpr` implementation and fixture remain under `reaper-ops/`.
- Open PR #2 (`feat(ui): add native project foundry`, head `gui/native-art-direction-2027`) contained an initial native Tk/Python GUI for CMake/Cargo, toolchain inventory, log output, explicit build confirmation, and cache-based output. Its source is preserved as `upstream-pr2/`; the root `desktop/` GUI was expanded independently and is the actual application entry point.

## Available Library / previous-work material incorporated

- `IVHS_EXE_PLATFORM_ARCHITECTURE.md`: build/release platform matrix, Windows executable and installer formats, macOS bundles/notarization, Linux packages, checksums, signing, SBOM, workflow and update/distribution concepts.
- Production readiness audit: reproducible builds, locked dependencies, clean installation, checksums, provenance, SBOM/license checks, and release gates. Its central rule is retained: do not mark unimplemented or unverified release targets as DONE.
- Earlier EXE-builder requirements: project/target detection, build and package automation, native executables and installer concepts, cross-platform delivery and Git integration. This product provides a local build orchestrator and packaging workflow; it does not claim to be a compiler or sandbox.

## Product decisions

- Keep Reaper build-graph planning and native UI as first-class product parts.
- Expand orchestration beyond CMake/Cargo to common local toolchains, but keep each actual build command explicit in a reviewed manifest.
- Project discovery and plan generation are read-only; execution requires separate confirmation.
- Keep default output in a project-unique per-user cache and redirect common tool caches externally where toolchains support it.
- Include release gates to mark unsigned, unnotarized, non-native or untested package targets as PARTIAL/NOT IMPLEMENTED until evidence exists.

## Scope limitation

This reconstruction uses available Library search and conversation context; it cannot guarantee every historical chat is indexed or retrievable. GitHub tree, merged PR and open PR were inspected independently. This validation work does not imply that all earlier historical notes were exhaustive.
