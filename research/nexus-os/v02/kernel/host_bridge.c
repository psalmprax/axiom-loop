#include "host_bridge.h"
static uint64_t load64(const uint8_t*p){uint64_t v=0;for(unsigned i=0;i<8;i++)v|=(uint64_t)p[i]<<(8*i);return v;}
static void put64(uint8_t*p,uint64_t v){for(unsigned i=0;i<8;i++)p[i]=(uint8_t)(v>>(8*i));}
static uint32_t load32(const uint8_t*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static void put32(uint8_t*p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
uint32_t nx_bridge_crc(const uint8_t*p,uint32_t len){uint32_t crc=UINT32_MAX;for(uint32_t i=0;i<len;i++){crc^=p[i];for(unsigned j=0;j<8;j++)crc=(crc>>1)^((0u-(crc&1u))&UINT32_C(0xedb88320));}return ~crc;}
/* Count parity over [0,n) by disjoint binary prefixes. When a remaining
 * masked bit is free exactly half of that branch is odd. Works for all u64 n. */
uint64_t nx_bridge_parity(uint64_t n,uint64_t mask){
    uint64_t total=0;unsigned prefix=0;
    for(int i=63;i>=0;i--){
        uint64_t bit=UINT64_C(1)<<i;if(!(n&bit))continue;
        if(mask&(bit-1))total+=bit/2;else if(prefix)total+=bit;
        if(mask&bit)prefix^=1u;
    }return total;
}
int nx_bridge_begin(NxHostBridge*b,uint32_t op,uint64_t n,uint64_t arg,uint64_t tick){
    if(!b||b->status==NX_BRIDGE_BUSY||b->seq==UINT64_MAX||n<2||
       (op==NX_BRIDGE_PARITY?n>UINT64_C(100000000):op==NX_BRIDGE_GHZ40?(n>250000||arg!=42):1))return 0;
    b->seq++;b->n=n;b->arg=arg;b->started=tick;b->status=NX_BRIDGE_BUSY;b->op=op;b->sent=0;b->received=0;b->stale=0;
    b->count=0;b->hash=0;b->replay_done=0;b->replay_count=0;b->replay_rng=42;b->replay_hash=UINT64_C(14695981039346656037);
    for(unsigned i=0;i<NX_BRIDGE_FRAME;i++){b->tx[i]=0;b->rx[i]=0;}
    b->tx[0]='N';b->tx[1]='Q';b->tx[2]='B';b->tx[3]='R';b->tx[4]=1;b->tx[5]=1;b->tx[6]=(uint8_t)op;
    put64(b->tx+8,b->seq);put64(b->tx+16,n);put64(b->tx+24,arg);put32(b->tx+60,nx_bridge_crc(b->tx,60));return 1;
}
static uint32_t fail(NxHostBridge*b,uint32_t why){b->count=0;b->hash=0;return b->status=why;}
uint32_t nx_bridge_step(NxHostBridge*b,uint64_t tick,NxBridgeSend send,NxBridgeRecv recv,void*ctx){
    if(!b)return NX_BRIDGE_IO_ERROR;
    if(b->status!=NX_BRIDGE_BUSY)return b->status;
    if((uint64_t)(tick-b->started)>=NX_BRIDGE_DEADLINE)return fail(b,NX_BRIDGE_TIMEOUT);
    if(!send||!recv)return fail(b,NX_BRIDGE_IO_ERROR);
    /* Each call is bounded; no interrupt wait or untrusted host callback in kernel. */
    for(unsigned i=0;i<64&&b->sent<NX_BRIDGE_FRAME;i++){int r=send(b->tx[b->sent],ctx);if(r<0)return fail(b,NX_BRIDGE_IO_ERROR);if(!r)break;b->sent++;}
    if(b->sent<NX_BRIDGE_FRAME)return b->status;
    for(unsigned i=0;i<64&&b->received<NX_BRIDGE_FRAME;i++){int r=recv(&b->rx[b->received],ctx);if(r<0)return fail(b,NX_BRIDGE_IO_ERROR);if(!r)break;b->received++;}
    if(b->received<NX_BRIDGE_FRAME)return b->status;
    const uint8_t*p=b->rx;
    /* Recover only from a complete, CRC-valid stale reply. Current-sequence
     * malformed or semantically wrong results still refuse immediately.
     * Invalid CRC/header and future/zero sequence are never discarded.
     * The deadline never restarts, and stale skips have a fixed budget. */
    if(p[0]!='N'||p[1]!='Q'||p[2]!='B'||p[3]!='R'||p[4]!=1||p[5]!=2||
       (p[6]!=NX_BRIDGE_PARITY&&p[6]!=NX_BRIDGE_GHZ40)||p[7]||load64(p+48)||
       load32(p+56)>1||load32(p+60)!=nx_bridge_crc(p,60))
        return fail(b,NX_BRIDGE_REFUSED);
    uint64_t seq=load64(p+8);
    if(seq&&seq<b->seq){
        if(b->stale>=NX_BRIDGE_STALE_MAX)return fail(b,NX_BRIDGE_REFUSED);
        b->stale++;b->received=0;return b->status;
    }
    if(seq!=b->seq||p[6]!=b->op||load64(p+16)!=b->n||load64(p+24)!=b->arg||
       load32(p+56)||load64(p+32)>b->n)return fail(b,NX_BRIDGE_REFUSED);
    uint64_t claimed=load64(p+32),hash=load64(p+40);
    if(b->op==NX_BRIDGE_PARITY){
        if(hash||claimed!=nx_bridge_parity(b->n,b->arg))return fail(b,NX_BRIDGE_REFUSED);
    }else{
        /* Replay actual biased GHZ40 structured terminal stream in small steps.
         * Count and ordered FNV independently recomputed; host not trusted. */
        for(unsigned j=0;j<4096&&b->replay_done<b->n;j++,b->replay_done++){
            uint64_t x=b->replay_rng;x^=x>>12;x^=x<<25;x^=x>>27;b->replay_rng=x;
            unsigned one=(x*UINT64_C(2685821657736338717)>>32)>=UINT64_C(3665983897);
            b->replay_count+=one;b->replay_hash=(b->replay_hash^(one?((UINT64_C(1)<<40)-1):0))*UINT64_C(1099511628211);
        }
        if(b->replay_done!=b->n)return b->status;
        if(claimed!=b->replay_count||hash!=b->replay_hash)return fail(b,NX_BRIDGE_REFUSED);
    }
    b->count=claimed;b->hash=hash;return b->status=NX_BRIDGE_VERIFIED;
}
#ifndef NX_BRIDGE_HOST
#define COM2 0x2f8u
static void wr(unsigned i,uint8_t v){uint16_t p=COM2+i;__asm__ volatile("outb %0,%1"::"a"(v),"Nd"(p):"memory");}
static uint8_t rd(unsigned i){uint16_t p=COM2+i;uint8_t v;__asm__ volatile("inb %1,%0":"=a"(v):"Nd"(p):"memory");return v;}
int nx_bridge_uart_init(void){
    /* Probe only dedicated COM2 scratch; never touch debug COM1 or PCI/MMIO. */
    uint8_t old=rd(7);wr(7,0x5a);int ok=rd(7)==0x5a;wr(7,0xa5);ok=ok&&rd(7)==0xa5;wr(7,old);
    if(!ok)return 0;
    wr(3,3);wr(1,0);wr(3,0x80);wr(0,1);wr(1,0);wr(3,3);wr(2,7);wr(4,3);
    return rd(5)!=255;
}
static int nx_bridge_uart_send(uint8_t v,void*ctx){(void)ctx;uint8_t s=rd(5);if(s==255)return -1;if(s&0x20){wr(0,v);return 1;}return 0;}
static int nx_bridge_uart_recv(uint8_t*v,void*ctx){(void)ctx;uint8_t s=rd(5);if(s==255||(s&0x1e))return -1;if(s&1){*v=rd(0);return 1;}return 0;}
#else
int nx_bridge_uart_init(void){return 0;}
static int nx_bridge_uart_send(uint8_t v,void*ctx){(void)v;(void)ctx;return -1;}
static int nx_bridge_uart_recv(uint8_t*v,void*ctx){(void)v;(void)ctx;return -1;}
#endif

uint32_t nx_bridge_uart_step(NxHostBridge*b,uint64_t tick){return nx_bridge_step(b,tick,nx_bridge_uart_send,nx_bridge_uart_recv,0);}
