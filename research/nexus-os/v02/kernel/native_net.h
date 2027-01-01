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
