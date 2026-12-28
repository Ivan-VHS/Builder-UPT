# Changelog

## 1.1.0 — 2026-12-28

- Reworked the native workbench with target selection, manifest initialization, responsive inventory/log layout, progress feedback, asynchronous package creation, and guarded operation state.
- Fixed GUI execution so `{project}` and `{output}` paths are previewed and resolved consistently with the CLI.
- Added per-project cache identity to prevent collisions between projects with matching folder names.
- Redirected common Python, Cargo, Go, npm, NuGet, pip, and Maven caches outside project trees where supported.
- Added bounded live build output and failure receipts, including exit codes and timeout outcomes.
- Strengthened manifest validation for project/target/step IDs, SemVer, command lengths, timeouts, dependency edges, and cross-platform artifact paths.
- Hardened artifact path validation against Windows absolute paths, traversal, and symlink escape.
- Hardened portable packaging: reject archives inside the source tree, skip symlink paths, prune excluded directories before traversal, and verify ZIP integrity before replacing output.
- Added regression tests for the fixes, source install metadata, GUI console entry point, security/contribution docs, issue templates, and native-platform release workflow.
- Added Windows PyInstaller EXEs + Inno Setup build recipe and CI draft-release automation for Windows, Linux, and macOS.

## 1.0.0 — 2026-12-28

- Consolidated Builder-UPT Reaper build graph planner and safety contract.
- Recovered native Project Foundry GUI direction and implemented a full workbench.
- Added manifest-driven local execution, build receipts, project/toolchain inspection and CLI.
- Added portable ZIP packaging with per-file SHA-256 manifest and secret exclusions.
- Added tests, example project, architecture notes and release checklist.
- Documented platform packaging/signing features that remain out of scope or uncertified.
