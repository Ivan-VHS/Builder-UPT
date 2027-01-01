# Builder-UPT architecture

## Product boundary

Builder-UPT is a local build orchestration and release-packaging workbench. It discovers projects and installed toolchains, validates declarative build manifests, creates deterministic plans, executes explicitly approved local commands, records evidence and verifies portable artifacts.

Builder-UPT does **not** compile source code itself and does **not** sandbox an invoked compiler or project build script. A build command can execute arbitrary project-defined code with the current user's operating-system permissions. Use least privilege or a disposable isolated worker for untrusted projects.

## Main layers

1. **Project discovery** — identifies common CMake, Cargo, .NET, Go, Python, Node, Java and Make projects and inventories local tools.
2. **Manifest contract** — strict `builder-upt.project.v1` JSON with bounded file size, unique JSON keys, canonical identifiers, bounded targets/steps/argv, explicit dependencies, bounded timeouts and canonical relative artifact paths.
3. **Planner** — stable heap-prioritized Kahn topological sort in O((V+E) log V), duplicate/missing/self-edge rejection, cycle detection and immutable plan data with a canonical SHA-256 plan fingerprint. It never launches commands.
4. **Execution broker** — local direct-argv execution, shell launchers blocked by default, explicit confirmation, an allowlisted child environment, per-output exclusive lock, bounded streaming logs, per-step timeout and process-tree termination.
5. **Artifact evidence** — declared output paths are cleared before their producing step, validated against traversal/symlink escape, checked for presence and SHA-256 hashed. Old outputs cannot satisfy a new build.
6. **Receipts** — a run UUID, plan fingerprint, step outcomes, artifact hashes and a self-checksum are atomically written. A receipt checksum detects accidental changes; it is not a digital signature or proof of who created the receipt.
7. **Packaging** — bounded portable ZIP creation, secret/VCS/cache exclusions, safe relative paths, duplicate/case-collision and special-entry checks, per-file hashes, total size/entry/ratio limits and full verification before atomic replacement. Optional reproducible mode normalizes timestamps.
8. **Independent verification** — verify a receipt and its real artifact bytes, a portable ZIP's declared inventory, or the exact recursive checksum tree.
9. **Desktop workbench** — the native Tk GUI and CLI share the same discovery, manifest, planner, execution, receipt and packaging services.

## Manifest path tokens

- `{project}` expands to the resolved source project root.
- `{output}` expands to the per-project external build cache.

No shell expressions, arbitrary environment interpolation or command-string parsing occurs in Builder-UPT. Arguments remain a vector. Toolchains may still write generated files into the source tree unless their own output options are configured.

## Build graph and plan fingerprint

Each target declares step IDs, dependencies, toolchain labels, argv, timeout and expected outputs. The planner preserves manifest order as the tie-breaker among independent steps.

The plan fingerprint is SHA-256 over canonical JSON containing the plan schema, project/target identity, ordered steps, argv, dependencies, expected outputs, timeouts and plan-only state. Any change to a command or declared output produces a different fingerprint.

The fingerprint binds a receipt to the plan that was submitted. It does not prove that the project source tree was unchanged during execution; source-tree hashing and hermetic-build verification are separate release gates.

## Execution lifecycle

    manifest
       |
       v
    strict validation
       |
       v
    stable dependency plan + plan_sha256
       |
       v
    human review / explicit confirmation
       |
       v
    validate all commands and output declarations
       |
       v
    exclusive output lock
       |
       v
    clear stale outputs for each producing step
       |
       v
    run direct argv with bounded environment, timeout and logs
       |
       v
    verify fresh artifact bytes + SHA-256
       |
       v
    atomic checksummed receipt
       |
       v
    independent verify command
       |
       v
    portable ZIP + manifest + SHA256SUMS

A lock collision denies the second build rather than interleaving two runs into one output directory. Failed executions retain a failure receipt with the steps completed before failure.

## Child-process environment

