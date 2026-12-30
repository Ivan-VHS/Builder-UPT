# Ivan-VHS Development Mode

Builder-UPT is the common build and delivery instrument for the Ivan-VHS portfolio. It should make projects easier to inspect, plan, build, verify and package without forcing every repository into the same internal architecture.

## Operating style

- Builder-first: detect the project and toolchains, then show a deterministic plan.
- High agency, low ceremony: no extra approvals for routine, reversible work; explicit confirmation remains for command execution.
- Fast feedback: run the narrowest check first, stream output and expose the first actionable error.
- Handmade engineering: direct Python, cohesive modules, explicit failures and no ornamental abstraction layers.
- Evidence: retain receipts and SHA-256 artifact verification; never call a partial or unexecuted target verified.
- Visual identity: black/graphite, white and signal-yellow, restrained VHS texture and clean hierarchy.

## Portfolio contract

Every repository owns its code and build semantics. Builder-UPT provides a stable execution envelope through `builder-upt.json`: project id, targets, maturity, dependency-ordered steps, toolchain, argv, expected artifacts and timeouts.

The manifest is a plan, not a permission grant. `partial` remains the default maturity until the target has actually passed on a supported host. Shell composition stays disabled by default; project outputs use isolated external cache locations.

## Autonomy and fast lane

An opt-in `[VHS-FASTLANE]` PR may request documentation-only auto-merge. The GitHub workflow accepts only same-repository branches and approved Markdown paths, then waits for all associated workflow runs and check runs to complete successfully before enabling GitHub Auto-Merge with squash.

This is not a synthetic review and does not bypass active branch protection. Source, tests, schemas, build executor, security and packaging paths remain outside the fast lane.

## Shared principles

1. Keep each repository's domain ownership explicit.
2. Make parallel execution possible only for independent plan nodes.
3. Keep timeouts, output sizes and artifact roots bounded.
4. Preserve failed and successful execution receipts.
5. Hash and verify declared artifacts before packaging.
6. Keep the local workbench and CLI on the same core modules.
7. Prefer a direct retry of failed steps over rerunning successful independent work.

## DAK integration

DAK consumes Builder-UPT plans and receipts through a versioned contract. Mora is the single user-facing developer surface; Builder-UPT remains the shared build engine, not another desktop shell inside DAK.

See the DAK portfolio synthesis: [Ivan-VHS Velocity Fabric](https://github.com/Ivan-VHS/DAK/blob/main/docs/IVAN_VHS_VELOCITY_FABRIC.md).
