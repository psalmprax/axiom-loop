#ifndef NX_HOST_BRIDGE_H
#define NX_HOST_BRIDGE_H
#include <stdint.h>
#define NX_BRIDGE_FRAME 64u
#define NX_BRIDGE_PARITY 1u
#define NX_BRIDGE_GHZ40 2u
#define NX_BRIDGE_IDLE 0u
#define NX_BRIDGE_BUSY 1u
#define NX_BRIDGE_VERIFIED 2u
#define NX_BRIDGE_REFUSED 3u
#define NX_BRIDGE_TIMEOUT 4u
#define NX_BRIDGE_IO_ERROR 5u
#define NX_BRIDGE_DEADLINE 600u
#define NX_BRIDGE_STALE_MAX 4u
typedef struct {
    uint64_t seq, n, arg, started, count, hash;
    uint64_t replay_count, replay_hash, replay_rng, replay_done;
    uint32_t status, op, sent, received, stale;
    uint8_t tx[NX_BRIDGE_FRAME], rx[NX_BRIDGE_FRAME];
} NxHostBridge;
typedef int (*NxBridgeSend)(uint8_t,void*);
typedef int (*NxBridgeRecv)(uint8_t*,void*);
uint64_t nx_bridge_parity(uint64_t n,uint64_t mask);
uint32_t nx_bridge_crc(const uint8_t*p,uint32_t len);
int nx_bridge_begin(NxHostBridge*b,uint32_t op,uint64_t n,uint64_t arg,uint64_t tick);
uint32_t nx_bridge_step(NxHostBridge*b,uint64_t tick,NxBridgeSend send,NxBridgeRecv recv,void*ctx);
int nx_bridge_uart_init(void);
/* Direct kernel entry: avoid ELF GOTPCREL function-address fixups across
 * translation units when linking the freestanding PE EFI image. */
uint32_t nx_bridge_uart_step(NxHostBridge*b,uint64_t tick);
#endif
