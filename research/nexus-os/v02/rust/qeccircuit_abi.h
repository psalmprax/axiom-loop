#ifndef NX_QECCIRCUIT_ABI_H
#define NX_QECCIRCUIT_ABI_H
#include <stdint.h>
#include <stddef.h>
typedef struct { uint64_t opaque[35328]; } NxQecCircuitWorkspace;
typedef struct { uint64_t lo,hi; } NxQecCircuitWide;
typedef struct {
 uint32_t version,qubits,gates,measurements,detector_bits,logical_bits,locations,alts,states,syndromes,support,ideal_check_mask,selected_visits,dense_visits,selected_transitions,dense_transitions,grouped_terms,noisy_locations,reserved[2];
 NxQecCircuitWide denominator,failure;uint64_t mass_hash,decision_hash,source_hash,catalog_hash;
} NxQecCircuitReceipt;
_Static_assert(sizeof(NxQecCircuitWorkspace)==282624,"QEC circuit scratch ABI");
_Static_assert(sizeof(NxQecCircuitReceipt)==144,"QEC circuit receipt ABI");
_Static_assert(offsetof(NxQecCircuitReceipt,denominator)==80,"QEC circuit wide offset");
int32_t nx_qeccircuit_eval(const uint8_t* src,uint32_t len,NxQecCircuitWorkspace* work,uint32_t workbytes,NxQecCircuitReceipt* out,uint8_t* decisions,uint32_t dcap);
#endif
