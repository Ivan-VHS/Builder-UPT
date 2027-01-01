# Reaper runtime adoption

Reaper is the mandatory language runtime and build-policy authority for `.ptl`, `.opl`, `.ka`, `.gdr` and `.most`. The shared format contract lives in [Reaper](https://github.com/Ivan-VHS/Reaper/blob/main/language/reaper-required-runtime-formats.v1.json).

## Builder-UPT responsibilities

Reaper owns source admission, typed build plans, policy evaluation, dependency reasoning, diagnostics and provenance. Builder-UPT remains the build/release host: CMake, Cargo, compilers, linkers and packagers run only as explicit allow-listed host commands. Toolchain discovery is read-only. Signing and publishing require separate explicit capabilities and audit receipts.

## Format routes

| Extension | Adapter | Purpose |
|---|---|---|
| `.ptl` | Pytyliki C11 | Bounded artifact and build metrics helpers |
| `.opl` | OPlague | Read-only build/package evidence inspection |
| `.ka` | Reaper KA | Ukrainian build/release policy |
| `.gdr` | GodRa | Dependency and compatibility proof obligations; syntax-only for now |
| `.most` | Reaper MOST | Russian build/release policy |

Unknown formats fail closed. There is no implicit runtime fallback and no shell-string command dispatch.

## Verification

```sh
node tools/validate_reaper_runtime_adoption.mjs
node --test tests/reaper-runtime-adoption.test.mjs
```
