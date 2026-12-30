# Validation report — 2026-12-28 · Builder-UPT 1.1.0

## Follow-up changes — 2026-12-30

The following code and regression tests were committed after this report's original Linux validation:

- Exclusive output-cache locking and a same-cache concurrent-build regression test.
- Process-tree tests updated to the current streaming executor API.
- Reproducible ZIP metadata and recursive checksum verification tests.
- Exact package inventory, size and SHA-256 verification.

**Status:** GitHub Actions was triggered for the new revision, but its result had not completed when this report was updated. The original 38-pass result below belongs to the 2026-12-28 revision and must not be read as evidence for these follow-up changes.

Environment: Python 3.13.5, Linux x86_64, CMake 3.31.6, GNU C++ 14.2.0, Tk under Xvfb. Cargo was not available.

- `python -m compileall -q builder_upt desktop packaging`: passed.
- `python -m pytest -q`: 38 passed.
- `python -m builder_upt.cli --version`: reported 1.1.0.
- `python -m builder_upt.cli doctor`: completed.
- Example CMake project detection and plan validation: passed.
- Example CMake Release configure + compile through the Builder-UPT executor: passed.
- Live console output was verified in the execution callback.
- Timeout and nonzero-exit paths were verified to write failed receipts.
- CMake output was written to `/home/oai/.cache/Builder-UPT/builds/examples-20a9a9ac13`, outside the source tree.
- Tk GUI was instantiated under Xvfb; project open, manifest loading, target display and plan validation passed.
- Updated GUI screenshot: `dist/Builder-UPT-1.1.0-GUI.png`.
- Portable source ZIP and SHA-256 checksums are generated after the final validation run.

Not validated in this Linux environment: Windows GUI runtime / `.exe` / Inno Setup installer, macOS native app launch, signing/notarization, Linux system package formats, ARM64, Cargo/Rust, and remote GitHub Actions execution. Native Windows/macOS outputs require their respective runners. The release workflow creates a draft release for manual validation; no stable publication is claimed by this local report.
