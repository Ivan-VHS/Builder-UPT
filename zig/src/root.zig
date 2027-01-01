const std = @import("std");

export fn ivhs_builder_upt_zig_abi_version() callconv(.c) u32 {
    return 1;
}

/// Validates a half-open artifact section against the containing file size.
/// Status: 0 success, 1 null output, 2 invalid or out-of-bounds extent.
export fn ivhs_builder_upt_validate_artifact_extent(
    offset: u64,
    length: u64,
    artifact_size: u64,
    out_end: ?*u64,
) callconv(.c) u8 {
    const destination = out_end orelse return 1;
    if (offset > artifact_size) return 2;
    if (length > artifact_size - offset) return 2;
    destination.* = offset + length;
    return 0;
}

test "artifact extent returns an exclusive end for a valid section" {
    var end: u64 = 0;
    try std.testing.expectEqual(@as(u8, 0), ivhs_builder_upt_validate_artifact_extent(4096, 1024, 8192, &end));
    try std.testing.expectEqual(@as(u64, 5120), end);
}

test "artifact extent rejects invalid sections before addition" {
    var end: u64 = 0;
    try std.testing.expectEqual(@as(u8, 2), ivhs_builder_upt_validate_artifact_extent(8190, 4, 8192, &end));
    try std.testing.expectEqual(@as(u8, 2), ivhs_builder_upt_validate_artifact_extent(std.math.maxInt(u64), 1, std.math.maxInt(u64), &end));
    try std.testing.expectEqual(@as(u8, 1), ivhs_builder_upt_validate_artifact_extent(0, 0, 0, null));
}
