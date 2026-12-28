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

## Remaining acceptance

- [ ] Test timeout/cancellation behavior for child-process trees on Windows and POSIX.
- [ ] Add cache-lock and concurrent-build tests.
- [ ] Verify archive reproducibility and exact declared-output receipts.
- [ ] Run PyInstaller/Inno Setup on a clean Windows host before claiming a verified EXE/installer.
- [ ] Add per-repository build profiles only from each repository's documented commands and expected artifacts.

Builder-UPT remains an orchestrator, not a compiler. A planned command is not authorization to execute it.
