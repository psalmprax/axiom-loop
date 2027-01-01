#include "hardware.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {uint32_t leaf1c,leaf1d,leaf7b,maxleaf,ext;uint64_t xcr;unsigned xget_calls,cpuid7_calls,pci_reads,mode;} Fixture;
static void fake_cpuid(uint32_t leaf,uint32_t sub,uint32_t a[4],void *v){
    Fixture*f=v;(void)sub;memset(a,0,16);
    switch(leaf){
    case 0:a[0]=f->maxleaf;a[1]=0x756e6547;a[3]=0x49656e69;a[2]=0x6c65746e;break;
    case 1:a[1]=4u<<16;a[2]=f->leaf1c;a[3]=f->leaf1d;break;
    case 7:f->cpuid7_calls++;a[1]=f->leaf7b;break;
    case 0x40000000:a[0]=0x40000001;a[1]=0x4b4d564b;a[2]=0x564b4d56;a[3]=0x0000004d;break;
    case 0x80000000:a[0]=f->ext;break;
    case 0x80000001:a[3]=1u<<20;break;
    case 0x80000008:a[0]=48u|(57u<<8);break;
    default:assert(0);
    }
}
static uint64_t fake_xget(void*v){Fixture*f=v;f->xget_calls++;return f->xcr;}
static uint32_t fake_pci(uint8_t b,uint8_t d,uint8_t f,uint8_t reg,void*v){
    Fixture*x=v;x->pci_reads++;assert(reg==0||reg==8||reg==12||reg==24);assert(d<32&&f<8);
    if(x->mode==0){
        if(b==0&&d==0&&f==0){if(reg==0)return 0x12348086;if(reg==8)return 0x06000001;if(reg==12)return 0;if(reg==24)return 0;}
        if(b==0&&d==1&&(f==0||f==3)){if(reg==0)return (f?0xabcd:0x100e)*65536u+0x8086u;if(reg==8)return f?0x02000001:0x01018001;if(reg==12)return f?0:0x00800000u;if(reg==24)return 0;}
        if(b==0&&d==2&&f==0){if(reg==0)return 0x11111234;if(reg==8)return 0x06040001;if(reg==12)return 0x00010000;if(reg==24)return 0x00020200;}
        if(b==2&&d==0&&f==0){if(reg==0)return 0x22221234;if(reg==8)return 0x03000001;if(reg==12)return 0;if(reg==24)return 0;}
        if(b==2&&d==1&&f==0){if(reg==0)return 0x33331234;if(reg==8)return 0x06040001;if(reg==12)return 0x00010000;if(reg==24)return 0x00020202;}
    }else if(x->mode==1){
        if(b==0&&f==0){if(reg==0)return 0x11111234;if(reg==8)return 0x02000000;if(reg==12)return 0;}
    }else if(x->mode==2){
        if(d==0&&f==0&&b<40){if(reg==0)return 0x11111234;if(reg==8)return 0x06040000;if(reg==12)return 0x00010000;if(reg==24)return (uint32_t)b|((uint32_t)(b+1)<<8)|((uint32_t)(b+1)<<16);}
    }else if(x->mode==3){
        return 0xffffffffu;
    }
    return 0xffffffffu;
}
int main(void){
    NxHardwareInventory z;
    /* Exhaustive 2×2×2×2 feature states and XCR0 controls, CPUID guard. */
    unsigned cpu_cases=0;
    for(unsigned a=0;a<2;a++)for(unsigned o=0;o<2;o++)for(unsigned q=0;q<2;q++)for(unsigned h=0;h<2;h++)for(unsigned r=0;r<3;r++){
        Fixture f={0};f.maxleaf=q?7:1;f.ext=0x80000008;f.leaf1d=1u<<26;
        f.leaf1c=(a?1u<<28:0)|(o?1u<<27:0)|(h?1u<<31:0);f.leaf7b=1u<<5;f.xcr=r? (r==1?2u:6u):0u;
        assert(nx_hardware_probe_with(&z,fake_cpuid,fake_xget,0,&f));
        assert(!strcmp(z.cpu_vendor,"GenuineIntel"));assert(z.version==NX_HW_VERSION);
        assert(!!(z.flags&NX_HW_AVX)==a);assert(!!(z.flags&NX_HW_OSXSAVE)==o);assert(!!(z.flags&NX_HW_AVX2)==q);assert(!!(z.flags&NX_HW_HYPERVISOR)==h);
        assert(!!(z.flags&NX_HW_XSTATE_AVX_ENABLED)==(a&&o&&r==2));assert(f.xget_calls==(a&&o));assert(f.cpuid7_calls==q);
        assert(z.logical_per_package_hint==4&&z.physical_address_bits==48&&z.virtual_address_bits==57);assert(z.flags&NX_HW_NX);cpu_cases++;
    }
    for(unsigned mode=0;mode<4;mode++){
        Fixture f={0};f.maxleaf=1;f.ext=0x80000000;f.mode=mode;
        assert(nx_hardware_probe_with(&z,fake_cpuid,fake_xget,fake_pci,&f));
        if(mode==0){assert(z.pci_buses_scanned==2&&z.pci_devices_found==6&&z.pci_devices_retained==6);assert(z.pci[2].function==3);assert(z.pci[4].class_code==3);assert(!(z.flags&(NX_HW_PCI_TRUNCATED|NX_HW_PCI_SCAN_CAPPED)));}
        if(mode==1){assert(z.pci_buses_scanned==1&&z.pci_devices_found==32&&z.pci_devices_retained==24&&(z.flags&NX_HW_PCI_TRUNCATED));}
        if(mode==2){assert(z.pci_buses_scanned==32&&z.pci_devices_found==32&&(z.flags&NX_HW_PCI_SCAN_CAPPED));}
        if(mode==3){assert(z.pci_buses_scanned==1&&z.pci_devices_found==0&&!(z.flags&NX_HW_PCI_PRESENT));}
        assert(f.pci_reads<=8192);
    }
    assert(!nx_hardware_probe_with(0,fake_cpuid,fake_xget,fake_pci,0));
    assert(!nx_hardware_probe_with(&z,0,fake_xget,fake_pci,0));
    assert(nx_hardware_probe(&z));assert(z.version==NX_HW_VERSION&&z.cpu_vendor[12]==0);
    printf("{\"cpu_fixture_count\":%u,\"pci_fixture_count\":4,\"null_controls_refused\":2,\"actual_host_cpu_vendor\":\"%s\",\"actual_host_flags\":%u,\"actual_host_standard_leaf\":%u,\"actual_host_extended_leaf\":%u,\"actual_host_address_bits\":%u,\"actual_host_logical_per_package_hint\":%u,\"guest_pci_runtime_test\":false}\n",cpu_cases,z.cpu_vendor,z.flags,z.max_standard_leaf,z.max_extended_leaf,z.physical_address_bits,z.logical_per_package_hint);
}
