# Builder-UPT 1.1.0 — Local Build & Release Orchestrator

> A Python desktop and CLI tool for discovering project toolchains, planning reproducible builds, reviewing execution steps, verifying artifacts, and packaging portable releases.

[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

Builder-UPT gives a project one explicit build manifest and one reviewable path from inspection to packaged output. Its Tk desktop workbench and CLI share the same discovery, planning, safety, execution, receipt, and packaging modules.

## What it does

- **Project discovery:** identify common CMake, Cargo, .NET, Go, Python, Node, Java, and Make projects.
- **Toolchain inventory:** inspect build tools available on the local machine.
- **Declarative build plans:** validate target definitions, dependencies, duplicate IDs, missing steps, and dependency cycles.
- **Reviewed execution:** require explicit build confirmation, pass argument arrays directly, block shell launchers by default, and apply per-step timeouts.
- **Execution receipts:** preserve bounded output and success/failure records for each step.
- **Artifact verification:** check expected files and record SHA-256 evidence while guarding against path traversal and symlink escape.
- **Portable packaging:** create ZIP distributions with file inventories and hashes, exclude secrets/private keys, and verify the resulting archive.
- **Desktop and CLI:** use the same core from the native Tk workbench or commands such as `inspect`, `plan`, `build`, `package`, and `doctor`.

## Requirements

- Python 3.11 or newer.
- Tk support for the desktop workbench.
- The compiler or build system required by the project being built.
- CMake 3.16+ and a C++ compiler only for the included integration example.

Builder-UPT has no mandatory third-party runtime dependencies. `pytest` and `PyInstaller` are development/release extras. Windows installer packaging additionally uses Inno Setup 6/7.

## Install and use

Install the project with its test extras:

```sh
python -m pip install ".[test]"
```

Inspect a project and create a starter manifest:

```sh
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
```

Review `builder-upt.json`: target maturity, commands, expected artifacts, dependencies, and timeouts. Starter targets default to `partial`; generating a manifest is not execution approval.

Validate the plan:

```sh
builder-upt plan ./path/to/project
```

Execute only after reviewing the plan:

```sh
builder-upt build ./path/to/project --yes
```

Package a publishable directory and run diagnostics:

```sh
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest
```

## Safety model

Builder-UPT separates discovery, planning, approval, execution, and packaging. A generated manifest is data, not permission to run commands. Commands use explicit argument arrays; shell launchers are blocked by default; execution is bounded by timeouts and output limits. Expected artifacts are checked for path escape and hashed before packaging. Archives exclude configured secrets and private-key material and are verified after creation.

Review the manifest and target maturity before every build. Do not treat a successful build receipt as a release signature or as proof that an artifact is safe.

## Documentation

- [Architecture and implementation notes](docs/)
- [Project manifest example](builder-upt.json)
- [JSON Schema](schemas/builder-upt.project.v1.schema.json)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [License](LICENSE)

## Search terms

build automation tool · Python build orchestrator · desktop build manager · CLI build pipeline · CMake Cargo .NET toolchain discovery · reproducible builds · SHA-256 artifact verification · portable ZIP release packaging
