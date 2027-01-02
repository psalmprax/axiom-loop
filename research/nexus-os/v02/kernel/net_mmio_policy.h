#ifndef NX_NET_MMIO_POLICY_H
#define NX_NET_MMIO_POLICY_H
#include <stdint.h>
#include <stddef.h>
/* Only a known kernel driver requests this exact E1000 register aperture.
 * EFI map holes and Reserved/MMIO ranges above 2GiB are eligible. Any
 * overlap with RAM (including runtime/boot services, ACPI, framebuffer)
 * is rejected, not remapped. No general user MMIO capability is granted. */
#define NX_E1000_MMIO_SPAN UINT64_C(131072)
#define NX_NET_PHYS_LIMIT UINT64_C(0x100000000)
typedef struct {uint32_t type,pad;uint64_t physical,virtual_addr,pages,attributes;} NxMmioDescriptor;
_Static_assert(sizeof(NxMmioDescriptor)==40,"EFI descriptor layout");
static int nx_mmio_policy(uint64_t base,uint64_t span,const void*map,uint64_t bytes,uint64_t stride,uint64_t fb,uint64_t fbsize){
    if(span!=NX_E1000_MMIO_SPAN||base<UINT64_C(0x80000000)||base%span||
       base>=NX_NET_PHYS_LIMIT||span>NX_NET_PHYS_LIMIT-base||!map||
       !bytes||stride<sizeof(NxMmioDescriptor)||stride%8||bytes%stride||((uintptr_t)map)%8)return 0;
    uint64_t end=base+span;
    if(fbsize&&(fb>UINT64_MAX-fbsize||(base<fb+fbsize&&end>fb)))return 0;
    for(uint64_t off=0;off<bytes;off+=stride){
        const NxMmioDescriptor*d=(const void*)((const uint8_t*)map+off);
        if(d->pages>(UINT64_MAX-d->physical)/4096)return 0;
        uint64_t hi=d->physical+d->pages*4096u;
        if(d->pages&&base<hi&&end>d->physical&&d->type!=0&&d->type!=11)return 0;
    }
    return 1;
}
/* Page-size 4KiB PAT selector bits. Require actual UC (type zero), not UC-,
 * and never rewrite the firmware's IA32_PAT register. */
static int nx_mmio_pat_bits(uint64_t pat,uint64_t*flags){
    if(!flags)return 0;
    for(unsigned i=0;i<8;i++)if(((pat>>(8*i))&255u)==0){
        *flags=((i&1u)?UINT64_C(8):0)|((i&2u)?UINT64_C(16):0)|((i&4u)?UINT64_C(128):0);
        return 1;
    }
    return 0;
}
#endif
