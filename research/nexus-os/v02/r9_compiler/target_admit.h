#ifndef NX_TARGET_ADMIT_H
#define NX_TARGET_ADMIT_H
#include <stdint.h>
typedef struct { uint8_t op,a,b,c; } nx_target_gate;
typedef struct { uint32_t width,gates,depth,interactions; } nx_target_report;
/* Gate IDs match existing NEXUS compiler: H=1,X=2,Y=3,Z=4,S=5,SDG=6,
 * T=7,TDG=8,CX=9,CZ=10,SWAP=11,CCX=12,CCZ=13.
 * Return 0 admitted, -1 shape, -2 resource, -3 unsupported operation,
 * -4 pointer. Host independently certifies signed quantum equivalence.
 */
int32_t nx_target_admit(uint32_t width,const nx_target_gate *g,uint32_t ng,
 const nx_target_gate *allowed,uint32_t na,uint32_t max_gates,uint32_t max_depth,
 nx_target_report *out);
#endif
