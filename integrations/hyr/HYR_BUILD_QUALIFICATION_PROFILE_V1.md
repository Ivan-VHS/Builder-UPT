# HYR build qualification profile v1 — Builder-UPT

**Owner:** build profiles, toolchain discovery and qualification orchestration  
**Target:** HopeYouRise (HYR)  
**Status:** reproducible build profile; no target is marked passed without a captured run.

## Build lanes

| Lane | Configuration | Evidence required |
|---|---|---|
| Portable C17 | CMake, strict warnings | library + complete CTest result |
| Zig integration | root `build.zig` | compile and execute every registered test |
| Sanitized | ASan + UBSan | complete supported suite; archive logs |
| 3D physics | `HYR_ENABLE_JOLT_PHYSICS=ON` | pinned Jolt build + 3D physics tests |
| Linux host | Linux target | input/process host tests |
| Windows/macOS host | qualified host adapters | ABI, input, surface and lifecycle smoke tests |
| GPU | DAK Vulkan/D3D12 provider | physical/virtual device capability and presentation evidence |

## Build rules

- Pin toolchain and dependency versions in the build record.
- Keep Jolt optional; default portable build must not require a graphics SDK or Jolt download.
- Preserve the C17 engine ABI. C++ is isolated to optional provider/backend boundaries.
- Record target triple, compiler version, flags, dependency revisions and exact commit SHA.
- Cache artifacts by toolchain + dependency + source identity, not branch name alone.
- Failed optional lanes are reported as unsupported/failed, never silently counted as passed.

## Release gate

A release profile is green only when all required lanes for its declared support matrix have completed successfully on the exact release candidate. The profile orchestrates evidence; it does not replace repository test suites or approve a merge by itself.
