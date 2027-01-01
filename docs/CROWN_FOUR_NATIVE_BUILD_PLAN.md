# Builder-UPT · CROWN//FOUR native build plan

The example project plan configures the DAK desktop-native Qt 6 host, builds the
Illidia desktop plus the dedicated CROWN//FOUR rule and game-catalog tests, then
runs only the two relevant CTest contracts.

Use the plan from the DAK repository root. The target is marked `partial`
until the same steps have completed successfully on the current PR head and
the supported Qt 6 toolchain. The optional audio output is not a prerequisite
for the deterministic rules or catalog test lane.
