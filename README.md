<div align="center">
<img src="BUILDER_UPT_PIPELINE.svg" alt="Builder-UPT build and release pipeline" width="100%" />
<p><img src="docs/screenshots/Builder-UPT-1.1.0-GUI.png" alt="Builder-UPT 1.1.0 desktop workbench" width="100%" /></p>

# Builder-UPT 1.1.0 — Local Build & Release Orchestrator

**Discover toolchains. Plan reproducible builds. Verify artifacts. Package portable releases.**

[English](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

<img src="https://img.shields.io/badge/Version-1.1.0-171717?style=for-the-badge" alt="Version 1.1.0" />
<img src="https://img.shields.io/badge/Runtime-Reaper%20%28.rpr%29-f0c94a?style=for-the-badge" alt="Reaper source runtime" />
<img src="https://img.shields.io/badge/Interface-Desktop%20%2B%20CLI-171717?style=for-the-badge" alt="Desktop and CLI" />
<img src="https://img.shields.io/badge/README-4_languages-f0c94a?style=for-the-badge" alt="Four languages" />
</div>

Builder-UPT is a local build and release workbench. Its Tk desktop interface and CLI use the same discovery, planning, safety, execution, receipt and packaging modules. A project manifest defines the build path; each stage can be reviewed, bounded and verified.

## What it does

- **Project discovery:** identify CMake, Cargo, .NET, Go, Python, Node, Java and Make projects.
- **Toolchain inventory:** inspect build tools available on the local machine.
- **Declarative plans:** validate targets, dependencies, duplicate IDs, missing steps and dependency cycles.
- **Reviewed execution:** require explicit build intent, pass argument arrays directly, block shell launchers by default and apply per-step timeouts.
- **Execution receipts:** preserve bounded output and success/failure records for every step.
- **Artifact verification:** check expected files and record SHA-256 evidence while guarding against path traversal and symlink escape.
- **Portable packaging:** create ZIP distributions with file inventories and hashes, exclude secrets/private keys and verify the resulting archive.
- **One shared core:** use the same behavior from desktop workbench and CLI.

## Build and release path

Inspect project → initialize or review manifest → resolve toolchains → validate plan → review execution steps → run within limits → verify artifacts → package and verify archive.

<img src="BUILDER_UPT_PIPELINE.svg" alt="Build and release stages" width="100%" />

## Requirements

- Reaper CLI/runtime for `.rpr` modules.
- A supported native desktop host for the workbench UI.
- The compiler or build system required by the project being built.
- CMake 3.16+ and a C++ compiler only for the included integration example.

Builder-UPT has no mandatory third-party runtime dependencies. Test and packaging extras are optional.

## Install and use

Install the test extra:

```sh
reaper builder_upt/__main__.rpr
```

Inspect a project and create a manifest:

```sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
```

Plan and review the build:

```sh
builder-upt plan ./path/to/project
```

Run an explicitly selected build:

```sh
builder-upt build ./path/to/project --yes
```

Package a publishable folder and run diagnostics:

```sh
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
reaper tests/application_core.rpr
```

## Safety model

- Build commands are executed as argument arrays rather than shell-composed strings.
- Shell launchers are blocked by default.
- Each step is subject to configured timeouts and bounded output.
- Artifact paths are checked against traversal and symlink escape.
- ZIP packaging excludes secrets and private-key material and verifies the archive inventory.

A reviewed plan is not a guarantee that an arbitrary third-party build is safe. Run builds only in workspaces and environments you trust.

## Documentation

- [Architecture and implementation notes](docs/)
- [Project manifest example](builder-upt.json)
- [Manifest schema](schemas/builder-upt.project.v1.schema.json)
- [Security](SECURITY.md)
- [Contributing](CONTRIBUTING.md)
- [License](LICENSE)


Reaper owns build graphs, planning, safety decisions, execution receipts and artifact policy. A native process adapter may launch approved toolchains only through bounded argument arrays.

## Reaper-first architecture

Reaper (`.rpr`) is the canonical language for this repository's application logic, domain rules, workflow orchestration, validation, tests and developer tools. Native components are retained only for the documented platform, ABI, hardware, rendering, media or real-time boundaries. Python is not an accepted target dependency for shipped runtime or first-party tooling; remaining legacy paths are migration work and must be replaced behavior-first with parity evidence. See [Reaper-first architecture](docs/REAPER_FIRST_ARCHITECTURE_V1.md).


## Maintainer

[ Ivan-VHS ](https://github.com/Ivan-VHS)

<!-- REPO_LAYOUT_START -->
## Repository Structure

| Path | Description |
| :--- | :--- |
| `src/` | Source code, core runtime, modules, apps, and platform components (6 moved) |
| `tests/` | Tests, conformance suites, benchmarks, audits, and verification evidence |
| `docs/` | Documentation, translations, architecture specs, sites, and licenses (22 moved) |
| `scripts/` | Build manifests, automation scripts, packaging, deploy, and release tooling (7 moved) |
| `config/` | Configuration files, dotfiles, contracts, schemas, policies, assets, and layout map (`config/LAYOUT_MAP.json`) (16 moved) |
| `.github/` | GitHub Actions workflows and repository automation |

> Full path mapping from the previous layout is recorded in [`config/LAYOUT_MAP.json`](config/LAYOUT_MAP.json).
<!-- REPO_LAYOUT_END -->
