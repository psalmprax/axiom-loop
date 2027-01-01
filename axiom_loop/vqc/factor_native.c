/* One-pass sampling of admitted affine plans. No randomness is generated here. */
#include <stdint.h>
#include <stddef.h>
void vqc_affine_sample(const uint64_t *tape, size_t count, uint64_t base,
                       unsigned rank, unsigned mode, uint64_t generator,
                       const uint64_t *tables, uint64_t *out) {
    if(mode==0) { for(size_t i=0;i<count;i++) out[i]=base; return; }
    uint64_t mask=rank==64?UINT64_MAX:((UINT64_C(1)<<rank)-1);
    if(mode==1) {
        for(size_t i=0;i<count;i++) out[i]=(tape[i]&mask)^base;
    } else if(mode==2) {
        for(size_t i=0;i<count;i++) out[i]=base^((UINT64_C(0)-(tape[i]&1))&generator);
    } else if(mode==3) {
        for(size_t i=0;i<count;i++) out[i]=base^tables[tape[i]&mask];
    } else {
        unsigned chunks=(rank+7)/8;
        for(size_t i=0;i<count;i++) {
            uint64_t x=tape[i]&mask, v=base;
            for(unsigned c=0;c<chunks;c++) {
                v^=tables[c*256+(x&255)]; x>>=8;
            }
            out[i]=v;
        }
    }
}
/* Compact independent random tape. Dispatch outside hot loops. */
#define IDENTITY(T) do { const T *p=tape; for(size_t i=0;i<count;i++) out[i]=base^((uint64_t)p[i]&mask); } while(0)
#define LOOKUP(T) do { const T *p=tape; for(size_t i=0;i<count;i++) out[i]=base^tables[(uint64_t)p[i]&mask]; } while(0)
#define CHUNK(T,K) do { const T *p=tape; for(size_t i=0;i<count;i++) { uint64_t x=(uint64_t)p[i]&mask,v=base; for(unsigned j=0;j<K;j++){v^=tables[j*256+(x&255)];x>>=8;} out[i]=v; } } while(0)
void vqc_affine_compact(const void *tape, size_t count, uint64_t base,
                        unsigned rank, unsigned mode, uint64_t generator,
                        const uint64_t *tables, uint64_t *out) {
    if(mode==0) { for(size_t i=0;i<count;i++) out[i]=base; return; }
    if(rank==1) {
        const uint8_t *t=tape;
        uint64_t codes[2]={base,base^generator};
        size_t i=0;
        for(;i+8<=count;i+=8) {
            uint8_t x=t[i/8];
            for(unsigned k=0;k<8;k++)out[i+k]=codes[(x>>k)&1];
        }
        for(;i<count;i++)out[i]=codes[(t[i/8]>>(i%8))&1];
        return;
    }
    uint64_t mask=rank==64?UINT64_MAX:((UINT64_C(1)<<rank)-1);
    if(mode==1) {
        if(rank<=8) IDENTITY(uint8_t);
        else if(rank<=16) IDENTITY(uint16_t);
        else if(rank<=32) IDENTITY(uint32_t);
        else IDENTITY(uint64_t);
    } else if(mode==3) {
        if(rank<=8) LOOKUP(uint8_t);
        else LOOKUP(uint16_t);
    } else {
        switch((rank+7)/8) {
            case 2: CHUNK(uint16_t,2); break;
            case 3: CHUNK(uint32_t,3); break;
            case 4: CHUNK(uint32_t,4); break;
            case 5: CHUNK(uint64_t,5); break;
            case 6: CHUNK(uint64_t,6); break;
            case 7: CHUNK(uint64_t,7); break;
            case 8: CHUNK(uint64_t,8); break;
        }
    }
}
#undef IDENTITY
#undef LOOKUP
#undef CHUNK
