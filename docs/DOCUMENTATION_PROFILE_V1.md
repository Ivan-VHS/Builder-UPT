# Builder-UPT — Documentation Profile v1

> **Purpose:** make every Builder-UPT user, CLI, manifest, build-graph, packaging and release document independently usable while preserving deterministic planning, explicit approval and artifact-integrity contracts.
>
> **Role:** repository-specific editorial profile. The shared normative rules live in [Ivan-VHS Unified Documentation and Semantics Standard v1.3](https://github.com/Ivan-VHS/DAK/blob/docs/standalone-visual-documentation-v1/docs/UNIFIED_DOCUMENTATION_STANDARD.md).

## Reader context

Builder-UPT is a local Python build orchestrator with a native Tk desktop workbench and CLI. It detects project toolchains, reads declarative manifests, validates a dependency graph, reviews execution plans, runs explicitly approved commands, records receipts, verifies artifacts and creates portable release archives.

## Facts every relevant page must keep explicit

- Distinguish project discovery, toolchain detection, manifest parsing, dependency planning, command execution, artifact verification and packaging.
- State the CLI command, options, working directory, required manifest fields, defaults, exit behavior and resulting files exactly.
- Preserve project-type support claims and prerequisites. Detecting a project type does not mean every build step or external tool is installed.
- Document graph semantics: unique step IDs, dependency edges, missing dependencies, cycle detection and deterministic ordering.
- Explain approval behavior before execution. Shell launchers are blocked by default; commands are passed as argument arrays with per-step timeouts.
- State cache ownership and location, environment handling, bounded output behavior and receipt contents.
- Preserve artifact path checks, symlink/traversal protections, SHA-256 verification, excluded secret/private-key files and ZIP self-verification behavior.
- Distinguish the Python application package from selected project toolchains and release packagers such as PyInstaller or Inno Setup.
- Mark roadmap/compatibility launchers and Reaper build-graph adapters without implying that they are the canonical application path.

## Recommended visual treatment

| Document subject | Useful visual |
|---|---|
| Build lifecycle | Discover → inspect → plan → review/approve → execute → verify → package. |
| Dependency graph | Small DAG with a missing-dependency and cycle example. |
| Manifest | Field table with type, default, required/optional and validation. |
| Safety | Approval gate, argument-array execution, timeout and blocked-shell branch. |
| Release | Build outputs → hash manifest → exclusions → ZIP → self-verification. |

## Self-contained page pattern

1. At a glance: audience, command/UI, supported project type and status.
2. Requirements: Python/Tk version, external toolchain and operating system.
3. Inputs: exact manifest, paths, environment and permissions.
4. Contract: plan semantics, execution behavior, outputs and receipts.
5. Safety/failures: approval, timeouts, path handling, secrets and recovery.
6. Verification: reproducible command, expected artifact and integrity check.

## Acceptance

- [ ] The reader can tell whether the page only inspects/plans or actually executes a build.
- [ ] Approval requirements and command-execution restrictions appear before execution instructions.
- [ ] Manifest fields, dependency semantics, timeouts and path-safety rules are exact.
- [ ] Build success and artifact integrity are reported as separate checks.
- [ ] Screenshots and UI diagrams do not imply that unsupported project toolchains are bundled.
