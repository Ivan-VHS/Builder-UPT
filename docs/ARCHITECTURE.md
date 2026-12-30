# Builder-UPT architecture

## Product boundary

Builder-UPT is a local build orchestration and packaging workbench. It does not compile source code itself; it detects project types, validates a declarative plan, invokes explicitly declared local toolchains, collects evidence, verifies declared output files by path and SHA-256, and packages approved outputs. It does not sandbox the invoked compiler or build system.

## Main layers

1. **Project discovery** — identifies CMake, Cargo, .NET, Go, Python, Node, Java, and Make markers and inventories local tools.
2. **Manifest contract** — `builder-upt.json` is the source of truth for project identity, version, targets, maturity, steps, argv, dependencies, timeouts, and expected artifacts.
3. **Planner** — stable topological ordering, duplicate/missing edge rejection, cycle detection, and a plan-only result. It preserves the original Reaper planner's separation between planning and execution.
4. **Execution broker** — local only; direct argv, no shell by default, explicit `--yes`/GUI confirmation, cleaned environment, bounded command sizes, per-step timeouts, live output streaming, and success/failure receipts.
5. **Output and packaging** — stable per-project cache paths avoid collisions. Common tool caches are redirected outside the source tree where toolchains support it. ZIP packaging excludes VCS, caches, credentials, private keys and environment files; it verifies archive integrity before replacing the destination.
6. **Desktop workbench** — native Tk GUI: source overview, target selection, toolchain matrix, manifest initialization, release control and execution console. No HTML/CSS frontend.

## Manifest path tokens

- `{project}` expands to the resolved source project root.
- `{output}` expands to the per-project external build cache.

No environment variables, shell expressions, or arbitrary interpolation syntax are evaluated by Builder-UPT. Build systems may still write generated files to their own default project-relative paths; use an adapter-specific output option when required.

## Build graph

Each target declares steps:

```json
{
  "step_id": "compile",
  "dependencies": ["configure"],
  "toolchain": "cmake",
  "argv": ["cmake", "--build", "{output}", "--config", "Release"],
  "timeout_seconds": 3600,
  "expected_artifacts": ["app.exe"]
}
```

The planner never launches processes. Execution is a distinct stage requiring explicit confirmation. After execution, every declared expected artifact is checked against the output root and hashed. The receipt records command status, exit codes, elapsed time, bounded output tails, artifact size and digest. Failed executions also write receipts.

## Cache isolation

The default cache key combines a sanitized project directory name with a short hash of the resolved absolute path, preventing collisions between two `app/` folders. CMake configure output uses `{output}`; Cargo, Python, Go, npm, pip, NuGet and Maven caches are redirected through their supported environment variables where practical. This is not a sandbox: custom build scripts may still change their project tree.

## Error codes

- `BUILDER-E001` duplicate step identifiers
- `BUILDER-E002` dependency cycle / unresolved edge
- `BUILDER-E003` missing project ID
- `BUILDER-E004` missing target ID
- `BUILDER-E005` empty build graph
- `BUILDER-E006` unresolved dependency
- `BUILDER-E010` project discovery/access
- `BUILDER-E020` manifest validation
- `BUILDER-E030` planning
- `BUILDER-E040` execution
- `BUILDER-E050` safety policy
- `BUILDER-E060` packaging

## Security posture

Execution is opt-in and local. There is no network command, privilege escalation, shell pipeline, automatic system-wide installation, automatic code signing or automatic publication. An invoked compiler/build system may run arbitrary project-defined code as the current user. Use a least-privileged account or disposable isolated worker for untrusted source. Release signing and publishing credentials must be configured outside manifests and source control.


## Implementation map and verification evidence

**Document status:** architecture reference for the local build orchestrator. Discovery, planning, approval, command execution, artifact verification and packaging are separate stages with separate failure states.

