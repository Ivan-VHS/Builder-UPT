# Builder-UPT — Deterministic Build-to-Verified-Package Pipeline

**Document type:** Product Core contract v1  
**Status:** Architecture target and consolidation guide; supported toolchains, target maturity and CI results remain individually qualified.

## Signature feature

Builder-UPT's defining feature is one **reviewed and deterministic build pipeline** that turns a discovered project into a validated dependency plan, performs explicitly approved local steps, verifies outputs and produces a portable integrity-checked package.

## Canonical build flow

1. Inspect the project and discover its declared build files and installed toolchains.
2. Normalize targets, dependencies, commands, timeouts and expected artifacts into one manifest.
3. Validate identifiers, missing dependencies, cycles, maturity and path constraints.
4. Produce a deterministic plan for operator review.
5. Require explicit confirmation before launching allowed commands with direct argument arrays.
6. Capture bounded output, exit status and an execution receipt for each step.
7. Verify declared artifacts, paths and SHA-256 hashes.
8. Package the selected outputs into a portable archive and verify the archive inventory.

## One orchestration core

- **Discovery:** owns project and toolchain detection.
- **Manifest and graph model:** own target declarations, dependency identity and deterministic ordering.
- **Policy and planner:** own maturity, command safety, timeouts and approval eligibility.
- **Executor:** owns bounded process launch, streaming output and exit results.
- **Receipt and artifact verifier:** own run evidence, path/symlink checks and hash validation.
- **Packager:** owns exclusions, inventory, archive creation and self-verification.
- **CLI and Tk workbench:** are entry points over these same services; the legacy launcher remains a compatibility route, not a second product.

## Integration rules

- The manifest is the project contract; discovery may propose it but must not silently authorize execution.
- The dependency graph is canonical and deterministic; GUI and CLI must not calculate separate plans.
- Execute direct argument arrays, enforce per-step timeouts and block shell launchers unless an explicitly reviewed adapter permits them.
- Keep project outputs and external tool caches outside protected source paths where configured.
- Validate every expected artifact and reject path traversal or symlink escape.
- Separate plan acceptance, command start, process success, artifact verification and package success.
- Reuse the shared manifest, graph, policy and receipt modules before creating another build path.

## Acceptance gates

- Duplicate IDs, missing dependencies, cycles and unsupported toolchains are reported before execution.
- The same manifest produces the same plan in CLI and GUI.
- No command runs without the documented approval gate.
- Timeouts and bounded output are enforced for every executed step.
- Receipts identify each step, command result and artifact evidence.
- Packaging excludes configured secrets, validates hashes and passes archive self-verification.
- Self-build uses the same pipeline as projects orchestrated by Builder-UPT.

## Product boundary

Builder-UPT is a local build orchestrator. It does not install arbitrary external toolchains or guarantee that every detected project can be built; target maturity, platform availability and exact CI evidence remain explicit.
