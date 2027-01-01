/* C99 contiguous-page fused kernels. Caller supplies validated pointers and size.
 * The check is read-only so the runtime can validate every page before mutation. */
#include <stddef.h>
#include <stdint.h>
int vqc_check_product(const uint32_t *generation,const uint32_t *owner,const uint8_t *state,
                      size_t n,uint32_t expected_generation,uint32_t expected_owner) {
    for(size_t i=0;i<n;++i)
        if(generation[i]!=expected_generation||owner[i]!=expected_owner||state[i]>=6) return 0;
    return 1;
}
int vqc_apply_product(uint8_t *state,size_t n,const uint8_t *table) {
    for(size_t i=0;i<n;++i) {
        if(state[i]>=6) return 0;
        state[i]=table[state[i]];
    }
    return 1;
}
