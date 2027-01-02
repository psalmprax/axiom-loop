#ifndef NX_NATIVE_DHCP_H
#define NX_NATIVE_DHCP_H
#include <stdint.h>
/* Explicit, temporary DHCP + on-link gateway ARP experiment. A validated
 * receipt is NOT an installed address, ongoing network route, or Internet. */
#define NX_DHCP_IDLE 0u
#define NX_DHCP_DISCOVER 1u
#define NX_DHCP_REQUEST 2u
#define NX_DHCP_ARP 3u
#define NX_DHCP_VERIFIED 4u
#define NX_DHCP_REFUSED 5u
#define NX_DHCP_TIMEOUT 6u
#define NX_DHCP_DEVICE 7u
#define NX_DHCP_CANCELED 8u
#define NX_DHCP_TICKS_PER_SECOND 100u
#define NX_DHCP_RETRY 100u
#define NX_DHCP_PHASE_TIMEOUT 600u
#define NX_DHCP_TOTAL_TIMEOUT 1800u
#define NX_DHCP_TX_BYTES 342u
#define NX_DHCP_MAX_FRAME 1514u
typedef struct {
    uint32_t address,mask,router,dns,server,lease_seconds;
} NxDhcpConfig; /* IPv4 addresses represented as host integers in network order. */
typedef struct {
    uint64_t seq,started,phase_start,last_send,lease_tick;
    uint32_t xid,status,attempts,tx,rx,ignored,diagnostic,dma_stopped;
    uint8_t mac[6],server_mac[6],gateway_mac[6],pad[2];
    NxDhcpConfig candidate,lease;
} NxDhcp;
int nx_dhcp_active(const NxDhcp*s);
int nx_dhcp_begin(NxDhcp*s,const uint8_t mac[6],uint32_t xid,uint64_t tick);
uint32_t nx_dhcp_frame(const NxDhcp*s,uint64_t tick,uint8_t*out,uint32_t cap);
int nx_dhcp_sent(NxDhcp*s,uint64_t tick);
uint32_t nx_dhcp_receive(NxDhcp*s,const uint8_t*frame,uint32_t n,uint64_t tick);
uint32_t nx_dhcp_deadline(NxDhcp*s,uint64_t tick);
uint32_t nx_dhcp_fail(NxDhcp*s,uint32_t status);
int nx_dhcp_receipt_valid(const NxDhcp*s,uint64_t tick);
/* Actual device driver is separately gated (QEMU TCG, one supported virtual
 * E1000, explicit command, no existing DMA). VMware/unknown hosts refuse. */
int nx_dhcp_native_begin(NxDhcp*s,uint64_t tick);
uint32_t nx_dhcp_native_step(NxDhcp*s,uint64_t tick);
void nx_dhcp_native_cancel(NxDhcp*s);
#endif
