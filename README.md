<!-- Builder-UPT README · English · top-tier repository identity v1 -->
<!-- Builder-UPT / editorial README identity 2027 -->
<div align="center">
<img src="docs/brand/readme-cover-2027.svg" alt="Builder-UPT editorial identity cover" width="100%" />
<h1>Builder-UPT 1.1.0 — Local Build &amp; Release Orchestrator</h1>
<p><strong>Discover toolchains. Plan reproducible builds. Verify artifacts. Package portable releases.</strong></p>
<p><a href="README.md">English</a> · <a href="README.uk.md">Українська</a> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a></p>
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

## Visual identity and evidence

The cover is a brand asset, not a live build-console screenshot. Pipeline artwork explains the orchestration model and is not proof that a build ran or an artifact passed inspection. A genuine capture must identify the Builder-UPT version, commit, project manifest, selected toolchain and execution receipt. Redact secrets and local paths before publication. A reviewed plan is not a safety guarantee for arbitrary third-party scripts.

---

> 工欲善其事，必先利其器。
