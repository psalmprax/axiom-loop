#include "hardware.h"
#include <stddef.h>
static void hzero(void *p,size_t n){uint8_t *b=(uint8_t*)p;while(n--)*b++=0;}
static void unpack(char *p,uint32_t x){for(unsigned i=0;i<4;i++){uint8_t c=(uint8_t)(x>>(8u*i));p[i]=(char)((c>=32u&&c<=126u)?c:'?');}}
static void enqueue(uint8_t n,uint8_t visited[256],uint8_t queue[32],uint32_t *tail,uint32_t *flags){
    if(visited[n])return;
    if(*tail>=32){*flags|=NX_HW_PCI_SCAN_CAPPED;return;}
    visited[n]=1;queue[(*tail)++]=n;
}
int nx_hardware_probe_with(NxHardwareInventory *out,NxHwCpuid query,NxHwXgetbv xgetbv,NxHwPciRead pci,void *ctx){
    if(!out||!query)return 0;
    hzero(out,sizeof(*out));out->version=NX_HW_VERSION;
    uint32_t a[4];query(0,0,a,ctx);out->max_standard_leaf=a[0];
    unpack(out->cpu_vendor,a[1]);unpack(out->cpu_vendor+4,a[3]);unpack(out->cpu_vendor+8,a[2]);
    if(out->max_standard_leaf>=1){
        query(1,0,a,ctx);
        if(a[3]&(UINT32_C(1)<<26))out->flags|=NX_HW_SSE2;
        if(a[2]&(UINT32_C(1)<<28))out->flags|=NX_HW_AVX;
        if(a[2]&(UINT32_C(1)<<27))out->flags|=NX_HW_OSXSAVE;
        if(a[2]&(UINT32_C(1)<<31))out->flags|=NX_HW_HYPERVISOR;
        out->logical_per_package_hint=(a[1]>>16)&255u;
    }
    if(out->max_standard_leaf>=7){
        query(7,0,a,ctx);if(a[1]&(UINT32_C(1)<<5))out->flags|=NX_HW_AVX2;
    }
    if((out->flags&(NX_HW_AVX|NX_HW_OSXSAVE))==(NX_HW_AVX|NX_HW_OSXSAVE) && xgetbv && (xgetbv(ctx)&6u)==6u)
        out->flags|=NX_HW_XSTATE_AVX_ENABLED;
    if(out->flags&NX_HW_HYPERVISOR){
        query(UINT32_C(0x40000000),0,a,ctx);
        if(a[0]>=UINT32_C(0x40000000)&&a[0]<=UINT32_C(0x4000ffff)){
            unpack(out->hypervisor_vendor,a[1]);unpack(out->hypervisor_vendor+4,a[2]);unpack(out->hypervisor_vendor+8,a[3]);
        }
    }
    query(UINT32_C(0x80000000),0,a,ctx);
    if(a[0]>=UINT32_C(0x80000000)&&a[0]<=UINT32_C(0x8000ffff))out->max_extended_leaf=a[0];
    if(out->max_extended_leaf>=UINT32_C(0x80000001)){
        query(UINT32_C(0x80000001),0,a,ctx);if(a[3]&(UINT32_C(1)<<20))out->flags|=NX_HW_NX;
    }
    if(out->max_extended_leaf>=UINT32_C(0x80000008)){
        query(UINT32_C(0x80000008),0,a,ctx);out->physical_address_bits=a[0]&255u;out->virtual_address_bits=(a[0]>>8)&255u;
    }
    if(!pci)return 1;
    uint8_t seen[256],queue[32];hzero(seen,sizeof(seen));uint32_t tail=0;
    enqueue(0,seen,queue,&tail,&out->flags);
    for(uint32_t q=0;q<tail;q++){
        uint8_t bus=queue[q];out->pci_buses_scanned++;
        for(uint8_t dev=0;dev<32;dev++){
            uint32_t id0=pci(bus,dev,0,0,ctx);
            if((id0&65535u)==65535u || (id0&65535u)==0u)continue;
            uint32_t h0=pci(bus,dev,0,12,ctx);unsigned functions=(h0&(UINT32_C(1)<<23))?8u:1u;
            for(uint8_t f=0;f<functions;f++){
                uint32_t id=f?pci(bus,dev,f,0,ctx):id0;
                if((id&65535u)==65535u || (id&65535u)==0u)continue;
                uint32_t cl=pci(bus,dev,f,8,ctx),hd=f?pci(bus,dev,f,12,ctx):h0;out->flags|=NX_HW_PCI_PRESENT;out->pci_devices_found++;
                if(out->pci_devices_retained<NX_HW_MAX_DEVICES){
                    NxHwPciDevice *p=&out->pci[out->pci_devices_retained++];
                    p->vendor_id=(uint16_t)id;p->device_id=(uint16_t)(id>>16);p->bus=bus;p->device=dev;p->function=f;
                    p->revision=(uint8_t)cl;p->prog_if=(uint8_t)(cl>>8);p->subclass=(uint8_t)(cl>>16);p->class_code=(uint8_t)(cl>>24);p->header_type=(uint8_t)((hd>>16)&127u);
                } else out->flags|=NX_HW_PCI_TRUNCATED;
                /* Traverse only ordinary PCI bridge bus topology, not BARs, device MMIO or config data writes. */
                if((cl>>16)==UINT32_C(0x0604) && ((hd>>16)&127u)==1u){
                    uint32_t buses=pci(bus,dev,f,24,ctx);uint8_t primary=(uint8_t)buses,secondary=(uint8_t)(buses>>8),subordinate=(uint8_t)(buses>>16);
                    if(primary==bus && secondary!=bus && secondary!=0u && subordinate>=secondary)enqueue(secondary,seen,queue,&tail,&out->flags);
                }
            }
        }
    }
    return 1;
}
#if defined(__x86_64__) || defined(__i386__)
static void real_cpuid(uint32_t leaf,uint32_t sub,uint32_t out[4],void *ctx){
    (void)ctx;
    __asm__ volatile("cpuid":"=a"(out[0]),"=b"(out[1]),"=c"(out[2]),"=d"(out[3]):"a"(leaf),"c"(sub));
}
static uint64_t real_xgetbv(void *ctx){
    (void)ctx;uint32_t lo,hi;
    __asm__ volatile("xgetbv":"=a"(lo),"=d"(hi):"c"(0u));
    return ((uint64_t)hi<<32)|lo;
}
#ifndef NX_HW_HOST
static uint32_t real_pci(uint8_t bus,uint8_t dev,uint8_t fn,uint8_t reg,void *ctx){
    (void)ctx;uint32_t v;uint32_t address=UINT32_C(0x80000000)|((uint32_t)bus<<16)|((uint32_t)dev<<11)|((uint32_t)fn<<8)|(reg&252u);
    /* PCI configuration mechanism 1: selector port only; no write to 0xCFC. */
    __asm__ volatile("outl %0,%1"::"a"(address),"Nd"((uint16_t)0xcf8):"memory");
    __asm__ volatile("inl %1,%0":"=a"(v):"Nd"((uint16_t)0xcfc):"memory");
    return v;
}
#endif
int nx_hardware_probe(NxHardwareInventory *out){
#ifdef NX_HW_HOST
    return nx_hardware_probe_with(out,real_cpuid,real_xgetbv,0,0);
#else
    return nx_hardware_probe_with(out,real_cpuid,real_xgetbv,real_pci,0);
#endif
}
#else
int nx_hardware_probe(NxHardwareInventory *out){(void)out;return 0;}
#endif
