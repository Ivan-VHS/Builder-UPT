# Release checklist

## Before creating a tag

- [ ] Review the project manifest and every command argv.
- [ ] Confirm target maturity and supported platform/architecture.
- [ ] Run `python -m compileall -q builder_upt desktop packaging`.
- [ ] Run `python -m pytest`.
- [ ] Run the checked-in CMake integration example through `builder-upt build examples --yes`.
- [ ] Review success/failure receipt behavior and expected-artifact hashes.
- [ ] Check package exclusions, ZIP integrity, and SHA-256 output.
- [ ] Update `VERSION`, package metadata, `CHANGELOG.md`, and docs together.

## On native CI runners

- [ ] Verify Windows x64 GUI EXE and CLI EXE start.
- [ ] Build Inno Setup installer and test install, launch, upgrade, and uninstall on a clean Windows VM.
- [ ] Verify Linux standalone app and CLI launch on a supported baseline distribution.
- [ ] Verify macOS app bundle and CLI launch on a clean supported macOS host.
- [ ] Inspect all checksums and draft release assets.
- [ ] Run dependency, license, secret, and security scans; add SBOM/provenance evidence when configured.

## Publish gate

- [ ] Authenticode/Apple signing and macOS notarization are configured and verified where required.
- [ ] Required clean-machine checks are complete.
- [ ] No output is marked DONE based only on the presence of a script or workflow.
- [ ] Review and publish the draft GitHub Release manually.

MSI/MSIX, notarized macOS installer, Linux AppImage/DEB/RPM/Flatpak, mobile, WASM, Docker, remote builders, auto-update, and package-manager publishing are not currently certified.