| Concern | Implementation | Test or validation source |
|---|---|---|
| Manifest parsing and validation | [builder_upt/manifest.py](../builder_upt/manifest.py) | [tests/test_manifest.py](../tests/test_manifest.py) |
| Dependency graph and deterministic plan | [builder_upt/planner.py](../builder_upt/planner.py) | [tests/test_planner.py](../tests/test_planner.py) |
| Approved command execution and safety checks | [builder_upt/executor.py](../builder_upt/executor.py), [builder_upt/safety.py](../builder_upt/safety.py) | [tests/test_executor.py](../tests/test_executor.py) |
| Execution receipts | [builder_upt/receipts.py](../builder_upt/receipts.py) | [tests/test_receipts.py](../tests/test_receipts.py) |
| Artifact verification and archive creation | [builder_upt/packaging.py](../builder_upt/packaging.py) | [tests/test_packaging.py](../tests/test_packaging.py) |
| Package and command entry points | [pyproject.toml](../pyproject.toml), [builder_upt/cli.py](../builder_upt/cli.py) | [tests/test_cli.py](../tests/test_cli.py), [tests/test_app_entrypoint.py](../tests/test_app_entrypoint.py) |

The listed paths were confirmed in the repository tree on 2026-12-30. This editorial change did not run the test suite. A linked test identifies a verification target; it must not be described as passing without a result for the exact commit and environment.

## Build lifecycle and error handling

```mermaid
flowchart TD
    A[Inspect project] --> B[Detect installed toolchains]
    B --> C[Parse and validate manifest]
    C -->|invalid| X[Report stable error code]
    C -->|valid| D[Build dependency graph]
    D -->|missing edge or cycle| X
    D --> E[Produce deterministic plan]
    E --> F[Review and explicitly approve]
    F -->|not approved| P[Stop without command execution]
    F -->|approved| G[Execute command with bounded capture]
    G --> H[Write execution receipt]
    H --> I[Verify declared outputs and SHA-256]
    I -->|valid| J[Create portable package]
    I -->|missing or mismatched artifact| X
```

### Error and boundary cases

| Condition | Expected behavior |
|---|---|
| Duplicate step IDs (BUILDER-E001) | Reject the manifest; do not pick one definition arbitrarily. |
| Missing dependency or cycle (BUILDER-E002, BUILDER-E006) | Reject the invalid graph and identify the unresolved edge or cycle. |
| Missing project/target identity (BUILDER-E003, BUILDER-E004) | Reject before planning or execution. |
| Empty build graph (BUILDER-E005) | Do not start an empty build as a successful operation. |
| Project discovery/access error (BUILDER-E010) | Report the inaccessible path or unsupported project shape. |
| Manifest validation error (BUILDER-E020) | Identify the invalid field and preserve the manifest path context. |
| Planning error (BUILDER-E030) | Do not execute a partial or ambiguous plan. |
| Execution error (BUILDER-E040) | Record exit status, bounded output and elapsed time in a failure receipt. |
| Safety policy rejection (BUILDER-E050) | Stop before launching the blocked command. |
| Packaging error (BUILDER-E060) | Do not label an incomplete archive as a verified release. |

### Security and dependency limits

- **Approval is required:** parsing a manifest or creating a plan does not execute commands. A build starts only after the documented explicit approval step.
- **Not a sandbox:** invoked compilers and project build scripts run with the current user's operating-system permissions and may execute project-defined code. Use a low-privilege account or disposable isolated worker for untrusted projects.
- **Cache isolation is not isolation:** separate cache directories reduce collisions; they do not prevent a build script from reading or changing other files accessible to the process.
- **Toolchain availability:** project-type detection does not prove that the corresponding compiler, SDK, package manager or network dependency is installed.
- **Artifact integrity:** SHA-256 verifies that the packaged file matches the recorded digest; it does not establish that the artifact is safe, trustworthy or reproducibly built.
- **No implicit release authority:** build, package, signing and publication are distinct operations. Do not infer network access, code signing or publication from a successful local build.

When changing the manifest, planner or executor contracts, update focused tests and keep failure receipts as part of the observable behavior. A successful plan is not a successful build; a successful build is not yet a verified package.
