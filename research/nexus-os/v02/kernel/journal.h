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
static int nx_record_valid(const NxRecord *r){
    if(r->magic!=NX_REC_MAGIC||r->identity!=NX_JOURNAL_ID||!r->seq||r->version!=2||r->seed!=42||r->target!=250000||r->done>r->target||r->counts[0]>r->done||r->counts[1]!=r->done-r->counts[0]||!r->rng)return 0;
    NxRecord copy=*r;copy.crc=0;return nx_crc(&copy,sizeof(copy))==r->crc;
}
#endif
