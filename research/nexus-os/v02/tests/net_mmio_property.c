#include "net_mmio_policy.h"
int verify_policy(uint64_t base,uint64_t span,const void *map,uint64_t bytes,uint64_t stride,uint64_t fb,uint64_t fbsize) {
  return nx_mmio_policy(base,span,map,bytes,stride,fb,fbsize);
}
int verify_pat(uint64_t val,uint64_t *bits) {return nx_mmio_pat_bits(val,bits);}
