#ifndef NX_NATIVE_NET_H
#define NX_NATIVE_NET_H
#include <stdint.h>
#define NX_NET_IDLE 0u
#define NX_NET_ARP 1u
#define NX_NET_REPLY 2u
#define NX_NET_VERIFIED 3u
#define NX_NET_REFUSED 4u
#define NX_NET_TIMEOUT 5u
#define NX_NET_DEVICE 6u
#define NX_NET_MAX_N 100000000u
#define NX_NET_MAX_FRAME 1514u
#define NX_NET_DEADLINE 600u
/* Read-only native PCI network inventory. Adapter existence/link status
 * does not imply IP configuration, wireless association, or Internet. */
#define NX_NET_ADAPTER_NONE 0u
#define NX_NET_ADAPTER_RTL8139 1u
#define NX_NET_ADAPTER_E1000 2u
#define NX_NET_ADAPTER_VMXNET3 3u
#define NX_NET_ADAPTER_ETH_OTHER 4u
#define NX_NET_ADAPTER_NET_OTHER 5u
#define NX_NET_LINK_UNKNOWN 0u
#define NX_NET_LINK_DOWN 1u
#define NX_NET_LINK_UP 2u
#define NX_NET_DRIVER_NONE 0u
#define NX_NET_DRIVER_FIXTURE 1u
#define NX_NET_DRIVER_STATUS 2u
#define NX_NET_SCAN_INCOMPLETE 1u
#define NX_NET_MAC_VALID 2u
#define NX_NET_IO_BAR_VALID 4u
#define NX_NET_MMIO_BAR_VALID 8u
typedef struct {
    uint32_t version,devices,adapter,link,driver,flags;
    uint16_t vendor,device;
    uint8_t mac[6],bus,slot,function;
    uint8_t subclass;
    uint16_t io_base;
    uint32_t mmio_base;
} NxNetInventory;
typedef uint32_t (*NxNetPciRead)(uint8_t bus,uint8_t dev,uint8_t fn,uint8_t reg,void *ctx);
int nx_net_inventory_with(NxNetInventory*out,NxNetPciRead pci,void*ctx);
int nx_net_inventory(NxNetInventory*out);
typedef struct {
    uint64_t seq,n,mask,count,started,last_arp;
    uint32_t status,arp_attempts,ignored,tx,rx,diagnostic;
    uint8_t mac[6],peer[6];
} NxNet;
uint16_t nx_net_checksum(const uint8_t*p,uint32_t n);
uint32_t nx_net_arp_request(const uint8_t mac[6],uint8_t*out,uint32_t cap);
int nx_net_arp_reply(const uint8_t*p,uint32_t n,const uint8_t mac[6],uint8_t peer[6]);
uint32_t nx_net_request(const NxNet*s,uint8_t*out,uint32_t cap);
int nx_net_reply(const NxNet*s,const uint8_t*p,uint32_t n,uint64_t*count);
int nx_net_protocol_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick);
int nx_net_native_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick);
uint32_t nx_net_native_step(NxNet*s,uint64_t tick);
#endif
