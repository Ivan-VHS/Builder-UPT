# Builder-UPT — Application Modularization v1

**Product boundary:** Builder-UPT local build and release workbench; Builder-UPT CLI  
**Portfolio task:** `2027-01-01-application-modularization`  
**Status:** canonical target map created; source migration is not yet claimed complete.

## User-facing product

Keep the complete Builder-UPT experience intact. The canonical entry points are: builder_upt/__main__.rpr; builder-upt CLI. Internal modules are ownership boundaries within the product, not separately installed micro-apps.

## Canonical module ownership

| Module | Responsibility | Owns | Contract |
|---|---|---|---|
| `project-discovery` | Identify supported project/build systems and normalize project roots and metadata without mutating source trees. | project inventory, project type | project discovery contract |
| `toolchain-registry` | Inspect available compiler/build toolchains, version facts and capability constraints. | toolchain inventory, toolchain profiles | toolchain profile schema |
| `plan-validation` | Own declarative build plans, target resolution, dependency graph validation and plan review. | build plan, dependency graph, plan diagnostics | build plan schema |
| `guarded-execution` | Execute only reviewed bounded build steps with argument arrays, timeouts, shell-launcher restrictions and cancellation. | execution policy, step receipts, bounded logs | execution adapter API |
| `artifact-verification` | Validate expected outputs, file hashes, path safety, symlink boundaries and build provenance. | artifact inventory, hash receipts, verification result | artifact receipt schema |
| `release-packaging` | Build portable packages with inventories/hashes, exclude secrets and verify produced archives. | package manifest, release archive, release receipt | release package contract |
| `workbench-cli` | Expose one coherent product through desktop and command interfaces that share the same core operations. | navigation, commands, workspace state | application command API |

Implementation roots currently identified: `builder_upt/`, `config/`, `tests/`, `scripts/`. Machine-readable ownership is in `config/application-modules.v1.json`.

## Canonical data and compatibility

- Public APIs, ABI, schemas and stable identifiers remain canonical under their existing owners.
- Versioned project, build-plan, execution, artifact-verification and release-receipt APIs remain canonical in the shared workbench core.
- Project manifests, toolchain inventory, stage definitions, execution records, artifact file lists and package contents remain project-owned data.
- CLI and desktop use one settings profile for toolchain preferences, execution limits, output paths and packaging policy.
- Build plans, execution receipts, diagnostic history, artifact hashes, package manifests and release decisions retain stable project/revision IDs.
- Compiler/build-tool versions, arguments, environment allowlist, source revision, artifact hashes, package inventory and verification outputs stay in build receipts.
- Legacy names are not guessed or deleted in the inventory phase. Discover actual entry points/callers before declaring an alias.
- Every discovered old path becomes a temporary thin facade to its canonical owner; no facade may duplicate data stores or business logic.

## Migration and cleanup

1. Inventory existing files, callers, data stores, settings, serialized formats, generators and launch paths.
2. Consolidate proven duplicate responsibility behind one canonical module API.
3. Route old launch/import/command names through temporary compatibility facades; migrate callers incrementally.
4. Verify parity across normal, boundary, failure, persistence, restart and recovery cases.
5. Delete superseded implementations only after no callers remain, consumer migration is complete, backups/rollback are tested, and builds/CI/docs/packages are updated.

No source code, assets, user data, settings, project history or supported workflows are deleted in this phase. See the [portfolio modularization standard](https://github.com/Ivan-VHS/Reaper/blob/main/docs/APPLICATION_MODULARIZATION_PORTFOLIO_STANDARD_V1.md) and [manifest schema](https://github.com/Ivan-VHS/Reaper/blob/main/schemas/application-modules.v1.schema.json).

## Existing local task-path compatibility

This repository's current local portfolio workflow still consumes `config/.portfolio/task.json`. It is retained as a temporary compatibility mirror of the canonical root `.portfolio/task.json`; its pre-migration content is archived under `config/.portfolio/history/`. Remove this path only after the workflow and all callers migrate and CI verifies the root path exclusively.
