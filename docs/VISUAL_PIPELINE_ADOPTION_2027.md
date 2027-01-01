# Visual Pipeline Adoption — Builder-UPT

**Role:** reproducible asset builds, content validation, packaging and release provenance.

## Adopted work

- Discover asset-build toolchains and pin generator, texture compiler, shader compiler, image/video encoder and profile versions.
- Add manifest-driven build steps for sprite atlases, texture maps, material libraries, LUT bundles, shader variants, thumbnails and trailer outputs.
- Validate image dimensions, alpha, color space, mip/edge extrusion, atlas bounds, naming, duplicate IDs, source hashes and declared license.
- Cache only by complete input/tool/configuration hashes; preserve deterministic output and explain cache misses.
- Package feature manifests and quality-tier fallbacks beside generated assets. Keep platform-specific GPU binaries in separate, correctly signed bundles.
- Produce SBOM/provenance receipts and content hashes; fail when required source assets or licenses are absent.

## Acceptance gates

1. Clean builds and cached builds agree on artifact hashes where deterministic output is promised.
2. Missing optional tools produce a clear skipped status, never a false success.
3. Build steps are bounded, path-safe and reviewable before execution.
4. Every packaged asset can be traced to source, generator and license.
5. Cross-platform bundles declare supported targets and minimum runtime capabilities.
