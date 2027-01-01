#ifndef NX_JOURNAL_H
#define NX_JOURNAL_H
#include "abi.h"
/* On dedicated disk only. Two sector slots, version+CRC, explicit flush. */
#define NX_DISK_MAGIC UINT64_C(0x324b53494458534e)
#define NX_REC_MAGIC UINT64_C(0x324c4e524a58534e)
#define NX_JOURNAL_ID UINT64_C(0x825c6236a21338d2)
typedef struct {
    uint64_t magic,identity,seq,target,done,rng,hash,counts[2],seed;
    uint32_t version,crc;
    uint8_t reserved[512-88];
} NxRecord;
_Static_assert(sizeof(NxRecord)==512,"checkpoint sector");
static uint32_t nx_crc(const void *p,size_t n){const uint8_t *b=p;uint32_t c=0xffffffffu;while(n--){c^=*b++;for(unsigned i=0;i<8;i++)c=(c>>1)^((0u-(c&1u))&0xedb88320u);}return ~c;}
/* The ABI-2 journal is intentionally bound to the streamed biased GHZ40
 * preset, seed 42. A CRC detects accidental damage but does not establish
 * semantic integrity. Replay the bounded prefix independently: the exact
 * cutoff is floor(2^32(2+sqrt(2))/4)=3665983897. Never trust a CRC-valid
 * record's counts, state or hash until they match the deterministic trace.
 * This is integrity of the supported preset, not arbitrary job recovery. */
static int nx_record_trace_valid(const NxRecord *r){
    uint64_t rng=r->seed,hash=UINT64_C(14695981039346656037),ones=0;
    for(uint64_t i=0;i<r->done;i++){
        rng^=rng>>12;rng^=rng<<25;rng^=rng>>27;
        unsigned bit=(rng*UINT64_C(2685821657736338717)>>32)>=UINT64_C(3665983897);
        ones+=bit;uint64_t word=bit?((UINT64_C(1)<<40)-1):0;
        hash=(hash^word)*UINT64_C(1099511628211);
    }
    return rng==r->rng&&hash==r->hash&&ones==r->counts[1];
}
static int nx_record_valid(const NxRecord *r){
    if(r->magic!=NX_REC_MAGIC||r->identity!=NX_JOURNAL_ID||!r->seq||r->version!=2||r->seed!=42||r->target!=250000||r->done>r->target||r->counts[0]>r->done||r->counts[1]!=r->done-r->counts[0]||!r->rng)return 0;
    NxRecord copy=*r;copy.crc=0;if(nx_crc(&copy,sizeof(copy))!=r->crc)return 0;
    for(unsigned i=0;i<sizeof(r->reserved);i++)if(r->reserved[i])return 0;
    return nx_record_trace_valid(r);
}
#endif
