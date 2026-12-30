# Repository change-plan implementation — wave 1

**Date:** 2026-12-28  
**Branch:** `maintenance/plan-wave-1-20261228`  
**Scope:** Manifest graph validation, build safety and repeatable CI.

## Changes in this branch

- Manifest validation now rejects non-string target maturity values without leaking a Python `TypeError`.
- Target and step IDs reject whitespace-only values.
- Boolean timeouts are rejected (Python treats `bool` as a subclass of `int`).
- Dependency references are validated after all step IDs are collected, so valid forward references remain possible while unknown, duplicate and self-dependencies fail before execution.
- Added a Python 3.11–3.13 CI matrix for tests, compilation and wheel construction.

## Existing verification entry points

```sh
python -m compileall -q builder_upt desktop tests
python -m pytest
```

## Follow-up implementation — 2026-12-30

The wave-1 acceptance gaps have received code and regression-test updates:

- The process-tree tests now exercise the actual streaming executor API. They assert timeout state and, on POSIX, that a descendant cannot outlive the build process group.
- `run_plan` now takes an exclusive OS-backed lock on the selected output cache before creating artifacts or receipts. GUI, CLI and MCP calls that target the same cache cannot interleave writes. A concurrent-build regression test covers the single-writer contract.
- Portable ZIP metadata is normalized to a fixed timestamp, file order is stable, and the variable creation timestamp was removed from the package manifest. This makes archive output reproducible for identical file contents and permissions within the same supported Python/zlib environment.
- The package verifier checks exact ZIP membership, declared sizes and SHA-256 digests. Recursive `SHA256SUMS.txt` generation and verification now share one inventory rule and reject missing, extra, modified and duplicate entries.
- Build receipts continue to record each declared artifact's relative identity, output path, size and SHA-256 after path/symlink containment checks.

The implementation and regression tests are committed. Their new GitHub Actions result must pass before this report can claim the changes are runtime-verified.

## Remaining acceptance

- [ ] Confirm the updated process-tree and file-lock tests on both POSIX and Windows runners.
- [ ] Confirm deterministic archive and recursive checksum tests in CI.
- [ ] Run PyInstaller/Inno Setup on a clean Windows host before claiming a verified EXE/installer.
- [ ] Add per-repository build profiles only from each repository's documented commands and expected artifacts.


- [ ] Test timeout/cancellation behavior for child-process trees on Windows and POSIX.
- [ ] Add cache-lock and concurrent-build tests.
- [ ] Verify archive reproducibility and exact declared-output receipts.
- [ ] Run PyInstaller/Inno Setup on a clean Windows host before claiming a verified EXE/installer.
- [ ] Add per-repository build profiles only from each repository's documented commands and expected artifacts.

Builder-UPT remains an orchestrator, not a compiler. A planned command is not authorization to execute it.
