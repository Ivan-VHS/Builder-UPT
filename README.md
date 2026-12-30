# Builder-UPT

<p align="center"><strong>LOCAL BUILD ORCHESTRATOR / NATIVE TK WORKBENCH</strong></p>
<p align="center">[English (US)](README.md) · [Українська](README.uk.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)</p>
<p align="center"><sub>SOVEREIGN EDITION 2027 · LOCAL BUILD ORCHESTRATION</sub></p>

## 1. 🜏 ONTOLOGICAL CONTRACT

Builder-UPT is a local build-orchestration instrument: it inspects a project, resolves a deterministic dependency plan, runs explicitly approved toolchain commands, and packages verified outputs with a file-level integrity manifest.

## 2. ⚔️ SOVEREIGNTY DECLARATION

The orchestrator runs locally and uses toolchains installed by the user. It is not a compiler and does not make untrusted build scripts safe. Build commands execute project code; review the generated manifest and plan before granting execution approval. No cloud service is required for the documented local path.

## 3. 🩸 BLOOD PACT SPEC

- Inspect before planning; plan before execution.
- Build commands use argv arrays; shell execution is disabled by default.
- Execution requires explicit approval and bounded timeouts.
- Preserve command receipts and artifact hashes.
- Packaging rejects path traversal and excludes common secret/cache patterns.

## 4. 🔮 STAGE Ω ROADMAP

Current: native Python/Tk desktop shell, CLI, project inspection, deterministic dependency planner, guarded local executor, receipts, and ZIP packaging with SHA-256 manifest. Next: more adapters, stronger reproducibility and platform packaging tests. Ω: a portable build ledger from project discovery to verified package, with toolchain provenance and replayable receipts.

## 5. ⚙️ BOOTSTRAP CHAIN

Python 3.11+ and Tk support are required. Install the package into a virtual environment; the selected project toolchain (CMake, Cargo, .NET, Go, Python, Node, Java or Make) is installed separately. No C89 compiler seed or zero-dependency native builder is claimed.

~~~sh
python -m pip install ".[test]"
builder-upt inspect ./path/to/project
builder-upt init ./path/to/project
builder-upt plan ./path/to/project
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

| Threat surface | Control / response | Limit |
|---|---|---|
| Untrusted build script | Inspect plan; require explicit approval; keep shell disabled by default. | A local executor is not a sandbox. |
| Dependency graph cycle / missing edge | Validate IDs, dependencies, duplicates and cycles before execution. | Planner correctness is bounded by the manifest schema. |
| Path traversal / secret inclusion | Normalize paths; exclude known secret/cache patterns; hash packaged files. | Inspect the archive before distributing it. |
| Partial or stale artifact | Verify declared outputs and record exit code/checksum receipts. | A command exit code alone does not prove package suitability. |

## 7. 📐 CONFORMANCE VECTORS

Run `doctor`, project inspection, deterministic plan checks, pytest and packaging validation. For releases, record the OS, Python version, toolchain versions and exact manifest. Do not claim all platforms packaged from a single host build.

~~~sh
python -m pytest
builder-upt doctor
builder-upt inspect ./path/to/project
builder-upt plan ./path/to/project
~~~

GitHub Actions validates Python 3.11, 3.12 and 3.13 on Linux and Windows, including the test extra and wheel build. These checks define the supported CI matrix, not a universal pass-rate promise for every external toolchain or desktop host. Check CI for the exact commit.

## 8. 🗣️ ERROR DIALECT

Preserve operation, argv, working directory, timeout, exit code, output tail and artifact checksum. The public interface uses structured receipts; no universal numeric error dialect is invented.

Preserve operation, argv, working directory, timeout, exit code, output tail, and artifact checksum. Do not invent a stable error-code family where the implementation exposes native exceptions.

## 9. 🧬 ABI / TYPE ALGEBRA

`builder-upt.json` is the project manifest. A deterministic dependency graph feeds a local executor that produces command receipts and a packaging manifest. Toolchain identities and artifact checksums are evidence; the orchestrator does not claim compiler ABI compatibility across unlike toolchains.

## 10. ⏳ TEMPORAL ANCHOR

- Anchor date: **2026-12-28**
- Baseline commit: `6128444cd56d6c41def2c70f2400c6384b61d3c2a9edafc7b03a13ab66ed29b0`
- Git tree object: `31483c5044171e419b2f0cd8d2c07c3cf6e78d71b92dc0187681ace25c430b3f`

Commit and Git tree IDs identify the exact baseline snapshot; they are native Git object IDs, not a fabricated SHA-3 digest.

## 11. 🎭 AESTHETIC ARCHETYPE

Dark Architect / Build Foundry: graphite panels, exact grid, terse monospace command surfaces, restrained signal amber, and visible separation between inspect, plan, approved execution, and package states.

## 12. 🔄 ECOSYSTEM SYMBIOSIS

Builder-UPT can orchestrate build checks for Reaper, Pytyliki and other projects. It does not own their source, compiler semantics or release approval; each project retains its own contracts.

## 13. 🪦 ANTI-PATTERNS GRAVEYARD

No silent build execution. No shell by default. No claim that arbitrary source is safe. No hidden dependency downloads. No path traversal. No secrets in archives. No claim that Windows installer recipes have been tested on Linux.

## 14. 📜 LICENSE AS COVENANT

MIT License. Preserve copyright and license notices. The README does not add restrictions beyond the actual MIT terms.

## 15. ✍️ AUTHORIAL SIGNATURE

Repository owner / maintainer handle: `Ivan-VHS`. No personal GPG fingerprint is asserted; verify signed commits through GitHub metadata.

**Maintainer seal:** Ivan-VHS · Builder-UPT · Sovereign Edition 2027

---

<p align="center"><sub>Inspect before plan. Plan before execute. Verify before package.</sub></p>
