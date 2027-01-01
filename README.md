<!-- Builder-UPT README · English · top-tier repository identity v1 -->
<div align="center">
<img src="config/BUILDER_UPT_PIPELINE.svg" alt="Builder-UPT build and release pipeline" width="100%" />
<img src="docs/screenshots/Builder-UPT-1.1.0-GUI.png" alt="Builder-UPT 1.1.0 desktop workbench" width="100%" />

# Builder-UPT 1.1.0 — Local Build & Release Orchestrator

**Discover toolchains. Plan reproducible builds. Verify artifacts. Package portable releases.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Version-1.1.0-171717?style=for-the-badge" alt="Version 1.1.0" />
<img src="https://img.shields.io/badge/Runtime-Reaper%20%28.rpr%29-d4af37?style=for-the-badge" alt="Reaper source runtime" />
<img src="https://img.shields.io/badge/Interface-Desktop%20%2B%20CLI-171717?style=for-the-badge" alt="Desktop and CLI" />
</div>

## Overview

Builder-UPT is a local build and release workbench. Its desktop interface and CLI use the same discovery, planning, safety, execution, receipt and packaging modules. A project manifest defines the build path; each stage can be reviewed, bounded and verified.

## Orchestration capabilities

- Project discovery for CMake, Cargo, .NET, Go, Python, Node, Java and Make projects.
- Toolchain inventory for build tools available on the local machine.
- Declarative plans that validate targets, dependencies, duplicate IDs, missing steps and dependency cycles.
- Reviewed execution with explicit build intent, argument arrays, shell-launcher blocking by default and per-step timeouts.
- Execution receipts with bounded output and success/failure records for every step.
- Artifact verification with expected-file checks and SHA-256 evidence, including path-traversal and symlink-escape guards.
- Portable ZIP packaging with file inventories and hashes; secret/private-key exclusion and archive verification.
- One shared behavior core for the desktop workbench and CLI.

## Build and release workflow

```text
Inspect project → initialize or review manifest → resolve toolchains → validate plan → review execution steps → run within limits → verify artifacts → package and verify archive.
```

## Quick start

Reaper CLI/runtime is required for `.rpr` modules. A supported native desktop host is required for the workbench UI. The compiler or build system needed by the target project must be available. CMake 3.16+ and a C++ compiler are needed only for the included integration example. No mandatory third-party runtime dependencies are required.

```bash
reaper builder_upt/__main__.rpr
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
builder-upt build ./path/to/project --yes
```

## Package and diagnose

Package a publishable folder and run diagnostics:

```bash
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
reaper tests/application_core.rpr
```

## Safety model

A reviewed plan is not a guarantee that an arbitrary third-party build is safe. Run builds only in workspaces and environments you trust. Commands are launched as argument arrays, shell launchers are blocked by default, steps use configured timeouts and bounded output, artifact paths are checked, and ZIP packaging excludes secret/private-key material.

## Architecture ownership

Reaper owns build graphs, planning, safety decisions, execution receipts and artifact policy. A native process adapter may launch approved toolchains only through bounded argument arrays. Desktop and CLI surfaces share the same behavior modules.

## Documentation

- [Architecture and implementation notes](docs/)
- [Project manifest example](config/builder-upt.json)
- [Manifest schema](config/schemas/builder-upt.project.v1.schema.json)
- [Security](docs/SECURITY.md)
- [Contributing](docs/CONTRIBUTING.md)
- [License](LICENSE)

## Verification

The CLI and desktop workbench share the same discovery, planning, safety and execution modules. Run the diagnostics command above after packaging to inspect the local toolchain and environment.

## Contributing and license

Contributions should preserve bounded execution, explicit build intent and artifact-verification rules. See [CONTRIBUTING.md](docs/CONTRIBUTING.md), [SECURITY.md](docs/SECURITY.md) and [LICENSE](LICENSE).

---

<sub>Maintained by [Ivan-VHS](https://github.com/Ivan-VHS). A reviewed build plan is not a security guarantee for arbitrary third-party build scripts.</sub>
