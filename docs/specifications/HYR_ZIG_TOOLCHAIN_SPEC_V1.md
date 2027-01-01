> **Authority:** This is a subordinate toolchain execution profile. Portfolio priority and completion status are governed by [BUPT-005 in the sovereign roadmap](https://github.com/Ivan-VHS/Reaper/blob/main/SOVEREIGN-ROADMAP.md). It does not define a parallel roadmap.

# HopeYouRise Zig Toolchain Conformance Specification v1

**Task:** `2027-01-01-hyr-zig-native-profile`  
**Owner role:** Builder-UPT — guarded build planning, toolchain discovery and artifact receipts.

## Toolchain profile

- C compiler: C17, selected by CMake.
- Build generator: CMake 3.16 or newer.
- Native conformance compiler: Zig 0.17.1, pinned in `.zigversion`.
- Mandatory build path: configure, compile and run CTest.
- Additional native path: format and test `engine/hyr/zig/src/hyr.zig`.

## Commands

```sh
cmake -S engine/hyr -B build/hyr -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build/hyr --parallel
ctest --test-dir build/hyr --output-on-failure
zig fmt --check engine/hyr/zig/src/hyr.zig
zig test engine/hyr/zig/src/hyr.zig
```

Optional CMake conformance integration:

```sh
cmake -S engine/hyr -B build/hyr-zig -DBUILD_TESTING=ON -DHYR_ENABLE_ZIG_CONFORMANCE=ON
cmake --build build/hyr-zig --parallel
ctest --test-dir build/hyr-zig --output-on-failure
```

## Guard conditions

Fail configuration if Zig is explicitly enabled but unavailable. Do not silently skip the Zig test. Preserve CTest and Zig results as separate checks, tied to the same commit SHA. Record tool versions and command exit codes.

## Exclusion rule

Do not invoke Python, pip, virtual environments, Python build backends or Python-generated source for this HopeYouRise plan. This does not redefine toolchains for Builder-UPT itself.

## Additional C17 test target

The native library now includes `input.c`, `hyr_combat.c`, `hyr_ai.c`, `hyr_particles.c`, `hyr_camera_rig.c` and `hyr_system_graph.c`. CMake must build them as part of `hyr` and run the `test_runtime_expansion` executable through CTest.

After the complete native suite, the focused regression can be re-run with:

```sh
ctest --test-dir build/hyr --output-on-failure -R hyr-test_runtime_expansion
```

The focused run is diagnostic only; release acceptance still requires the complete CTest matrix, ASan/UBSan and the configured Zig/editor checks on the same commit.
