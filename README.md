# Builder-UPT: Manifest-Driven Project Builder and Packager

> A local Python tool for detecting project toolchains, describing build steps in a manifest, reviewing an execution plan and creating portable release archives.

**English** · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

## What it does

- Detects common project types and inventories available local toolchains.
- Creates a starter \`builder-upt.json\` manifest for a project.
- Validates a target manifest and prints a deterministic, dependency-ordered build plan.
- Executes the reviewed plan with constrained command arguments and an explicit confirmation step.
- Packages a selected output directory into a filtered portable ZIP and writes checksums.
- Includes both a CLI and a desktop workbench.

## Requirements

- Python 3.11 or newer.
- No mandatory third-party runtime dependencies.
- Optional: PyInstaller 6 or newer for freezing/packaging the desktop application.

## Install

From the repository root:

~~~bash
python -m pip install -e .
~~~

The package installs the \`builder-upt\` command.

## Quick start

Inspect the current host and available toolchains:

~~~bash
builder-upt doctor
builder-upt inspect .
~~~

Create a starter manifest in a project directory:

~~~bash
builder-upt init /path/to/project
~~~

Review and edit \`builder-upt.json\` before planning. Inspect the deterministic plan:

~~~bash
builder-upt plan /path/to/project
~~~

Only after reviewing the manifest and every command, execute the plan with explicit confirmation:

~~~bash
builder-upt build /path/to/project --yes
~~~

Create a portable archive from a selected directory:

~~~bash
builder-upt package /path/to/output --output dist
~~~

## Safety and execution model

Builder-UPT does not silently infer permission to execute a build. Project manifests specify toolchains and argument arrays; the plan is shown before execution, and the build command requires \`--yes\`. Review every command and target maturity before confirming. Build tools still execute with the current user's operating-system permissions, so only run manifests you trust.

## Configuration

Start from [builder-upt.example.json](builder-upt.example.json). The manifest describes project identity, version, targets, dependencies, toolchain names and argument arrays. Keep the manifest under version control when it is part of the project's reproducible build workflow.

## Desktop and packaging

The desktop entry point is \`desktop/builder_upt.py\`. Packaging helpers for portable Windows and Unix archives are under \`packaging/\`. The optional \`freeze\` extra installs PyInstaller; it is not required for the standard CLI.

## Development

~~~bash
python -m pip install -e ".[test,freeze]"
python -m pytest
~~~

GitHub Actions runs Python 3.11, 3.12 and 3.13 on Ubuntu and Windows, including the test extra and wheel builds. This describes the CI matrix only; check the exact commit's checks for its result and do not infer that every external toolchain or desktop host has been validated.

## Contributing and license

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [LICENSE](LICENSE).

## ChatGPT/Codex MCP integration

Builder-UPT exposes a local, dependency-free MCP server for toolchain diagnostics, project inspection, deterministic planning, confirmed builds and confirmed packaging. It uses the existing manifest and executor; it does not expose arbitrary shell commands. Configure builder-upt-mcp in an MCP-enabled local host and restrict BUILDER_UPT_ALLOWED_ROOTS to your workspace. See [the integration guide](docs/CHATGPT_INTEGRATION.md).
