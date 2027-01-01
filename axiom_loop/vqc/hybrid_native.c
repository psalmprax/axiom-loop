/* Exact integer classification only; ambiguous dyadic bins are returned to
 * the algebraic Python verifier for additional random-bit refinement. */
#include <stdint.h>
#include <stddef.h>
size_t vqc_classify(const uint64_t *tape, size_t count,
                    const uint64_t *cuts, const uint8_t *aligned,
                    const uint64_t *words, size_t ncuts, uint64_t *out,
                    uint32_t *ambiguous) {
    size_t nbad=0;
    if(ncuts==1) {
        uint64_t cut=cuts[0],a=words[0],b=words[1];
        for(size_t i=0;i<count;i++) {
            uint64_t x=tape[i];
            out[i]=a^((UINT64_C(0)-(x>=cut))&(a^b));
            if(!aligned[0] && x==cut) ambiguous[nbad++]=(uint32_t)i;
        }
    } else {
        for(size_t i=0;i<count;i++) {
            uint64_t x=tape[i];size_t lo=0,hi=ncuts;
            while(lo<hi) {
                size_t mid=lo+(hi-lo)/2;
                if(x>=cuts[mid])lo=mid+1;else hi=mid;
            }
            out[i]=words[lo];
            for(size_t j=lo;j && cuts[j-1]==x;--j) {
                if(!aligned[j-1]) {ambiguous[nbad++]=(uint32_t)i;break;}
            }
        }
    }
    return nbad;
}
/* Prefix index narrows exact comparison to the CDF cuts intersecting a
 * 12-bit bucket. A heavy bucket still uses binary search (not linear scan).
 * No approximate probabilities or discarded categories. */
size_t vqc_classify_prefix(const uint64_t *tape,size_t count,
     const uint64_t *cuts,const uint8_t *aligned,const uint64_t *words,
     const uint16_t *prefix,uint64_t *out,uint32_t *ambiguous) {
    size_t nbad=0;
    for(size_t i=0;i<count;i++) {
        uint64_t x=tape[i];unsigned k=(unsigned)(x>>52);
        unsigned lo=prefix[k],hi=prefix[k+1];
        while(lo<hi) {
            unsigned mid=lo+(hi-lo)/2;
            if(x>=cuts[mid])lo=mid+1;else hi=mid;
        }
        out[i]=words[lo];
        for(unsigned j=lo;j && cuts[j-1]==x;--j) {
            if(!aligned[j-1]) {ambiguous[nbad++]=(uint32_t)i;break;}
        }
    }
    return nbad;
}
