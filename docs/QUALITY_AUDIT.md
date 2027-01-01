# Quality audit — Builder-UPT 1.1.0

## Scope

This report records implementation changes made against the current 1.1.0 codebase. It distinguishes implemented mechanisms from verification that must still be supplied by CI or a release host. It is not a security certification.

## Defects addressed in this engineering pass

- Manifest parsing now rejects duplicate JSON keys, NaN/Infinity, symlinked manifest files and manifests above the configured byte limit.
- Manifest values are bounded: target/step/argument/output counts, identifier lengths, text lengths, command bytes and timeouts.
- Artifact declarations reject absolute/traversal/Windows-drive/control-character/reserved paths, duplicates and file/directory prefix collisions.
- Planning uses stable heap-prioritized Kahn ordering in O((V+E) log V) rather than repeatedly scanning every pending node; it emits a canonical SHA-256 fingerprint.
- The self-build manifest and expected wheel path are aligned with the package version 1.1.0.
- Build execution uses the output file lock that had previously been imported but unused.
- Build children receive a small host/toolchain environment allowlist instead of the full ambient user environment. Common secret-bearing environment variables and arbitrary language injection variables are not inherited by default. This is not filesystem isolation: HOME/profile directories and repository-local configuration can still expose credential files to a child running as the current user.
- All planned commands and output paths are validated before the first process is launched.
- Prior declared outputs are cleared before their producing step. A successful command can no longer cause a previous run's stale file to be accepted as a fresh artifact.
- Output paths reject symlinks in existing path segments; output roots and lock files reject symlink substitution.
- Build plans carry a deterministic fingerprint; receipts add a unique run ID and receipt SHA-256.
- Receipt verification independently checks receipt structure/checksum and the actual size/hash of each artifact.
- Process output is streamed through a bounded queue and bounded tail. A failing UI/log callback does not abandon the child process; timeout handling terminates the process group/tree.
- Package creation hashes the bytes while streaming them into the ZIP, rejects unsafe/colliding/special entries and applies file-count/size/ratio limits.
- The temporary ZIP is fully re-opened and verified before atomic replacement.
- Recursive `SHA256SUMS.txt` writing and verification are implemented; exact directory inventory and file contents are checked.
- A reproducible packaging mode normalizes ZIP timestamps and file permissions and omits the creation-time field. Default project output caches are isolated per target.
- The stale process-tree test was moved from the removed `_run_step` API to the current streaming executor.
- The CLI now exposes independent verification entry points for build receipts, portable ZIP archives and checksum trees.

## Regression coverage added

- Duplicate JSON keys, non-standard JSON constants and manifest byte/count/path bounds.
- Stable topological order, large DAGs and plan fingerprint behavior.
- Environment secret exclusion, symlink path rejection and reserved artifact paths.
- Stale artifact removal, lock contention, receipt checksum verification, artifact tampering, invalid plans before output creation and logger failure handling.
- Recursive checksum trees, ZIP reproducibility, unsafe/case-colliding ZIP names and package count limits.
- Process-tree termination tests use the current `_run_streaming` interface.

## Trust boundary

A receipt SHA-256 is a corruption check, not a signature. It does not authenticate the writer and is not an attestation. The builder invokes arbitrary project build commands as the current user; it is not an OS sandbox. The portable package manifest hashes files but does not establish publisher identity. Release signing, sandbox workers and provenance require separate reviewed implementations.

## Follow-up corrections — 2026-12-30

- `run_plan` now acquires an exclusive per-output-cache lock before executing; concurrent entry points cannot interleave build artifacts or replace each other's receipts. A direct concurrency regression test covers this contract.
- The portable ZIP writer normalizes archive timestamps and writes a stable ordered manifest, removing wall-clock creation metadata so identical payloads can be reproduced in the same runtime/compression environment.
- ZIP verification checks exact path membership, file sizes and per-file SHA-256. Recursive checksum generation and verification reject changed files and inventory drift.
- The process-tree cleanup regression tests now call the current `_run_streaming` interface instead of an obsolete `_run_step` symbol.
- The missing `hashlib` import and missing `verify_checksums` implementation have been corrected.

## Validation evidence

The code changes and regression tests are committed on the Builder-UPT feature branch and are being submitted through the active pull request. Local execution of the repository test suite is not available in this remote editing session. CI results for the exact PR head are the authoritative evidence for Python-version and Windows/Linux compatibility.

## Remaining release gates

- All Linux and Windows Python 3.11/3.12/3.13 matrix jobs must finish green for the final PR head.
- Verify GUI smoke tests on a clean desktop host.
- Validate toolchain-specific environment requirements on real CMake, Cargo, .NET, Go, Python, Node and Java projects.
- Use disposable least-privileged workers for untrusted projects; output validation is not a sandbox.
- Add signed receipt/attestation and publisher identity only when key custody and a trust-root contract are designed and tested.
- Verify source reproducibility on two isolated hosts before claiming reproducible builds; the current `--reproducible` flag applies to ZIP packaging of identical file bytes and metadata only.
