# Builder-UPT — Application Core & UI Reachability Map

## Product boundary

**One product:** Builder-UPT Project Foundry.  
**Canonical entry:** `builder_upt.application`.  
**Native shell:** `desktop/builder_upt.py` → the canonical desktop module, using Tk/ttk.  
**CLI:** an adapter over the same `builder_upt` domain modules.

Builder-UPT is one project/build workbench. Toolchain adapters, project templates, manifests, packaging and verification are internal capabilities, not separate user-facing applications.

## Application kernel

The Project Foundry kernel owns project discovery, workspace state, toolchain registry, manifest loading/validation, build-plan generation, cancellable execution, structured logs, verification and release receipts. Build execution remains explicit; GUI and CLI call the same services and preserve confirmation requirements.

## Module-to-UI map

| Module | Main UI destination | Required reachable actions |
|---|---|---|
| Project Discovery | Projects | Detect, open, validate and inspect project roots |
| Toolchain Registry | Toolchains | Discover compilers/SDKs, show versions and readiness |
| Manifest Editor | Configuration | Edit/validate build manifests and schema errors |
| Build Planner | Plan | Preview targets, dependencies, steps and risk |
| Execution Engine | Build | Run/cancel tasks and inspect live structured output |
| Verification | Tests / Receipts | Run validation and inspect test/build evidence |
| Packaging | Releases | Build packages, inspect checksums and release manifests |
| Templates / Examples | New Project | Create supported project structures from validated templates |

## Native rules

Keep the Tk/ttk desktop runtime and canonical Python package. Do not add HTML/CSS/JavaScript runtime UI. Never run builds invisibly: show the selected project, command, affected outputs, progress, cancellation state and final receipt. CLI and GUI must share the same plan/execution services.

## Completion gate

Inventory every public function, CLI subcommand, manifest schema and toolchain adapter. Each implemented user operation must appear in the matching page or command search and have input validation, progress/cancellation, structured output, failure recovery and tests. Verify clean builds, packaged launch, missing-toolchain and interrupted-build states.