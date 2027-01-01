# DAK executable integration — Builder-UPT

**Role:** `cross-host-dak-package-and-release-orchestrator`  
**Target:** `wasm32-wasip1` · **ABI:** `dak-wasi-v1`

## Project contribution

- Input: WASM module and versioned manifest
- Input: Build-plan output path and compiler receipt
- Output: Verified .dak package
- Output: Reproducible SHA-256 artifact receipt

## Build and runtime boundary

- Build a WebAssembly 1.0 module and package it with the canonical `dak-exec pack` tool.
- Verify the produced artifact before it is published or scheduled.
- Do not invoke a shell to construct compiler, packer or runtime arguments.
- Keep host-specific APIs behind explicit adapters; do not embed native PE/ELF/Mach-O images.

Canonical format and tools: [DAK/formats/dak-exec](https://github.com/Ivan-VHS/DAK/tree/main/formats/dak-exec). This contract does not claim that a full native deployment adapter already exists.
