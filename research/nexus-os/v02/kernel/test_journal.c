/* Hosted deterministic negative controls for ABI-2 journal recovery. */
#include "journal.h"
#include <assert.h>
#include <stdio.h>
static void seal(NxRecord *r){r->crc=0;r->crc=nx_crc(r,sizeof(*r));}
static NxRecord prefix(unsigned n){
    NxRecord r={.magic=NX_REC_MAGIC,.identity=NX_JOURNAL_ID,.seq=1,.target=250000,.done=n,.rng=42,.hash=UINT64_C(14695981039346656037),.seed=42,.version=2};
    /* Independent reference cutoff and direct xorshift trace. */
    for(unsigned i=0;i<n;i++){
        uint64_t x=r.rng;x^=x>>12;x^=x<<25;x^=x>>27;r.rng=x;
        unsigned bit=x*UINT64_C(2685821657736338717)>>32>=3665983897u;
        r.counts[bit]++;r.hash=(r.hash^(bit?UINT64_C(0xffffffffff):0))*UINT64_C(1099511628211);
    }
    seal(&r);return r;
}
int main(void){
    const unsigned ns[]={0,1,4096,250000};
    for(unsigned i=0;i<sizeof(ns)/sizeof(ns[0]);i++){
        NxRecord r=prefix(ns[i]);assert(nx_record_valid(&r));
        r.hash^=1;assert(!nx_record_valid(&r));seal(&r);assert(!nx_record_valid(&r));
        r=prefix(ns[i]);r.rng^=1;seal(&r);assert(!nx_record_valid(&r));
        r=prefix(ns[i]);r.reserved[2]=1;seal(&r);assert(!nx_record_valid(&r));
    }
    NxRecord r=prefix(250000);assert(r.counts[0]==213657&&r.counts[1]==36343&&r.hash==UINT64_C(485772804975021846));
    r.counts[0]++;r.counts[1]--;seal(&r);assert(!nx_record_valid(&r));
    puts("ABI-2 journal prefix and CRC-valid tamper controls passed");return 0;
}
