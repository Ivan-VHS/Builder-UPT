# Builder-UPT — Unified Master Roadmap 2027

**Document ID:** BUILDER-UPT-MASTER/2.0.0  
**Role:** Local build orchestration, toolchain discovery, guarded execution, artifact verification and portable packaging.

## 0. Authority and product boundary

This is the sole combined Builder-UPT roadmap. It unifies discovery, manifest/build graph, planner, executor, receipts, packaging, desktop workbench, quality and release plans. Builder-UPT does not compile source itself and does not sandbox arbitrary build scripts. A build command can execute code as the current user; untrusted projects require a disposable least-privileged worker.

Reaper owns cross-project policy and step contracts. Each project owns its build/test commands. SAM owns GitHub PR and remote reconciliation. Builder-UPT owns local toolchain discovery, reviewed build execution, artifact verification and packaging. A successful command is not a verified artifact; a verified artifact is not a signed release.

## 1. Canonical pipeline

1. Discover project markers, manifests and installed toolchains without executing project code.
2. Validate the versioned project manifest and its strict field set, unique IDs, argv, outputs, timeouts and dependency references.
3. Build a deterministic dependency-first plan; detect cycles, duplicate/missing/self edges and unstable targets.
4. Review exact argument arrays, working directory, output directory, timeout and effects.
5. Execute only after explicit confirmation using direct argv, bounded environment/output/time and exclusive output lock.
6. Remove stale declared outputs before execution; verify fresh artifact paths, sizes and SHA-256.
7. Write an atomic revision-bound run receipt; independently verify receipt and artifact bytes.
8. Create a portable archive with safe path rules, exclusions, file inventory, hashes and optional reproducible timestamps.
9. Hand receipt and artifacts to SAM for PR/review/merge workflow; never merge or publish implicitly.

## 2. Product architecture

| Component | Authority | Non-goal / gate |
|---|---|---|
| Project discovery | CMake, Cargo, .NET, Go, Python, Node, Java and Make markers; tool inventory | Discovery is read-only and may report unknown toolchains |
| Manifest | builder-upt.project.v1, bounded targets/steps/argv/paths/timeouts | Well-formed manifest is not proof a build can run |
| Planner | Stable heap-prioritized Kahn topological sort O((V+E) log V), plan SHA-256 | Planner never launches commands or mutates source |
| Executor | Explicit confirmation, direct argv, allowlisted environment, timeout/output limits, process-tree termination, exclusive lock | Not a sandbox; host filesystem permissions remain available to the child |
| Receipt | Run ID, plan fingerprint, outcomes, artifact hashes and checksum | Hash is not publisher signature or attestation |
| Packager | Bounded safe ZIP, exclusions, hashes, manifest, verification and atomic replacement | Does not sign or publish automatically |
| Desktop/CLI | Shared native service core for inspect/plan/review/build/verify/package | GUI state must not fork business logic |

### Safety invariants

- No shell-string construction; command arguments remain arrays.
- Shell launchers are blocked by default; no ambient environment inheritance.
- Explicit human approval is required for local execution.
- Paths are canonical relative paths; reject traversal, symlink escape, reserved paths and collisions.
- Time, output, target counts, graph size, file count, archive size and compression ratios are bounded.
- Build commands are not sandboxed. Use a disposable least-privileged worker for untrusted projects.
- Receipts and checksums detect inconsistency/corruption but do not authenticate the actor.
- Deployment, publication, signing, firmware and destructive operations remain separate protected actions.

## 3. Delivery roadmap P0–P7

**P0 Discovery:** manifests, languages, toolchains, cache paths and platform profiles. Gate: deterministic inventory and explicit unknown state.

**P1 Manifest and DAG:** strict JSON, duplicate-key rejection, size/type/range/path limits, dependency validation, stable topological order, cycle rejection and immutable plan fingerprint. Gate: property/negative fixtures.

**P2 Authorization:** review every command and output, safe workspace, path allowlist, explicit approval and adapter capability. Gate: no command on inspect/plan; denied side effects.

**P3 Build/test execution:** direct argv, timeouts, bounded streaming output, cancellation, per-output lock, stale-output clearing and idempotent retries. Gate: timeout/process tree/lock/stale artifact regressions.

**P4 Artifact qualification:** path/symlink checks, expected output presence, size and SHA-256, receipt integrity and independent verification. Gate: tamper, missing output, mismatch and traversal fixtures.

**P5 Portable package:** safe ZIP paths, duplicate/case collision checks, special-entry rejection, secret/VCS/cache exclusions, reproducible timestamps and package reopen verification. Gate: package byte/hash inventory matches manifest.

