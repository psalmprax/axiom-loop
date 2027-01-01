#include <stdint.h>
#include <stddef.h>
// Independent direct traversal of set bits; no lookup or shared output buffers.
void affine_direct(const uint64_t *words, size_t count, const uint64_t *g,
                   unsigned rank, uint64_t base, uint64_t *out) {
    uint64_t mask = rank == 64 ? UINT64_MAX : ((UINT64_C(1)<<rank)-1);
    for(size_t i=0;i<count;i++) {
        uint64_t x=words[i]&mask, v=base;
        while(x) { unsigned j=__builtin_ctzll(x); v^=g[j]; x&=x-1; }
        out[i]=v;
    }
}
// Strong classical byte-table reference, independent of production NumPy LUT.
void affine_chunk(const uint64_t *words, size_t count, const uint64_t *g,
                  unsigned rank, uint64_t base, uint64_t *out) {
    uint64_t table[8][256];
    unsigned chunks=(rank+7)/8;
    for(unsigned c=0;c<chunks;c++) {
        table[c][0]=0;
        for(unsigned j=1;j<256;j++) {
            unsigned bit=__builtin_ctz(j), idx=c*8+bit;
            table[c][j]=table[c][j&(j-1)]^(idx<rank?g[idx]:0);
        }
    }
    for(size_t i=0;i<count;i++) {
        uint64_t v=base;
        for(unsigned c=0;c<chunks;c++) v^=table[c][(words[i]>>(c*8))&255];
        out[i]=v;
    }
}
// Prepared strong compact classical baseline. Independently generated lookup
// tables are reused; random tape uses the same compact layout as the candidate.
void affine_prepared(const void *src, size_t count, unsigned rank,
                     uint64_t base, uint64_t g0, unsigned kind,
                     const uint64_t *table, uint64_t *out) {
    if(rank==0) {for(size_t i=0;i<count;i++)out[i]=base;return;}
    if(rank==1) {
        const uint8_t *p=src;
        uint64_t codes[2]={base,base^g0};
        size_t i=0;
        for(;i+8<=count;i+=8) {
            uint8_t x=p[i/8];
            for(unsigned k=0;k<8;k++)out[i+k]=codes[(x>>k)&1];
        }
        for(;i<count;i++)out[i]=codes[(p[i/8]>>(i%8))&1];
        return;
    }
    uint64_t mask=rank==64?UINT64_MAX:(UINT64_C(1)<<rank)-1;
    for(size_t i=0;i<count;i++) {
        uint64_t x;
        if(rank<=8)x=((const uint8_t*)src)[i];
        else if(rank<=16)x=((const uint16_t*)src)[i];
        else if(rank<=32)x=((const uint32_t*)src)[i];
        else x=((const uint64_t*)src)[i];
        x&=mask;
        if(kind==1) out[i]=base^x;
        else if(kind==2)out[i]=base^table[x];
        else {
            uint64_t word=base;
            for(unsigned j=0;j<(rank+7)/8;j++)word^=table[j*256+((x>>(8*j))&255)];
            out[i]=word;
        }
    }
}
