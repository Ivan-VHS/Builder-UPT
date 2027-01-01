# Builder-UPT — Product Completion Profile (2027)


> **Portfolio baseline:** [Free Toolchain and Product Quality Standard — 2027](https://github.com/Ivan-VHS/Reaper/blob/docs/free-toolchain-standard-2027/docs/FREE_TOOLCHAIN_AND_PRODUCT_QUALITY_2027.md). The shared contract owns default free toolchains, release evidence and common security gates; this profile defines the product-specific implementation.
**Product boundary:** Local-first Python desktop/CLI build orchestrator. Discovery, plan, explicit approval, execution, receipts, artifact verification and packaging are separate stages. Do not silently run commands or weaken shell/path/timeout protections.

## Approved free stack
- Runtime: preserve the declared Python minimum and test Python 3.15.3 for forward compatibility.
- Environment/build: uv, pyproject metadata and reproducible dependency locks; CMake/Ninja, Cargo, .NET SDK, Go, Node/pnpm, Java and Make are detected external toolchains rather than bundled requirements.
- QA: Ruff, Pyright/mypy, pytest/Hypothesis, coverage.py, pip-audit and Bandit.
- Packaging: Python build/wheel validation and deterministic ZIP creation with SHA-256 manifest; sign release metadata where a signing key is configured.

## Release gates
1. Install from a built wheel in a clean environment and verify both CLI and Tk desktop entry points.
2. Detect toolchains safely without invoking project build scripts during discovery.
3. Validate manifest schema, unique IDs, missing dependencies, DAG ordering and cycle detection.
4. Require explicit user approval before execution; pass argument arrays directly and block shell launchers unless a declared, reviewed policy explicitly permits them.
5. Enforce per-step timeouts, bounded log streaming, controlled environment variables and safe cancellation.
6. Validate output paths against traversal and symlink escapes; verify expected artifacts by digest and reject missing or mismatched files.
7. Test idempotent receipts, failed-step recovery, retries and package creation from verified artifacts only.
8. Run adversarial tests against malicious manifests, command injection strings, symlinked output paths and large logs.
9. Produce portable archives with per-file SHA-256, dependency/license notices and a clean-machine install/launch check.

## Acceptance evidence
Record the reviewed plan, approval event, executed argument vector, step result, receipt ID, expected/actual artifact hashes and package digest. A successful build process that has not verified its declared artifacts must not be marked as a successful release.