**P6 Workbench experience:** project-first workspace; pipeline strip Inspect→Plan→Review→Build→Verify→Package; step graph; bounded console; artifact inspector; safety summary; failure receipt and safe retry. Gate: actual Tk/CLI workflow smoke tests.

**P7 Release qualification:** Linux/Windows Python matrix, clean-machine GUI/CLI smoke, build recipe tests across CMake/Cargo/.NET/Go/Python/Node/Java, license/dependency/secret review, reproducibility and optional signed attestation. Gate: exact candidate revision and release approvals.

## 4. Existing 1.1.0 quality baseline and closure

Current quality work includes duplicate JSON key/NaN rejection; manifest bounds; path and symlink rejection; stable DAG planning; exclusive output lock; environment allowlist; preflight of commands and outputs; stale-output deletion; streaming logs; process tree termination; receipt verification; reproducible ZIP; recursive checksum inventory; and CLI verification entry points.

Closure still requires the full Linux/Windows Python 3.11/3.12/3.13 matrix on the exact PR head, clean desktop GUI smoke, toolchain-specific environment checks, isolated untrusted worker policy, and two-host source/build reproducibility before broad reproducible-build claims.

## 5. Specialized integration tracks

### HYR C17 + Zig
Build the HYR static C17 runtime with CMake/CTest; optional Zig 0.17.1 conformance is pinned and separately reported. If explicitly enabled but absent, fail rather than silently skip. Reaper contract tests run only in Reaper's environment and are not bundled into HYR.

### Portfolio adoption
Maintain one bounded work order and receipts for every repository. A reviewed plan does not authorize SAM effects. Reaper step executor is policy/envelope logic; Builder-UPT performs local build/test/artifact tasks; SAM performs GitHub issue/PR/remote reconciliation.

## 6. Candidate verification commands

    python -m compileall -q builder_upt desktop packaging
    python -m pytest
    builder-upt doctor
    builder-upt inspect PROJECT
    builder-upt plan PROJECT
    builder-upt build PROJECT --yes

Run commands against the actual CLI entrypoints and only after explicit authorization. The exact release checklist remains subordinate and must be reconciled against available platforms.

## 7. Integrated source register

- docs/ARCHITECTURE.md — product scope, layers, security and execution lifecycle.
- docs/MANIFEST_AND_BUILD_GRAPH_V1.md — strict manifest and DAG semantics.
- docs/BUILD_WORKBENCH_EXPERIENCE_V1.md — desktop/CLI workflow and microcopy.
- docs/QUALITY_AUDIT.md — 1.1.0 fixes, regression coverage and known trust boundaries.
- docs/RELEASE_CHECKLIST.md — tag, native CI, clean-machine and publish gates.
- docs/HYR_RUNTIME_V2_BUILD_PLAN.md — C17 runtime target matrix and Reaper contract separation.
- docs/HYR_ZIG_TOOLCHAIN_EXECUTION_PLAN_V1.md — Zig 0.17.1 and CTest conformance path.
- README.md, builder-upt.project.v1, schema and tests — usage, manifest and executable contracts.
- docs/PORTFOLIO_ROADMAP_2027.md — former summary, now a compatibility index.

## 8. Maintenance

Keep one canonical manifest schema and one planner/executor path. Every planned item has stable ID, owner, predecessor, acceptance command and evidence. Only mark verified from exact SHA, tool versions, command, exit code, logs and artifact digest. Preserve old documents as references, not rival master plans.

## 11. Complete legacy planning-source inventory

The following source paths were present in this repository tree when this master was rebuilt. Their requirements, architecture decisions, lists and acceptance constraints are consolidated in the master sections above. They remain available as detailed source/history; their original maturity words are not implementation evidence. If a source changes, update this inventory and the relevant master requirement together.

- docs/ARCHITECTURE.md
- docs/HYR_EDITOR_BUILD_RELEASE_PLAN_V1.json
- docs/HYR_RUNTIME_V2_BUILD_PLAN.md
- docs/HYR_ZIG_TOOLCHAIN_EXECUTION_PLAN_V1.md
- docs/QUALITY_AUDIT.md
- docs/REAPER_FIRST_ARCHITECTURE_V1.md
- docs/RELEASE_CHECKLIST.md
- docs/RELEASE_TRUST.md
- docs/RELEASE_TRUST_2.md
- docs/VISUAL_HELP_ATLAS.md
- docs/design-system/ivan-vhs-project-profile.v1.json
- docs/engineering/CHANGE_PLAN_IMPLEMENTATION_V1.md
