#ifndef NX_QECMODEL_ABI_H
#define NX_QECMODEL_ABI_H
#include <stdint.h>
#include <stddef.h>
/* Must be allocated outside the kernel stack. Opaque, 8-byte aligned. */
typedef struct { uint64_t opaque[33920]; } NxQecModelWorkspace;
typedef struct { uint64_t lo,hi; } NxQecModelWide;
typedef struct {
 uint32_t version,detector_bits,logical_bits,locations,alts,states,syndromes,support;
 uint32_t selected_visits,dense_visits,selected_transitions,dense_transitions,grouped_terms,reserved[3];
 NxQecModelWide denominator,failure;
 uint64_t mass_hash,decision_hash,source_hash;
} NxQecModelReceipt;
_Static_assert(sizeof(NxQecModelWorkspace)==271360,"QEC model scratch ABI");
_Static_assert(sizeof(NxQecModelReceipt)==120,"QEC model receipt ABI");
_Static_assert(offsetof(NxQecModelReceipt,denominator)==64,"QEC model wide offset");
int32_t nx_qecmodel_eval(const uint8_t* src,uint32_t len,NxQecModelWorkspace* work,uint32_t workbytes,NxQecModelReceipt* out,uint8_t* decisions,uint32_t dcap);
#endif
