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

## Continuity doctrine and implementation evidence (mandatory)

Use [Continuity Doctrine v1](docs/CONTINUITY_DOCTRINE_V1.md) as the cross-cutting engineering baseline and maintain [Continuity Evidence Ledger](docs/CONTINUITY_EVIDENCE_LEDGER_V1.json) as the repository-local control inventory.

For each C001-C100 control:
- map the requirement to the actual domain-owned source, contract, configuration or executable guard;
- identify positive, negative, boundary and failure-path tests that exercise that behavior;
- record the exact repository-native command and CI workflow;
- record the verified revision and the remaining work before changing its maturity status.

A path in candidate_evidence is only a navigation hint, not proof. Keep controls planned or blocked until an implementation and its executable verification are reviewed. A partial or implemented status requires an assigned verification command and reviewed evidence references. A green ledger audit proves only ledger structure and safe references; it does not certify product completeness.

Use only this repository's existing languages, runtimes, compilers and build system. Do not add a language or parallel subsystem for portfolio uniformity. Preserve local ownership, API/ABI, data formats, safety boundaries and source-of-truth rules.

Run:
python -m py_compile tools/validate_continuity_doctrine.py tests/test_continuity_doctrine.py
python -m unittest discover -s tests -p "test_continuity_doctrine.py" -v
python tools/validate_continuity_doctrine.py

 
## Repository completeness profile

Keep [repository-completeness.v1.json](repository-completeness.v1.json) and [the completeness guide](docs/REPOSITORY_ENGINEERING_COMPLETENESS_V1.md) aligned with the real source tree and deployed workflows. The structural verifier is `tools/verify_repository_completeness.py`; run `python tools/verify_repository_completeness.py` after changing paths, documentation links or workflow contracts. Update the profile and its tests in the same change. A passing structural audit is not product-completion evidence.


## Reaper-mandated execution authority v1 (mandatory)

- Reaper is the only admission, policy and dispatch authority for executable foreign-language layers in this repository. Do not directly launch a foreign interpreter, shell, language CLI, plugin or child program outside a verified Reaper dispatch path.
- Foreign-language execution is default-deny. Enable an adapter only after a Reaper dispatcher, bounded frontend, semantic bridge, typed-IR verifier, backend, source maps, differential conformance, explicit capability, operator approval and resource limits are all present and tested.
- The universal foreign dispatcher is not qualified. Keep foreign execution blocked; never use a raw interpreter or shell as a fallback. A catalogue entry, .rpr wrapper or parser check is not execution evidence.
- Reaper owns application/domain policy and orchestration. Preserve this repository's declared native boundary (native OS process-spawn adapter; bounded calls to explicitly approved external compilers and build tools); native code is allowed only behind a versioned ABI, reviewed adapter and Reaper admission. Do not rewrite qualified native mechanisms merely for language uniformity.
- Preserve JSON/YAML/Markdown/HTML/CSS/SQL/Dockerfile and other interchange artifacts as data or target descriptors. Reaper owns applicable validation, query contracts, generation and orchestration, not destructive extension renaming.
- Keep legacy sources until positive, negative, malformed-input, boundary and differential parity evidence passes. See [Reaper-mandated execution authority](docs/REAPER_MANDATORY_EXECUTION_V1.md) and its executable policy/tests.
