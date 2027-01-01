# Builder-UPT Zig artifact guard

The Zig native boundary validates archive/package section extents before a
reader maps or consumes an artifact. It computes a checked exclusive end from
an offset and length and rejects out-of-file sections without wrapping.
Builder-UPT's existing Python pipeline remains the build orchestrator.

Compiler: Zig 0.17.1 (stable). Run `zig fmt --check build.zig src/root.zig`,
`zig build test` and `zig build`. The stable C ABI is in
`include/ivhs_builder_upt_zig.h`; the host retains ownership of file handles.
