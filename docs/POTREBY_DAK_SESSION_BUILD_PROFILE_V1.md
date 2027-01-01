# Potreby / DAK session build profile v1

This profile builds the native C11 DAK system-layer contract, the C17 Potreby lease consumer and the C17 HYR host adapter as separate targets. It intentionally does not imply a privileged broker or a booted OS service exists.

Run each configure/build/test step from the corresponding repository root and feature branch. Preserve the exact commit SHA and toolchain version with every receipt. A green unit test does not override a failed portfolio workflow, unresolved review thread or missing required check.

The machine-readable profile lists the exact targets and commands. Release promotion remains blocked until the DAK service-supervisor dependency and trusted host provider are implemented and tested. The profile must not label any GPU/input path hardware-qualified without a device-specific receipt.
