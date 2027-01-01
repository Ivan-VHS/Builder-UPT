#ifndef IVHS_BUILDER_UPT_ZIG_H
#define IVHS_BUILDER_UPT_ZIG_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* ABI v1: 0 success, 1 null output, 2 invalid or out-of-bounds extent. */
uint32_t ivhs_builder_upt_zig_abi_version(void);
uint8_t ivhs_builder_upt_validate_artifact_extent(uint64_t offset, uint64_t length, uint64_t artifact_size, uint64_t *out_end);
#ifdef __cplusplus
}
#endif
#endif
