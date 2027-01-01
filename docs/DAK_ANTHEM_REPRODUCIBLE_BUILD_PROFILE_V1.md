# DAK Anthem — Reproducible Build Profile v1

**Owner:** Builder-UPT owns local toolchain discovery, reviewed build plans, bounded execution and artifact packaging. DAK owns kernel, OS images and exact device profiles. Reaper owns build-plan semantics and policy validation.

## Build target dimensions

Every build plan identifies an exact source commit, CPU architecture, device class, toolchain versions, build configuration, outputs and verification commands. Architecture and device class are independent dimensions. An ARM64 compile is not evidence that every ARM64 device is supported.

## Required pipeline

1. Inspect repository state and source revision.
2. Discover the compiler, assembler, linker, SDK and packaging tools actually available.
3. Resolve the explicit target architecture and mobile device class.
4. Validate the profile state. A missing or test-only profile permits planning/compile experiments only; it does not permit an installable claim.
5. Generate a reviewed plan containing exact executables and argument arrays, working directories, environment allowlist, timeouts and expected outputs.
6. Execute only after review and within resource/time limits.
7. Hash outputs, capture toolchain provenance, collect test receipts and package an immutable artifact manifest.
8. Reject missing or unexpected outputs.

## Safety boundary

Builder-UPT must not unlock bootloaders, flash a phone, write protected partitions, change modem firmware or execute vendor scripts implicitly. These actions are outside the build/release orchestrator. A build artifact is not a supported device image until DAK's exact hardware profile and SAM's release evidence gate both pass.

## Output

The output is a reproducible build receipt and immutable package, with source commit, architecture, device class, tool versions, hashes, test results and explicit qualified/unqualified status.