The executor does not pass through the full ambient environment by default. It copies a small host/toolchain allowlist (PATH, OS runtime paths, selected compiler/SDK variables), removes common language injection settings, redirects common package/build caches to the per-project cache and disables interactive Git credential prompts. Common secret-bearing environment variables such as GitHub tokens, cloud credentials and registry tokens are not inherited by default.

This is environment filtering, not credential isolation or a security sandbox. The child still runs with the invoking user's filesystem permissions. Because HOME/profile paths remain available for toolchain compatibility, a build script may still read credential files under the user's home directory; repository-local Git configuration may also remain relevant. Use a disposable least-privileged worker for untrusted projects. Toolchains sometimes require additional non-secret environment variables; those should be explicitly reviewed and added rather than passing the entire user environment through.

## Artifact and receipt trust

Declared artifacts must use canonical relative paths. Absolute paths, traversal, Windows drive paths, control characters, symlink traversal, reserved receipt/lock paths, case-collisions and overlapping file/directory prefixes are rejected.

Before the producing step runs, any prior file at a declared output is removed. After the command exits successfully, the file must exist and its actual size and SHA-256 are recorded.

The receipt includes:
- `run_id` — unique build-run UUID;
- `plan_sha256` — fingerprint of the submitted plan;
- ordered step statuses, exit codes, elapsed times and bounded/redacted output tails;
- per-artifact relative path, producing step, size and SHA-256;
- `receipt_sha256` — checksum of the canonical receipt payload.

Use `builder-upt verify --receipt PATH` to validate the receipt structure, its checksum and the bytes of each referenced artifact. The checksum is not signed; authenticity across trust boundaries requires a separate signing/attestation system.

## Portable packaging and checksums

The ZIP manifest lists every packaged relative path, byte size and SHA-256. The verifier checks:
- entry count, path safety, duplicate and case-colliding names;
- ZIP entry type and encryption flags;
- per-file size, total expanded size, compression ratio and manifest size;
- exact equality between manifest inventory and ZIP membership;
- every extracted stream's size and SHA-256 without writing entries to disk.

`builder-upt package SOURCE --output DIR --reproducible` produces byte-identical archives for identical input bytes and package metadata. `builder-upt verify --package FILE` verifies the embedded manifest. `builder-upt verify --checksums DIR` verifies `SHA256SUMS.txt` against the exact recursive file inventory in the directory.

The generic filter excludes common credential/private-key formats and caches, but cannot infer every application's proprietary or sensitive files. Review package contents before distribution.

## Runtime cache isolation

The default cache key combines a sanitized project directory name with a hash of its resolved absolute path, preventing collisions between two `app/` directories. Each target receives its own `target-{target_id}` output/cache directory below that project root, so Linux and Windows target outputs do not overwrite each other. An explicitly shared custom output remains serialized by the output lock. CMake receives `{output}`; Cargo, Python, Go, npm, pip, NuGet and Maven caches are redirected where supported. Cache redirection does not stop custom scripts from mutating the checkout.

## Stable error families

- `BUILDER-E001` duplicate step identifiers
- `BUILDER-E002` dependency cycle
- `BUILDER-E003` missing or invalid project ID
- `BUILDER-E004` missing or invalid target ID
- `BUILDER-E005` empty build graph
- `BUILDER-E006` unresolved dependency
- `BUILDER-E007` malformed step/graph input
- `BUILDER-E010` project discovery/access
- `BUILDER-E020` manifest validation
- `BUILDER-E030` planning
- `BUILDER-E040` execution and receipt verification
- `BUILDER-E050` safety policy
- `BUILDER-E060` packaging and archive verification

## Security posture and non-goals

Execution is opt-in and local. There is no privilege escalation, system-wide installer, automatic signing or automatic publication in the core executor. A build is not hermetic merely because its argv and output paths are validated.

The current receipt hash is an integrity checksum, not a signature. The package manifest hashes content but does not authenticate a publisher. No remote build agent, sandbox/container isolation, reproducible dual-host source build, SBOM/provenance attestation, Authenticode signing, notarization or release auto-publication is claimed by this architecture until those systems have their own implementation and verification evidence.
