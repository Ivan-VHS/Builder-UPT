# Builder-UPT 1.1.0

> A local Python tool for detecting project toolchains, describing build steps in a manifest, reviewing an execution plan and creating portable release archives.

Builder-UPT is a native desktop and command-line build orchestrator. It discovers common project types, inventories installed toolchains, validates a declarative dependency graph, runs reviewed local commands, records execution receipts, verifies declared artifacts by SHA-256, and creates portable ZIP distributions.

Builder-UPT is a single local build-orchestration application: one native workbench and one CLI use the same discovery, planning, safety, execution, receipt and packaging modules. It inspects a project, resolves a deterministic dependency plan, runs explicitly approved toolchain commands, and packages verified outputs with a file-level integrity manifest.

## What's included

- Native Tk desktop workbench with project discovery, toolchain inventory, target selection, build planning, streaming logs, receipts, and portable packaging.
- CLI: `init`, `inspect`, `plan`, `build`, `package`, `doctor`.
- Project discovery: CMake, Cargo, .NET, Go, Python, Node, Java, and Make.
- Stable heap-prioritized dependency planning with O((V+E) log V) ordering with bounded manifests, duplicate JSON-key rejection, missing-edge checks, cycle detection and a SHA-256 plan fingerprint.
- Explicit build confirmation; direct argument arrays; shell launchers blocked by default; allowlisted child-process environments; exclusive output locks; per-step timeouts and process-tree termination.
- Per-project external cache paths, external tool caches where supported, bounded streaming output, success/failure receipts.
- Fresh artifact verification with stale-output cleanup, path-traversal/symlink checks, SHA-256 evidence and self-checksummed run receipts.
- Portable ZIP packaging with bounded streaming, file inventory and hashes, secret/private-key exclusions, archive self-verification, recursive checksums and optional reproducible ZIP output.
- Reaper `.rpr` build-graph planner and original test fixture retained under `reaper-ops/`.
- PyInstaller standalone app/CLI builds, Windows Inno Setup recipe, CI matrix, and native-platform draft-release workflow.

## Requirements

