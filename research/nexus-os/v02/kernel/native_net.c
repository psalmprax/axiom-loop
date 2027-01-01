/* QEMU TCG opt-in isolated Ethernet/ARP/IPv4/UDP test adapter.
 * No general NIC binding, routing, DHCP, TCP, Internet or physical media. */
#include "native_net.h"
#include <stddef.h>
static const uint8_t guestip[4]={10,42,0,2},peerip[4]={10,42,0,1};
static const uint8_t guestmac[6]={0x52,0x54,0,0x11,0x22,0x33},peermac[6]={0x52,0x54,0,0xaa,0xbb,1};
static void zero(uint8_t*p,uint32_t n){while(n--)*p++=0;}
static void copy(uint8_t*p,const uint8_t*q,uint32_t n){while(n--)*p++=*q++;}
static int eq(const uint8_t*p,const uint8_t*q,uint32_t n){for(uint32_t i=0;i<n;i++)if(p[i]!=q[i])return 0;return 1;}
static uint16_t get16(const uint8_t*p){return (uint16_t)((uint16_t)p[0]<<8|p[1]);}
static void put16(uint8_t*p,uint16_t v){p[0]=(uint8_t)(v>>8);p[1]=(uint8_t)v;}
static uint64_t get64(const uint8_t*p){uint64_t v=0;for(unsigned i=0;i<8;i++)v=(v<<8)|p[i];return v;}
static void put64(uint8_t*p,uint64_t v){for(int i=7;i>=0;i--){p[i]=(uint8_t)v;v>>=8;}}
static uint32_t get32(const uint8_t*p){return (uint32_t)p[0]<<24|(uint32_t)p[1]<<16|(uint32_t)p[2]<<8|p[3];}
static void put32(uint8_t*p,uint32_t v){p[0]=(uint8_t)(v>>24);p[1]=(uint8_t)(v>>16);p[2]=(uint8_t)(v>>8);p[3]=(uint8_t)v;}
static uint32_t crc32(const uint8_t*p,uint32_t n){uint32_t c=UINT32_MAX;for(uint32_t i=0;i<n;i++){c^=p[i];for(unsigned j=0;j<8;j++)c=(c>>1)^((0u-(c&1u))&UINT32_C(0xedb88320));}return ~c;}
/* Independent binary-prefix parity count. */
static uint64_t parity(uint64_t n,uint64_t mask){uint64_t count=0;unsigned prefix=0;for(int i=63;i>=0;i--){uint64_t bit=UINT64_C(1)<<i;if(!(n&bit))continue;if(mask&(bit-1))count+=bit/2;else if(prefix)count+=bit;if(mask&bit)prefix^=1u;}return count;}
static uint32_t sum16(uint32_t sum,const uint8_t*p,uint32_t n){while(n>=2){sum+=get16(p);p+=2;n-=2;}if(n)sum+=(uint32_t)p[0]<<8;while(sum>>16)sum=(sum&65535u)+(sum>>16);return sum;}
uint16_t nx_net_checksum(const uint8_t*p,uint32_t n){return (uint16_t)~sum16(0,p,n);}
static uint16_t udp_checksum(const uint8_t*src,const uint8_t*dst,const uint8_t*udp,uint16_t n){uint32_t sum=sum16(0,src,4);sum=sum16(sum,dst,4);sum+=17u+n;return (uint16_t)~sum16(sum,udp,n);}
uint32_t nx_net_arp_request(const uint8_t mac[6],uint8_t*out,uint32_t cap){
    if(!mac||!out||cap<60)return 0;zero(out,60);
    for(unsigned i=0;i<6;i++)out[i]=255;copy(out+6,mac,6);put16(out+12,0x806);
    put16(out+14,1);put16(out+16,0x800);out[18]=6;out[19]=4;put16(out+20,1);
    copy(out+22,mac,6);copy(out+28,guestip,4);copy(out+38,peerip,4);return 60;
}
int nx_net_arp_reply(const uint8_t*p,uint32_t n,const uint8_t mac[6],uint8_t peer[6]){
    if(!p||!mac||!peer||n<42||n>NX_NET_MAX_FRAME||get16(p+12)!=0x806||!eq(p,mac,6)||!eq(p+6,peermac,6)||
       get16(p+14)!=1||get16(p+16)!=0x800||p[18]!=6||p[19]!=4||get16(p+20)!=2||
       !eq(p+22,peermac,6)||!eq(p+28,peerip,4)||!eq(p+32,mac,6)||!eq(p+38,guestip,4))return 0;
    copy(peer,peermac,6);return 1;
}
uint32_t nx_net_request(const NxNet*s,uint8_t*out,uint32_t cap){
    if(!s||!out||cap<90||s->status!=NX_NET_REPLY||!s->seq||!eq(s->mac,guestmac,6)||!eq(s->peer,peermac,6))return 0;
    zero(out,90);copy(out,s->peer,6);copy(out+6,s->mac,6);put16(out+12,0x800);
    uint8_t*ip=out+14;ip[0]=0x45;put16(ip+2,76);put16(ip+4,(uint16_t)s->seq);put16(ip+6,0x4000);ip[8]=64;ip[9]=17;
    copy(ip+12,guestip,4);copy(ip+16,peerip,4);put16(ip+10,nx_net_checksum(ip,20));
    uint8_t*udp=ip+20;put16(udp,42425);put16(udp+2,42424);put16(udp+4,56);
    uint8_t*b=udp+8;b[0]='N';b[1]='Q';b[2]='N';b[3]='P';b[4]=1;b[5]=1;b[6]=1;
    put64(b+8,s->seq);put64(b+16,s->n);put64(b+24,s->mask);put32(b+44,crc32(b,44));
    uint16_t c=udp_checksum(guestip,peerip,udp,56);put16(udp+6,c?c:65535u);return 90;
}
/* 0 unrelated or untrusted malformed frame/old datagram, -1 authenticated
 * only by local framing and current sequence but mathematically wrong, 1 valid.
 * No result write unless exact mathematical equality. */
