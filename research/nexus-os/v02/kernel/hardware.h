#ifndef NX_HARDWARE_H
#define NX_HARDWARE_H
#include <stdint.h>
#define NX_HW_VERSION 1u
#define NX_HW_MAX_DEVICES 24u
#define NX_HW_SSE2 1u
#define NX_HW_AVX 2u
#define NX_HW_AVX2 4u
#define NX_HW_OSXSAVE 8u
#define NX_HW_HYPERVISOR 16u
#define NX_HW_XSTATE_AVX_ENABLED 32u
#define NX_HW_PCI_TRUNCATED 64u
#define NX_HW_PCI_SCAN_CAPPED 128u
#define NX_HW_NX 256u
#define NX_HW_PCI_PRESENT 512u
typedef struct {
    uint16_t vendor_id,device_id;
    uint8_t bus,device,function,class_code,subclass,prog_if,revision,header_type;
} NxHwPciDevice;
typedef struct {
    uint32_t version,flags,max_standard_leaf,max_extended_leaf;
    uint32_t logical_per_package_hint,physical_address_bits,virtual_address_bits,pci_buses_scanned;
    uint32_t pci_devices_found,pci_devices_retained;
    char cpu_vendor[13],hypervisor_vendor[13];
    NxHwPciDevice pci[NX_HW_MAX_DEVICES];
} NxHardwareInventory;
typedef void (*NxHwCpuid)(uint32_t,uint32_t,uint32_t[4],void *);
typedef uint64_t (*NxHwXgetbv)(void *);
typedef uint32_t (*NxHwPciRead)(uint8_t,uint8_t,uint8_t,uint8_t,void *);
int nx_hardware_probe_with(NxHardwareInventory *out,NxHwCpuid cpuid,NxHwXgetbv xgetbv,NxHwPciRead pci,void *context);
int nx_hardware_probe(NxHardwareInventory *out);
#endif
