# HopeYouRise render graph reproducible build/test plan

Builder-UPT owns reproducible tool discovery, build orchestration and artifact receipts. The native source remains in HopeYouRise.

The required sequence is: configure CMake in Release with testing enabled; build the full native engine; run the complete CTest suite; configure a separate Debug tree with HYR sanitizers enabled; then build and rerun CTest. Record the exact source commit and compiler/CMake versions with each receipt.

Shader validation is optional only while the graph compiler contains no concrete shader source. Once GLSL/HLSL/SPIR-V files are introduced, the build plan must pin the required compiler and run source validation/reflection as a required step. An absent compiler is a missing-tool result, never a pass.

The plan is machine-readable in `examples/hyr-render-graph-build-plan.v1.json`. The current work branch has only had focused standalone C17/sanitizer tests; the full repository build and CTest sequence remains pending.