- Python 3.11 or newer.
- Tk support for the desktop workbench (on Linux install your distribution's Tk package, e.g. `python3-tk`).
- Install the compiler/build system required by the project you intend to build.
- CMake 3.16+ and a C++ compiler to build the included integration example.
- Windows executable/installer packaging additionally requires PyInstaller and Inno Setup 6/7.

No third-party runtime dependencies are required. `pytest` and `PyInstaller` are development/release extras.

## Install and launch

### From a source checkout

The canonical application entry point is `builder-upt` (or `python -m builder_upt`). With no command it opens the native workbench; commands such as `inspect`, `plan`, `build`, `package` and `doctor` use the same application core in CLI mode. The old `desktop/builder_upt.py` path remains as a small compatibility launcher.


Python 3.11+ and Tk support are required. Install the package into a virtual environment; the selected project toolchain (CMake, Cargo, .NET, Go, Python, Node, Java or Make) is installed separately. No C89 compiler seed or zero-dependency native builder is claimed.

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
```

Create a starter manifest:

```sh
builder-upt init ./path/to/project
```

Open `builder-upt.json` and review every target, maturity, command, expected artifact, and timeout. `partial` is the default maturity; starter manifests are not automatic authorization.

Validate the deterministic plan:

```sh
builder-upt plan ./path/to/project
```

Only then execute it:

```sh
builder-upt build ./path/to/project --yes
builder-upt package ./path/to/publishable-folder --output ./dist --name MyApp --version 1.2.0 --platform windows --arch x64
builder-upt doctor
python -m pytest

# Self-build Builder-UPT from this repository
builder-upt plan .
builder-upt build . --yes
~~~

The self-build manifest is `builder-upt.json`; its JSON Schema is in `schemas/builder-upt.project.v1.schema.json`. The `test` extra installs the test runner. The build command requires an explicit `--yes` after reviewing the plan.

## 6. 🛡️ THREAT MODEL MATRIX

The GUI follows the same contract: select a project, initialize or load the manifest, select a target, validate the plan, then confirm the build.

## Manifest example

```json
{
  "schema": "builder-upt.project.v1",
  "project_id": "sample-app",
  "name": "Sample App",
  "version": "1.2.0",
  "targets": [
    {
      "target_id": "windows-x64",
      "maturity": "partial",
      "steps": [
        {
          "step_id": "configure",
          "dependencies": [],
          "toolchain": "cmake",
          "argv": ["cmake", "-S", "{project}", "-B", "{output}", "-DCMAKE_BUILD_TYPE=Release"],
          "timeout_seconds": 1800
        },
        {
          "step_id": "compile",
          "dependencies": ["configure"],
          "toolchain": "cmake",
          "argv": ["cmake", "--build", "{output}", "--config", "Release", "--parallel"],
          "expected_artifacts": ["SampleApp.exe"],
          "timeout_seconds": 3600
        }
      ]
    }
  ]
}
```

The target is eligible for normal execution only when its maturity is `verified` or `partial`. `experimental` targets are plan-blocked until explicitly promoted in the manifest. `{output}` resolves to a stable per-project cache directory; `{project}` resolves to the selected project root. Different project roots with the same folder name receive different cache directories.

## Build and package this product

Run checks:

```sh
python -m compileall -q builder_upt desktop packaging
python -m pytest
builder-upt doctor
```

GitHub Actions validates Python 3.11, 3.12 and 3.13 on Linux and Windows, including the test extra and wheel build. These checks define the supported CI matrix, not a universal pass-rate promise for every external toolchain or desktop host. Check CI for the exact commit.

```sh
builder-upt build examples --yes
```

Create a filtered portable package for another project (choose an output directory outside that project's source tree):

```sh
builder-upt package ./path/to/publishable-project --output ../release-output --name MyApp --version 1.2.0 --platform windows --arch x64
```

The ZIP contains `BUILDER-UPT-MANIFEST.json`, a per-file SHA-256 inventory. `SHA256SUMS.txt` is written beside the archive. Files under common VCS, cache, build, and dependency directories, environment files, credentials, and private-key formats are excluded. Inspect the resulting package: no generic packager can infer every application's proprietary or sensitive file conventions.

## Standalone executables and Windows installer

Install release tools:

```sh
python -m pip install -e ".[freeze]" pytest
```

On Windows x64, install Inno Setup 6 or 7 and run:

```powershell
python -m pip install -e ".[freeze]" pytest
.\\packaging\\build_windows_exe.ps1
```

Outputs:

- `dist/Builder-UPT.exe` — native desktop application.
- `dist/builder-upt.exe` — CLI.
- `dist/Builder-UPT-Setup-1.1.0.exe` — per-user Windows installer with uninstall entry and Start Menu shortcut.
- `dist/SHA256SUMS.txt` — hashes of the generated EXE/Setup files.

To build the two executables without the Inno Setup installer, use `-SkipInstaller`. To skip tests for a local iteration only, use `-SkipTests`; tagged release automation never skips the tests.

On Linux/macOS, PyInstaller builds are available from the platform-native release workflow. Windows `.exe` and Setup must be built on a Windows runner; they are not cross-compiled from Linux.

## CI and release workflow

- `.github/workflows/ci.yml` runs unit tests, compile checks, CLI smoke tests on Windows/Linux/macOS and Python 3.11–3.13, plus a real CMake integration build.
- `.github/workflows/release.yml` runs on `v*` tags. Native runners build Windows EXE + Setup, Linux standalone binaries, and a macOS app bundle + CLI. The workflow uploads the artifacts and creates a **draft** GitHub Release for review.
- A stable release should be published only after clean-machine installation checks and platform release evidence are reviewed.

## Workbench experience

[Build Workbench Experience v1](docs/BUILD_WORKBENCH_EXPERIENCE_V1.md) describes the project-first workspace, pipeline stages, execution evidence, artifact verification, and the native Tk interaction contract. The specification is intentionally aligned with the current manifest and executor behavior; it does not claim capabilities that have not been implemented.

## Current support boundary

**Implemented in this repository:** project detection, inventory, manifest validation, deterministic planning, direct-command local execution, timeouts, external per-project cache, streaming logs, failure/success receipts, expected-output verification, portable ZIP packaging, SHA-256 manifests, native GUI, CLI, PyInstaller/Windows installer build recipes, native runner release workflows, and Reaper source planner fixture.

**Not implemented or not yet certified:** a compiler of its own; sandboxing arbitrary project code; automatic toolchain download; remote build agents; Authenticode signing; MSI/MSIX; macOS signing/notarization; Linux AppImage/DEB/RPM/Flatpak; Android/iOS/WASM/Docker publishing; package-manager submission; auto-update service; SBOM/provenance attestation. A recipe/workflow is not the same thing as a verified binary. These features must not be represented as completed until their native build and clean-install evidence exists.

## Security and trust

- Project inspection and plan creation do not execute build commands.
- Build execution requires a separate explicit confirmation.
- Shell launchers are rejected by default; commands are argument arrays.
- Command sizes and execution times are bounded.
- Common build caches are redirected to the per-user cache directory where supported by the toolchain.
- Expected output paths are checked against absolute paths, traversal, and symlink escape.
- Portable packaging omits common secrets, private keys, VCS data, and generated caches.

A compiler or project's own build system may still modify files in the source checkout, invoke plugins, or execute arbitrary code. Review untrusted manifests and source code, and use disposable isolated workers for untrusted projects. See [SECURITY.md](SECURITY.md).

## Project layout

```text
builder_upt/       Core package: discovery, manifest, planner, execution, packaging
 desktop/          Native Tk desktop workbench
 reaper-ops/       Original Reaper build graph and fixture
 tests/             Unit and regression tests
 examples/          CMake integration example + manifest
 packaging/         PyInstaller, Inno Setup, and release scripts
 docs/              Architecture, reconstruction, validation, release checklist
 .github/           CI, native release workflow, issue/PR templates
```

## Workbench experience

[Build Workbench Experience v1](docs/BUILD_WORKBENCH_EXPERIENCE_V1.md) — project-first layout, inspect/plan/review/build/verify/package flow, execution feedback and artifact-verification copy.

## License

MIT. See [LICENSE](LICENSE).


## ChatGPT/Codex MCP integration

Builder-UPT exposes a local, dependency-free MCP server for toolchain diagnostics, project inspection, deterministic planning, confirmed builds and confirmed packaging. It uses the existing manifest and executor; it does not expose arbitrary shell commands. Configure builder-upt-mcp in an MCP-enabled local host and restrict BUILDER_UPT_ALLOWED_ROOTS to your workspace. See [the integration guide](docs/CHATGPT_INTEGRATION.md).


## Product visibility and build adoption

See the [Builder-UPT SEO, Google visibility, SERM, SMM, CRM and ROI playbook](docs/GROWTH_VISIBILITY_PLAYBOOK_2026.md), [offline HTML visibility audit](growth/search_visibility_audit.py) and [Google Sheets measurement workbook](growth/google_sheets_dashboard.gs). The guide preserves local execution, explicit approval and artifact-verification boundaries.


## Build evidence and independent verification

Each execution writes a receipt containing a unique run ID, the SHA-256 fingerprint of the reviewed plan, step outcomes and the hashes of fresh artifacts. The executor clears an expected output before its producing step, so an artifact left by a previous run cannot satisfy the current build. The receipt SHA-256 detects accidental changes; it is not a digital signature.

Verify a receipt and re-hash the referenced artifact bytes:

```sh
builder-upt verify --receipt /path/to/build-output/builder-upt-receipt.json
```

Verify an exported ZIP against its embedded file inventory:

```sh
builder-upt verify --package ./dist/MyApp.zip
```

Verify a recursive `SHA256SUMS.txt` against the exact current directory contents:

```sh
builder-upt verify --checksums ./dist
```

For repeatable ZIP packaging of the same file bytes and metadata:

```sh
builder-upt package ./path/to/publishable-project --output ../release --reproducible
```

The reproducible flag applies to ZIP packaging only. It does not prove that the source project itself can be rebuilt bit-for-bit on independent hosts. A receipt checksum is not a signature, and the local build executor is not a sandbox.
