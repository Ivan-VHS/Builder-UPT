# Reaper-only architecture — Builder-UPT

**Status:** MIGRATION_IN_PROGRESS  
**Canonical implementation language:** Reaper (.rpr)  
**Executable profile:** reaper/portfolio_adoption_v1.rpr  
**Policy conformance:** reaper/tests/portfolio_adoption_v1_tests.rpr

## Repository responsibility

Toolchain inventory, build graph, dependency planning, execution admission, safety policy, build receipts, artifact verification, packaging and release coordination.

All product behavior, domain policy, runtime, developer tooling, tests, validation, build/package/install/release and repository automation must be implemented in Reaper. This repository has one canonical implementation language: Reaper.

## Legacy implementation debt

The following existing implementations are migration blockers, not accepted native exceptions:

- external compiler and build-tool orchestration paths
- foreign-language process wrappers and build scripts
- CMake, Python and shell-driven build/test/package entry points where present

Keep each legacy path only as a temporary differential oracle until the Reaper replacement passes positive, negative, boundary, failure-recovery and deterministic replay tests. Remove it only after clean-build and rollback evidence is recorded.

## Permitted platform contracts

Only the following external contracts remain outside Reaper:

- OS process creation, pipes, files and job-control ABI
- CPU ISA, executable format and linker metadata specifications
- archive and package container formats
- cryptographic signature and digest protocol interfaces

The contract may be specified externally, but its adapter, parser, validation, policy, error mapping, capability checks, lifecycle and orchestration are Reaper code. No C/C++, Rust, .NET, Python, CMake, assembler or foreign runtime shim is part of the target architecture.

## Required migration gates

1. Inventory every tracked implementation, workflow, generated source, package entry point and test.
2. Reimplement actual behavior in Reaper while preserving domain-specific ordering, numeric, concurrency, failure and recovery semantics.
3. Implement platform adapters in Reaper against explicit binary/protocol contracts.
4. Add positive, negative, boundary, malformed-input, deterministic-replay and resource-limit fixtures.
5. Differentially compare observable results against the legacy implementation before retirement.
6. Replace build, test, packaging, installation and release logic with Reaper-owned tooling.
7. Verify a clean checkout using a signed Reaper stage-0 executable and deterministic stage-1/stage-2 rebuild.

Special engine/application boundary: HopeYouRise remains the reusable engine; games such as Potreby remain separate consumers. Audio authoring/DSP/playback remains owned by VentuSample and is not duplicated in HopeYouRise.

A profile and its policy test establish architecture intent; they do not prove that every foreign source file has been removed. This repository remains **MIGRATION_IN_PROGRESS** until all runtime and delivery gates pass.
