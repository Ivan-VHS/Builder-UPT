# Builder-UPT — Build-to-Verified-Package Workbench

**Signature feature:** one manifest-driven pipeline that inspects a project, constructs a deterministic dependency plan, executes explicitly approved local commands, verifies outputs and creates an integrity-checked portable package.

## The recognizable build flow

**Discover → Manifest → Graph → Review → Confirm → Execute → Receipt → Verify Artifacts → Package.**

The GUI and CLI are two entry points into the same local build-orchestration core. Builder-UPT orchestrates external toolchains; it does not pretend to be a compiler or sandbox the invoked build system.

## The product's defining modules

- **Discovery:** project type and installed toolchain inventory.
- **Manifest:** versioned project/target/step contract.
- **Planner:** deterministic topological order, cycle and unresolved-edge detection.
- **Execution Broker:** direct argv, explicit approval, bounded output and timeouts.
- **Receipt:** per-step command outcome, exit code and timing.
- **Artifact Verifier:** expected paths, traversal/symlink defenses and SHA-256 evidence.
- **Packager:** secret exclusions, inventory, portable archive and self-verification.
- **Desktop / CLI:** views and commands over the same services.

## Canonical implementation authority

- [Architecture](docs/ARCHITECTURE.md) — service ownership, execution and cache boundaries.
- [Documentation index](docs/README.md) — workflow, quality and release navigation.
- [Unified application](docs/UNIFIED-APPLICATION.md) — CLI/desktop integration.
- [Manifest schema](schemas/builder-upt.project.v1.schema.json) and root `builder-upt.json` — project contract.

## Safety and integrity invariants

The planner never launches processes. Execution requires explicit operator confirmation and direct argument arrays. Per-step timeouts and bounded output are mandatory. Artifact paths are checked against traversal and symlink escape. A package is successful only after its contents and hashes pass self-verification.

## Verification

Use `python -m compileall -q builder_upt desktop packaging`, `python -m pytest`, `builder-upt doctor` and the documented self-build plan/build path. Platform/toolchain maturity is assessed per target; discovery does not imply support.
