# Builder-UPT — one application, complete workbench

Builder-UPT has one primary desktop application. The same package exposes the existing command-line workflows; the GUI is an entry surface over the same builder_upt modules, not a second implementation.

## Launch

    python -m pip install .
    builder-upt
    # equivalent explicit launcher:
    builder-upt ui
    # explicit GUI command:
    builder-upt-gui
    # module launcher:
    python -m builder_upt

Running builder-upt without a subcommand opens the Tk workbench. Existing CLI commands remain available without migration:

    builder-upt init ./project
    builder-upt inspect ./project
    builder-upt plan ./project
    builder-upt build ./project --yes
    builder-upt package ./dist-input --output ./dist
    builder-upt doctor

## Application module map

| Workbench area | Canonical module | Responsibility |
|---|---|---|
| Project discovery | builder_upt.detect | Detect project type and installed toolchains. |
| Manifest and validation | builder_upt.manifest | Read and validate builder-upt.json. |
| Dependency plan | builder_upt.planner | Resolve dependencies and reject cycles or invalid targets. |
| Guarded execution | builder_upt.executor + builder_upt.safety | Run reviewed argv steps without shell expansion, with bounded execution and isolated outputs. |
| Receipts | builder_upt.receipts | Preserve execution evidence. |
| Packaging | builder_upt.packaging | Produce filtered portable archives and checksums. |
| Diagnostics | builder_upt.doctor | Report host and toolchain availability. |
| Desktop shell | desktop.builder_upt | Present inspect, plan, explicit build approval, packaging and toolchain status in one native workbench. |

The UI and CLI call the same modules. The project source remains untouched by default; build steps still require explicit confirmation. A command appearing in the module map does not imply that its optional toolchain is installed or that a project target is verified.

## Verification

    python -m pytest
    builder-upt doctor
