#ifndef REFACTOR_KERNEL_H
#define REFACTOR_KERNEL_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t left;
    uint32_t right;
    uint64_t support;
} refactor_pair_count_v1;

typedef struct {
    refactor_pair_count_v1 *items;
    size_t len;
} refactor_pair_buffer_v1;

uint32_t refactor_kernel_abi_version_v1(void);

/* Keys are indices into kinds (0=file, 1=symbol), arranged by event.
 * Offsets contain the initial zero and final keys_len and delimit events
 * of at most 100 keys. Caller sorts each event lexicographically by label.
 * Returns 0 on success; 1 for invalid input. Release a successful output once
 * with refactor_free_pairs_v1. Storage is owned by the Rust kernel. */
int32_t refactor_count_pairs_v1(const uint32_t *keys, size_t keys_len,
                               const size_t *offsets, size_t offsets_len,
                               const uint8_t *kinds, size_t kinds_len,
                               refactor_pair_buffer_v1 *output);
void refactor_free_pairs_v1(refactor_pair_count_v1 *items, size_t len);

#ifdef __cplusplus
}
#endif
#endif
