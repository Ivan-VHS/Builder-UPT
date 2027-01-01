# Ivan-VHS seven-app native suite — Builder-UPT profile

This profile coordinates the two native implementation owners without merging their source trees or inventing a shared runtime. It builds the DAK Mora application host and the Cockos Project Desk module in VentuSample as separate targets.

## Workspace layout

Create a workspace directory containing the two repositories as siblings:

- DAK — branch codex/ivan-vhs-seven-app-suite-20261230
- VentuSample — branch codex/cockos-project-desk-20261230

Copy this folder's builder-upt.json to the workspace root as builder-upt.json. The checked-out branches must contain the open implementation PR changes. Do not use main until the PRs are reviewed and merged.

## Review before execution

The manifest has two independently selectable targets:

- dak-native-desktop — Qt 6.4+ desktop host, the new native product panels and the existing C11 money contract tests.
- ventusample-workstation — the Workstation and read-only Cockos RPP inspector test. Optional C# engine and VST3 host builds are disabled in this focused qualification target; this does not change the product's canonical audio/DSP ownership.

Review each plan before running it:

    builder-upt plan <workspace> --target dak-native-desktop
    builder-upt build <workspace> --target dak-native-desktop --yes

    builder-upt plan <workspace> --target ventusample-workstation
    builder-upt build <workspace> --target ventusample-workstation --yes

Builder-UPT writes build outputs into its per-user cache outside the source workspace. The commands are direct argument vectors, not shell scripts. Build execution requires the explicit --yes confirmation.

## Scope and limitations

The profile is PARTIAL. It verifies only the selected target builds and focused contract tests; it does not qualify all seven applications for release, execute unimplemented Gloverty actions, enable Illidia game launching, pair Unify devices, or connect Cockos to the DAK launch catalogue. The DAK and VentuSample PRs remain draft until their own CI and review evidence is available.
