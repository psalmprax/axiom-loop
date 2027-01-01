/* C99 contiguous-page fused kernels. Caller supplies validated pointers and size.
 * The check is read-only so the runtime can validate every page before mutation. */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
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
/* Four independent accumulators avoid a serial dependency on a common label. */
int vqc_count_labels(const uint8_t *state,size_t n,uint64_t *hist) {
    uint64_t acc[4][11]={{0}};
    size_t i=0;
    for(;i+4<=n;i+=4) {
        uint8_t a=state[i],b=state[i+1],c=state[i+2],d=state[i+3];
        if(a>10||b>10||c>10||d>10)return 0;
        acc[0][a]++;acc[1][b]++;acc[2][c]++;acc[3][d]++;
    }
    for(;i<n;i++){uint8_t a=state[i];if(a>10)return 0;acc[0][a]++;}
    for(i=0;i<11;i++)hist[i]=acc[0][i]+acc[1][i]+acc[2][i]+acc[3][i];
    return 1;
}
int vqc_unpack_binary(const uint8_t *bits,size_t offset,size_t n,uint8_t c0,uint8_t c1,uint8_t *out) {
    if(c0>=6||c1>=6)return 0;
    uint8_t table[256][8];
    for(size_t b=0;b<256;b++)for(size_t k=0;k<8;k++)table[b][k]=((b>>k)&1)?c1:c0;
    size_t i=0;
    while(i<n && ((offset+i)&7)){size_t j=offset+i;out[i]=table[bits[j>>3]][j&7];++i;}
    for(;i+8<=n;i+=8)memcpy(out+i,table[bits[(offset+i)>>3]],8);
    for(;i<n;i++){size_t j=offset+i;out[i]=table[bits[j>>3]][j&7];}
    return 1;
}
/* Fully materialize runs. Bounds are end offsets, relative to the lease.
 * Verify coverage first, including alignment of Bell run length. */
int vqc_expand_runs(const uint64_t *ends,const uint8_t *codes,size_t runs,size_t offset,size_t n,uint8_t *out) {
    if(!runs || offset>ends[runs-1] || n>ends[runs-1]-offset)return 0;
    uint64_t prev=0;
    for(size_t i=0;i<runs;i++){
        if(ends[i]<=prev||codes[i]>9||(codes[i]>=6&&((ends[i]-prev)&1)))return 0;
        prev=ends[i];
    }
    prev=0;
    for(size_t i=0;i<runs;i++){
        size_t a=prev>offset?prev:offset,b=ends[i]<offset+n?ends[i]:offset+n;
        if(a<b){
            uint8_t *dst=out+(a-offset),c=codes[i];
            if(c<6)memset(dst,c,b-a);
            else for(size_t j=a;j<b;j++)out[j-offset]=((j-prev)&1)?10:c;
        }
        prev=ends[i];
        if(prev>=offset+n)break;
    }
    return 1;
}
