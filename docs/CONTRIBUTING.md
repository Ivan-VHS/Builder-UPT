# Contributing to Builder-UPT

Builder-UPT is a local-first build orchestrator. Contributions should preserve deterministic planning, explicit execution consent, safe path handling, reproducible packaging, and the boundary between the orchestrator and external compilers.

## Development setup
- Python 3.11 or newer.
- Tk support when changing the desktop workbench.
- Project-specific toolchains only when working on their adapters.

```sh
python -m venv .venv
# Activate the environment, then:
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install pytest build
```

## Verify changes
```sh
python -m compileall -q builder_upt desktop tests
pytest -q
builder-upt --version
python -m build
```

For changes to command execution, manifests, packaging, or filesystem handling, add regression tests for invalid input, failure paths, path traversal, timeouts, and deterministic output as applicable.

## Engineering expectations
- Keep subprocess arguments as argument arrays; do not enable shell execution by default.
- Preserve explicit user confirmation for build execution.
- Never log secrets or copy private keys into build packages.
- Keep generated output outside the source tree where the current contract requires it.
- Update user documentation and changelog entries for user-visible behavior.
- Keep dependencies minimal and justify new runtime dependencies.

## Pull requests
Explain the motivation, scope, compatibility impact, and verification performed. Do not claim a platform or toolchain is supported unless it has been tested or the limitation is documented.

## Shared Ivan-VHS style contract

Apply the shared [Ivan-VHS / Infernal Systems Manifesto](IVAN_VHS_STYLE_MANIFESTO.md) and repository [AI context](SYSTEM_CONTEXT.prompt). This shared layer supplements, and never weakens, this repository's local architecture, safety, security, licensing, API/ABI, source-of-truth and verification requirements. Reuse existing capabilities before introducing new subsystems; keep side effects, resource limits and maturity evidence explicit; update tests and documentation with affected contracts.

## Local shared-style check

Run the contract guard directly with `bash scripts/validate_ivan_vhs_style.sh`. For automatic local execution, install the development-only pre-commit tool and activate the repository hook:

```sh
python -m pip install pre-commit
pre-commit install
pre-commit run --all-files
```

The same repository-contract guard runs in GitHub Actions. Pre-commit is a development tool, not an application/runtime dependency.
