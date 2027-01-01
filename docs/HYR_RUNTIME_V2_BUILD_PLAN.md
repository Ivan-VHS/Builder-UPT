# Builder-UPT build plan: HopeYouRise runtime v2

**Task:** `2027-01-01-hyr-reaper-runtime-expansion-v2`  
**Owner:** Builder-UPT — guarded native build plan and receipts.

## Native target matrix

| Target | Source/owner | Gate |
|---|---|---|
| `hyr` | C17 world, render, physics, scene, rollback and texture | Compile + CTest |
| `hyr_audio` | bounded PCM16 mixer API | compile + related native service tests |
| `hyr_audio_engine` | separate audio API family | dedicated test executable; do not link overlapping APIs together |
| `hyr_codecs` | optional PNG/JPEG/WebP | opt-in dependency discovery + codec fixtures |
| `hyr_sdl_host` | optional SDL2 window/input/audio provider | opt-in host compile; no headless claim |
| Zig conformance | Zig 0.17.1 numerical and AABB rules | format + unit tests |
| Reaper contracts | `.rpr` policy/validation layer | reference engine + VM marker |

## Commands

```sh
zig fmt --check hyr/zig/src/hyr.zig
zig test hyr/zig/src/hyr.zig
cmake -S hyr -B build/hyr -DBUILD_TESTING=ON -DHYR_ENABLE_ZIG_CONFORMANCE=ON
cmake --build build/hyr --parallel
ctest --test-dir build/hyr --output-on-failure
python -m reaper --check tests/hope_you_rise_runtime_v2.rpr
python -m reaper tests/hope_you_rise_runtime_v2.rpr
python -m reaper --engine vm tests/hope_you_rise_runtime_v2.rpr
```

Python commands above run Reaper's existing language frontend/interpreter in the Reaper repository CI. They are not copied into the standalone HopeYouRise bundle, which remains C17 + Zig and rejects Python artifacts.

## Fail-closed rules

Fail if Zig is explicitly enabled but missing, if optional dependencies are requested but absent, if CMake installs a nonexistent target, if a test marker is missing, if the RPR reference/VM results differ, or if the final archive contains Python artifacts. Record exact source SHA and separate check results.