int nx_net_reply(const NxNet*s,const uint8_t*p,uint32_t n,uint64_t*count){
    if(!s||!p||!count||s->status!=NX_NET_REPLY||n<90||n>NX_NET_MAX_FRAME||!eq(p,s->mac,6)||!eq(p+6,s->peer,6)||get16(p+12)!=0x800)return 0;
    const uint8_t*ip=p+14;if(ip[0]!=0x45||get16(ip+2)!=76||(get16(ip+6)&0xbfffu)||!ip[8]||ip[9]!=17||
        !eq(ip+12,peerip,4)||!eq(ip+16,guestip,4)||nx_net_checksum(ip,20))return 0;
    const uint8_t*udp=ip+20;if(get16(udp)!=42424||get16(udp+2)!=42425||get16(udp+4)!=56||!get16(udp+6)||udp_checksum(peerip,guestip,udp,56))return 0;
    const uint8_t*b=udp+8;
    if(b[0]!='N'||b[1]!='Q'||b[2]!='N'||b[3]!='P'||b[4]!=1||b[5]!=2||b[6]!=1||b[7]||crc32(b,44)!=get32(b+44))return 0;
    if(get64(b+8)!=s->seq)return 0;
    uint64_t claimed=get64(b+32);if(get64(b+16)!=s->n||get64(b+24)!=s->mask||get32(b+40)||claimed!=parity(s->n,s->mask))return -1;
    *count=claimed;return 1;
}
int nx_net_protocol_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick){
    if(!s||s->seq==UINT64_MAX||s->status==NX_NET_ARP||s->status==NX_NET_REPLY||!n||n>NX_NET_MAX_N)return 0;
    s->seq++;s->n=n;s->mask=mask;s->count=0;s->started=tick;s->last_arp=tick;s->status=NX_NET_ARP;s->arp_attempts=0;s->ignored=0;s->tx=0;s->rx=0;s->diagnostic=0;
    copy(s->mac,guestmac,6);zero(s->peer,6);return 1;
}
#ifndef NX_NET_HOST
/* Dedicated test-device driver. No cross-TU callback addresses, no arbitrary
 * PCI configuration or nonvirtual control, no interrupts. DMA memory is
 * statically allocated in the kernel's low identity-mapped EFI image. */
