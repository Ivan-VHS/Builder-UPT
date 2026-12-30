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
