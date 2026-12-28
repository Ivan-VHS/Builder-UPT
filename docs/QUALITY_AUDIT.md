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

## Validation evidence

See [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for the current host, test count, package smoke tests, CMake integration evidence and platform limitations.

## Remaining release gates

- Windows EXE, Inno Setup installer and their runtime checks must pass on the Windows runner.
- macOS app launch and Linux standalone binary smoke tests must pass on their native runners.
- Signing, notarization, ARM64, Cargo/Rust and system package formats remain unverified until dedicated credentials/hosts/toolchains are available.
- Review the generated package contents for application-specific secrets or private data before distribution; the generic packager cannot infer every project's private-file convention.
