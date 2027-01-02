#ifndef NX_DYNAMIC_QUANTUM_H
#define NX_DYNAMIC_QUANTUM_H
#include <stddef.h>
#include <stdint.h>
typedef struct {
 uint32_t version,qubits,measurements,operations;
 uint64_t denominator,numerators[16];
} NxDynamicQuantumResult;
uint32_t nx_eval_dynamic_quantum(const uint8_t *src,size_t len,NxDynamicQuantumResult *out);
#endif
