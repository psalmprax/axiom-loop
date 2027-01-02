#include <assert.h>
#include <stdio.h>
#include "net_mmio_policy.h"
int main(void){
    const uint64_t a=0xfebc0000,sz=NX_E1000_MMIO_SPAN,full=NX_NET_PHYS_LIMIT;
    NxMmioDescriptor m[]={{.type=7,.physical=0,.pages=0x10000},{.type=11,.physical=a,.pages=32}};
    assert(nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],0,0));
    m[1].type=0;assert(nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],0,0));
    const unsigned reject[]={1,2,3,4,5,6,7,8,9,10,12,13,14};
    for(unsigned i=0;i<sizeof reject/sizeof reject[0];i++){m[1].type=reject[i];assert(!nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],0,0));}
    m[1].type=11;
    assert(!nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],a+4096,4096));
    assert(!nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],UINT64_MAX-1,4));
    assert(!nx_mmio_policy(a+1,sz,m,sizeof m,sizeof m[0],0,0));
    assert(!nx_mmio_policy(a,4096,m,sizeof m,sizeof m[0],0,0));
    assert(!nx_mmio_policy(0x70000000,sz,m,sizeof m,sizeof m[0],0,0));
    assert(!nx_mmio_policy(full,sz,m,sizeof m,sizeof m[0],0,0));
    assert(!nx_mmio_policy(a,sz,m,sizeof m-1,sizeof m[0],0,0));
    assert(!nx_mmio_policy(a,sz,m,sizeof m,16,0,0));
    m[1].physical=UINT64_MAX-10;m[1].pages=1;
    assert(!nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],0,0));
    m[1].physical=a+sz;m[1].pages=32;
    assert(nx_mmio_policy(a,sz,m,sizeof m,sizeof m[0],a+sz,sz));
    for(unsigned i=0;i<8;i++){
        uint64_t pat=UINT64_C(0x0606060606060606)&~(UINT64_C(255)<<(8*i)),f=0;
        assert(nx_mmio_pat_bits(pat,&f)&&f==((i&1?8u:0)|(i&2?16u:0)|(i&4?128u:0)));
    }
    uint64_t f=99;assert(!nx_mmio_pat_bits(UINT64_C(0x0707070707070707),&f)&&f==99);
    puts("R15 safe MMIO aperture policy: 8 exact PAT indices, RAM overlap, overflow/alignment/framebuffer and malformed map controls PASS.");
}
