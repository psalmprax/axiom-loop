#ifndef NEXUS_ABI_H
#define NEXUS_ABI_H
#include <stdint.h>
#include <stddef.h>
#define NX_ABI 2u
#define NX_USER_BASE UINT64_C(0x0000004000000000)
#define NX_USER_DATA (NX_USER_BASE+UINT64_C(0x10000))
#define NX_USER_STACK (NX_USER_BASE+UINT64_C(0x30000))
#define NX_MAX_GATES 64u
#define NX_OUTCOMES 32u
#define NX_BATCH 4096u
#define NX_LIMIT UINT64_C(25000000)
#define NX_KIND_SPARSE 5u
#define NX_SEED UINT64_C(0x9e3779b97f4a7c15)
typedef enum { NX_H=1,NX_X,NX_Y,NX_Z,NX_S,NX_SDG,NX_T,NX_TDG,NX_CX,NX_CZ,NX_SWAP,NX_CCX,NX_CCZ } NxOp;
typedef struct { uint8_t op,a,b,c; } NxGate;
typedef struct { int64_t a,b; } NxProb; /* (a+b*sqrt(2))/2^exp */
typedef struct {
    uint32_t abi,kind,width,ngates,exp,outcomes,status,pad;
    uint64_t target,done,seed,rng,hash,cookie;
    NxGate gates[NX_MAX_GATES];
    NxProb probs[NX_OUTCOMES];
    uint64_t counts[NX_OUTCOMES];
} NxJob;
_Static_assert(sizeof(NxJob)<4096,"job fits isolated data page");
/* kind 0=small exact terminal distribution; 1=validated wide biased GHZ;
 * 2=validated wide unbiased GHZ; 3/4=explicit protection probes only;
 * 5=Rust exact sparse distribution: sorted nonzero labels, <=64 qubits, <=32 support. */
int nx_step(NxJob *j);
/* Trusted user-buffers ABI. labels/probs each have NX_OUTCOMES entries. */
int nx_sparse_distribution(uint32_t width,uint32_t ngates,const NxGate *gates,
                           NxProb *probs,uint64_t *labels,uint32_t *exp,uint32_t *outcomes);
#endif
