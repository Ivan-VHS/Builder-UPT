# Repository-wide coding agreement — Builder-UPT

> **Shared engineering baseline:** Read [SYSTEM_CONTEXT.prompt](SYSTEM_CONTEXT.prompt) and [IVAN_VHS_STYLE_MANIFESTO.md](IVAN_VHS_STYLE_MANIFESTO.md) alongside this file. This file contains repository-specific rules; the shared context supplies the portfolio-wide workflow and ownership contracts. Preserve this repository's product role, local safety boundaries and authoritative APIs. Where a shared preference conflicts with a local safety, architecture, licensing or compatibility contract, the local contract takes precedence.

## Product scope

Builder-UPT is a local build orchestrator for toolchain discovery, deterministic planning, reviewed execution, receipts and portable packaging.

## Engineering rules

- Inspect the existing architecture, manifest schema, executor, receipt format, tests and CONTRIBUTING.md before editing build or release behavior.
- Keep discovery, planning, approval, execution, receipt collection, artifact verification and packaging as distinct states.
- Discovering a toolchain or generating a plan is not consent to execute it. Require the documented explicit approval path before running commands.
- Validate manifest schemas, executable resolution, working directories, path traversal, environment handling and resource/time limits before execution.
- Execute only reviewed plan entries through the existing guarded executor. Do not add a parallel shell runner or bypass approval and audit boundaries.
- Make command arguments, working directory, environment, exit status, captured output and cancellation behavior explicit in receipts without leaking secrets.
- Treat generated archives and release outputs as untrusted until their integrity and expected contents are verified.
- Preserve deterministic planning and stable machine-readable contracts. Version schema changes and provide compatibility or migration handling.
- Use Reaper only through capabilities and contracts that are actually implemented; do not claim Reaper compilation or build support for a project merely because its manifest can describe it.

## Verification

Follow the exact setup, lint, test, build and packaging instructions in CONTRIBUTING.md and the current source tree. Test rejected plans, unsafe paths, denied approval, failed commands, cancellation, missing tools and artifact-integrity failures. Report exactly which checks ran.

## Change discipline

Keep the local runner and approval authority narrow. Update manifest schemas, examples, receipts, docs and tests together when their contracts change. Never describe a generated plan as executed or an unverified package as a trusted release.
