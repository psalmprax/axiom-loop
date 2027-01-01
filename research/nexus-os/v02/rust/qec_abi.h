#ifndef NEXUS_QEC_ABI_H
#define NEXUS_QEC_ABI_H
#include <stdint.h>
#include <stddef.h>
/* Exact, bounded categorical parity model. All used pointer regions must be
 * initialized, accessible, disjoint, correctly aligned; caller checks status
 * before consuming outputs. Omitted per-location mass is identity. */
typedef struct { uint32_t offset, len; uint64_t denominator; } NxQecLocation;
typedef struct { uint32_t mask, reserved; uint64_t weight; } NxQecAlternative;
typedef struct { uint64_t lo, hi; } NxQecWide;
typedef struct {
    NxQecWide denominator, failure;
    uint32_t support, transitions, state_visits, grouped_terms;
} NxQecResult;
_Static_assert(sizeof(NxQecLocation)==16,"QEC location ABI");
_Static_assert(sizeof(NxQecAlternative)==16,"QEC alternative ABI");
_Static_assert(sizeof(NxQecWide)==16,"QEC wide ABI");
_Static_assert(sizeof(NxQecResult)==48,"QEC result ABI");
_Static_assert(offsetof(NxQecResult,state_visits)==40,"QEC counters ABI");
#define NX_QEC_ARGS uint32_t detector_bits, uint32_t logical_bits, \
 const NxQecLocation *locations, uint32_t locations_len, \
 const NxQecAlternative *alts, uint32_t alts_len, \
 NxQecWide *scratch, uint32_t scratch_len, uint8_t *decisions, \
 uint32_t decisions_len, NxQecResult *result
int32_t nx_qec_exact(NX_QEC_ARGS);       /* adaptive admission */
int32_t nx_qec_exact_dense(NX_QEC_ARGS); /* incumbent reference */
int32_t nx_qec_exact_span(NX_QEC_ARGS);  /* optional raw prefix-span candidate */
#undef NX_QEC_ARGS
#endif
