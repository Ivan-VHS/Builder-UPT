# DAK Shell integration contract

**Repository:** `Ivan-VHS/Builder-UPT`
**Status:** scoped integration contract added on the DAK Shell cross-platform feature branch; runtime adapter acceptance remains tied to the evidence listed below.

## Contribution

**Role:** portable-packaging-and-integrity.

**Surface:** DAK Shell package assembly and verification recipes.

## Exposed capability scope

- Platform archive inventory
- SHA-256 manifest generation and verification
- Path traversal/symlink/secret exclusion checks

**Platform scope:** Windows, Linux, macOS, Android build outputs.

**Authority model:** bounded local build workspace; publishing through CI release job.

## Verification commands

```sh
reaper builder_upt/__main__.rpr
builder-upt doctor
```

## Explicit non-goals

- Package verification does not certify runtime compatibility
- No signing keys committed to repository
- Cloud mirror upload remains opt-in and secret-backed

## Integration rule

DAK Shell consumes only a versioned public contract and a host adapter that has passed its own tests. This document does not claim that an unfinished adapter, platform port, runtime integration or release artifact already exists. Update this contract together with implementation and test evidence when the exposed scope changes.