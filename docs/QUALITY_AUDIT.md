# Quality audit — Builder-UPT 1.1.0

## Findings corrected

- Build target selection was ambiguous in the desktop workbench; the selected target is now explicit and shown in the validated plan.
- The preview and executor now share the `{project}` and `{output}` substitutions, avoiding a plan that looked valid but used the wrong output path.
- Cache paths are derived from the canonical project location, so two folders with the same basename no longer share a build directory.
- Common language/package-manager caches are redirected into the per-project cache when the relevant tool supports it. The source tree is not selected as the default output destination.
- Command output is streamed with a bounded tail; timeout handling terminates the process tree and preserves a failure receipt.
- Manifest validation rejects malformed IDs, duplicate targets/steps, unresolved dependencies, invalid timeouts, overlong commands, and absolute/traversal artifact paths including Windows paths on non-Windows hosts.
- Artifact checks resolve symlinks and reject paths that escape the output root.
- Portable packaging rejects an archive destination inside the source tree, prunes excluded directories before traversal, skips symlinks, verifies the temporary ZIP, then atomically replaces the destination.
- The GUI no longer starts with a width that clips the release panel at 1280 px. Long operations use background workers, bounded log handling and guarded close/action states.
- The Windows release recipe now validates its inputs and creates GUI/CLI EXEs before optionally invoking Inno Setup. The release workflow builds Windows, Linux and macOS artifacts on native runners and creates a draft release.
- CI and CodeQL now explicitly check out the pull-request head SHA rather than relying on a generated merge ref that may not be fetchable in the current repository runner context.

## Follow-up corrections — 2026-12-30

- `run_plan` now acquires an exclusive per-output-cache lock before executing; concurrent entry points cannot interleave build artifacts or replace each other's receipts. A direct concurrency regression test covers this contract.
- The portable ZIP writer normalizes archive timestamps and writes a stable ordered manifest, removing wall-clock creation metadata so identical payloads can be reproduced in the same runtime/compression environment.
- ZIP verification checks exact path membership, file sizes and per-file SHA-256. Recursive checksum generation and verification reject changed files and inventory drift.
- The process-tree cleanup regression tests now call the current `_run_streaming` interface instead of an obsolete `_run_step` symbol.
- The missing `hashlib` import and missing `verify_checksums` implementation have been corrected.

## Validation evidence

See [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for the current host, test count, package smoke tests, CMake integration evidence and platform limitations.

## Remaining release gates

- Windows EXE, Inno Setup installer and their runtime checks must pass on the Windows runner.
- macOS app launch and Linux standalone binary smoke tests must pass on their native runners.
- Signing, notarization, ARM64, Cargo/Rust and system package formats remain unverified until dedicated credentials/hosts/toolchains are available.
- Review the generated package contents for application-specific secrets or private data before distribution; the generic packager cannot infer every project's private-file convention.