static _Alignas(256) volatile uint8_t rxring[8192+16+2048];
static _Alignas(256) uint8_t txbuf[4][1536];
static uint16_t io,old_command;static uint8_t slot,txslot,active;static uint16_t rxoff;
static inline void out8(uint16_t p,uint8_t v){__asm__ volatile("outb %0,%1"::"a"(v),"Nd"(p):"memory");}
static inline void out16(uint16_t p,uint16_t v){__asm__ volatile("outw %0,%1"::"a"(v),"Nd"(p):"memory");}
static inline void out32(uint16_t p,uint32_t v){__asm__ volatile("outl %0,%1"::"a"(v),"Nd"(p):"memory");}
static inline uint8_t in8(uint16_t p){uint8_t v;__asm__ volatile("inb %1,%0":"=a"(v):"Nd"(p):"memory");return v;}
static inline uint32_t in32(uint16_t p){uint32_t v;__asm__ volatile("inl %1,%0":"=a"(v):"Nd"(p):"memory");return v;}
static uint32_t cfg_read(uint8_t d,uint8_t reg){out32(0xcf8,UINT32_C(0x80000000)|((uint32_t)d<<11)|(reg&0xfcu));return in32(0xcfc);}
static void cfg_command(uint8_t d,uint16_t cmd){out32(0xcf8,UINT32_C(0x80000000)|((uint32_t)d<<11)|4u);out16(0xcfc,cmd);}
static int tcg(void){
    uint32_t a,b,c,d;__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(1u),"c"(0u));
    if(!(c&UINT32_C(0x80000000)))return 0;
    __asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(UINT32_C(0x40000000)),"c"(0u));
    return a>=UINT32_C(0x40000000)&&a<=UINT32_C(0x4000ffff)&&b==UINT32_C(0x54474354)&&c==UINT32_C(0x43544743)&&d==UINT32_C(0x47435447);
}
static int reset(void){
    out8(io+0x37,0x10);for(uint32_t i=0;i<100000u;i++)if(!(in8(io+0x37)&0x10))return 1;return 0;
}
static void stop_nic(void){
    if(!active)return;
    /* Remove DMA capability before stopping/resetting, even if an old
     * device context was active. Never restore busmaster on reset failure. */
    cfg_command(slot,(uint16_t)((old_command|1u)&~4u));
    out16(io+0x3c,0);out8(io+0x37,0);
    int ok=reset();cfg_command(slot,(uint16_t)(ok?old_command:old_command&~4u));active=0;
}
static int init_nic(NxNet*s){
    if(!tcg()){s->diagnostic=1;return 0;}
    uintptr_t r=(uintptr_t)rxring,t=(uintptr_t)txbuf;
    if(r>UINT32_MAX-(sizeof(rxring)-1)||t>UINT32_MAX-(sizeof(txbuf)-1)){s->diagnostic=2;return 0;}
    unsigned match=0;uint8_t selected=0;uint16_t base=0;
    for(uint8_t d=0;d<32;d++){
        if(cfg_read(d,0)!=UINT32_C(0x813910ec)||(cfg_read(d,8)>>16)!=0x0200u)continue;
        uint32_t bar=cfg_read(d,0x10);if(!(bar&1u))continue;
        uint32_t port=bar&~3u;if(port<0x1000||port>0xff00||(port&255u))continue;
        selected=d;base=(uint16_t)port;match++;
    }
    if(match!=1){s->diagnostic=3;return 0;}
    slot=selected;io=base;old_command=(uint16_t)cfg_read(slot,4);
    /* Probe already-enabled I/O without changing nonmatching NIC config.
     * If needed enable port decode only, explicitly disable busmaster. */
    if(!(old_command&1u))cfg_command(slot,(uint16_t)((old_command|1u)&~4u));
    uint8_t mac[6];for(unsigned i=0;i<6;i++)mac[i]=in8(io+i);
    if(!eq(mac,guestmac,6)){if(!(old_command&1u))cfg_command(slot,old_command);s->diagnostic=4;return 0;}
    cfg_command(slot,(uint16_t)((old_command|1u)&~4u));active=1;
    /* Reset and initialize owned addresses while DMA capability is off. */
    if((cfg_read(slot,4)&5u)!=1u||!reset()){stop_nic();s->diagnostic=5;return 0;}
    for(uint32_t i=0;i<sizeof(rxring);i++)rxring[i]=0;zero(&txbuf[0][0],sizeof(txbuf));
    rxoff=0;txslot=0;
    out16(io+0x3c,0);out16(io+0x3e,0xffff);
    out32(io+0x30,(uint32_t)r);
    for(unsigned i=0;i<4;i++)out32((uint16_t)(io+0x20+i*4),(uint32_t)(uintptr_t)txbuf[i]);
    /* 8KiB ring + tail padding, accept own unicast/broadcast; no promiscuous mode. */
    out32(io+0x44,0x0000e78au);out32(io+0x40,0x03000600u);
    cfg_command(slot,(uint16_t)(old_command|5u));
    if((cfg_read(slot,4)&5u)!=5u){stop_nic();s->diagnostic=5;return 0;}
    out8(io+0x37,0x0c);
    return 1;
}
static int send_frame(const uint8_t*p,uint32_t n){
    if(!active||n<60||n>1514)return -1;
    uint16_t tsd=(uint16_t)(io+0x10+txslot*4);uint32_t s=in32(tsd);if(!(s&0x2000u))return 0;
    copy(txbuf[txslot],p,n);__asm__ volatile("":::"memory");out32(tsd,n&0x1fffu);txslot=(txslot+1)&3u;return 1;
}
static int receive_frame(uint8_t*out,uint32_t*len){
    if(!active)return -1;if(in8(io+0x37)&1u)return 0;
    __asm__ volatile("":::"memory");uint32_t a=rxoff;
    uint16_t status=(uint16_t)(rxring[a]|(uint16_t)rxring[a+1]<<8);
    uint16_t size=(uint16_t)(rxring[a+2]|(uint16_t)rxring[a+3]<<8);
    if(size==0xfff0u)return 0; /* early DMA, no completed record */
    if(!(status&1u)||(status&0x3eu)||size<64||size>1518)return -1;
    uint32_t frame=(uint32_t)size-4;if(a+4+frame>sizeof(rxring))return -1;
    for(uint32_t j=0;j<frame;j++)out[j]=rxring[a+4+j];*len=frame;
    rxoff=(uint16_t)((a+4u+size+3u)&~3u);rxoff&=8191u;out16(io+0x38,(uint16_t)(rxoff-16u));
    out16(io+0x3e,0x51u);return 1;
}
int nx_net_native_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick){
    if(!nx_net_protocol_begin(s,n,mask,tick))return 0;
    if(!init_nic(s)){s->status=NX_NET_DEVICE;return 0;}return 1;
}
static uint32_t finish(NxNet*s,uint32_t status){stop_nic();return s->status=status;}
uint32_t nx_net_native_step(NxNet*s,uint64_t tick){
    if(!s)return NX_NET_DEVICE;
    if(s->status!=NX_NET_ARP&&s->status!=NX_NET_REPLY)return s->status;
    if(tick-s->started>=NX_NET_DEADLINE)return finish(s,NX_NET_TIMEOUT);
    uint8_t frame[NX_NET_MAX_FRAME];uint32_t n;
    if(s->status==NX_NET_ARP&&(!s->arp_attempts||(tick-s->last_arp>=100u&&s->arp_attempts<3u))){
        n=nx_net_arp_request(s->mac,frame,sizeof(frame));int rc=send_frame(frame,n);if(rc<0)return finish(s,NX_NET_DEVICE);
        if(rc){s->arp_attempts++;s->last_arp=tick;s->tx++;}
    }
    for(unsigned i=0;i<4;i++){
        int r=receive_frame(frame,&n);if(r<0){s->diagnostic=6;return finish(s,NX_NET_DEVICE);}if(!r)break;s->rx++;
        if(s->status==NX_NET_ARP){
            if(nx_net_arp_reply(frame,n,s->mac,s->peer))s->status=NX_NET_REPLY;else s->ignored++;
        }else{
            uint64_t c;int ok=nx_net_reply(s,frame,n,&c);
            if(ok<0)return finish(s,NX_NET_REFUSED);if(ok>0&&s->tx>s->arp_attempts){s->count=c;return finish(s,NX_NET_VERIFIED);}
            s->ignored++;
        }
    }
    if(s->status==NX_NET_REPLY&&s->tx==s->arp_attempts){
        n=nx_net_request(s,frame,sizeof(frame));int r=send_frame(frame,n);if(r<0)return finish(s,NX_NET_DEVICE);if(r)s->tx++;
    }
    return s->status;
}
#else
int nx_net_native_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick){(void)s;(void)n;(void)mask;(void)tick;return 0;}
uint32_t nx_net_native_step(NxNet*s,uint64_t tick){(void)s;(void)tick;return NX_NET_DEVICE;}
#endif
