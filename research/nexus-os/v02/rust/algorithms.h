#ifndef NX_ALGORITHMS_H
#define NX_ALGORITHMS_H
#include <stddef.h>
#include <stdint.h>
typedef struct {uint32_t version,kind,count,reserved;int64_t values[16];} NxAlgorithmResult;
_Static_assert(sizeof(NxAlgorithmResult)==144,"algorithm result ABI");
uint32_t nx_eval_algorithm(const uint8_t*,size_t,NxAlgorithmResult*);
#endif
