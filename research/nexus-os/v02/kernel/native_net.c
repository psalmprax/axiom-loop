/* QEMU TCG opt-in isolated Ethernet/ARP/IPv4/UDP test adapter.
 * No general routing, TCP, Internet or physical media. */
#include "native_net.h"
#include "native_dhcp.h"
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
/* Network-only PCI scan, not constrained by the general inventory's
 * retained-device list. Bridge traversal is bounded, class-based, read-only. */
static uint32_t adapter_type(uint16_t vendor,uint16_t device,uint8_t subclass){
    if(subclass)return NX_NET_ADAPTER_NET_OTHER;
    if(vendor==0x10ecu&&device==0x8139u)return NX_NET_ADAPTER_RTL8139;
    if(vendor==0x8086u&&(device==0x100eu||device==0x100fu||device==0x10d3u))return NX_NET_ADAPTER_E1000;
    if(vendor==0x15adu&&device==0x07b0u)return NX_NET_ADAPTER_VMXNET3;
    return NX_NET_ADAPTER_ETH_OTHER;
}
static unsigned adapter_rank(uint32_t adapter){
    return adapter==NX_NET_ADAPTER_RTL8139||adapter==NX_NET_ADAPTER_E1000?3u:
           adapter==NX_NET_ADAPTER_VMXNET3?2u:adapter==NX_NET_ADAPTER_ETH_OTHER?1u:0u;
}
static int valid_e1000_io(uint32_t bar,uint16_t*port){
    if(!(bar&1u)||bar==UINT32_MAX)return 0;
    uint32_t p=bar&~3u;if(p<0x1000u||p>0xffc0u||(p&63u))return 0;
    *port=(uint16_t)p;return 1;
}
static int valid_rtl_io(uint32_t bar,uint16_t*port){
    if(!(bar&1u)||bar==UINT32_MAX)return 0;
    uint32_t p=bar&~3u;if(p<0x1000u||p>0xff00u||(p&255u))return 0;
    *port=(uint16_t)p;return 1;
}
/* Only a known type-0 adapter's I/O BAR is considered; never size/probe
 * BARs by writes. High-address or unaligned I/O windows are refused. */
static uint16_t inventory_io(NxNetPciRead pci,void*ctx,const NxNetInventory*out){
    if(out->adapter==NX_NET_ADAPTER_RTL8139){uint16_t p=0;valid_rtl_io(pci(out->bus,out->slot,out->function,0x10u,ctx),&p);return p;}
    if(out->adapter==NX_NET_ADAPTER_E1000&&(out->device==0x100eu||out->device==0x100fu)){
        uint16_t p=0;unsigned found=0;
        for(uint8_t r=0x10;r<=0x24;r+=4){
            uint32_t b=pci(out->bus,out->slot,out->function,r,ctx);
            /* Skip the high half of a 64-bit MMIO BAR. */
            if(!(b&1u)&&((b>>1)&3u)==2u){r+=4;continue;}
            uint16_t v=0;if(valid_e1000_io(b,&v)){found++;p=v;}
        }
        return found==1u?p:0;
    }
    return 0;
}
/* Intel 82540/82545 memory BAR0, 128 KiB register aperture. Only
 * low-4GiB assigned device-hole ranges are admitted; no BAR sizing writes.
 * Access requires separate kernel verification of an uncached mapping. */
static uint32_t inventory_mmio(NxNetPciRead pci,void*ctx,const NxNetInventory*out){
    if(out->adapter!=NX_NET_ADAPTER_E1000||(out->device!=0x100eu&&out->device!=0x100fu))return 0;
    uint32_t bar=pci(out->bus,out->slot,out->function,0x10u,ctx);
    if(bar&1u)return 0;uint32_t ty=(bar>>1)&3u;
    if(ty!=0u&&ty!=2u)return 0;
    if(ty==2u&&pci(out->bus,out->slot,out->function,0x14u,ctx)!=0u)return 0;
    uint32_t p=bar&~15u;if(p<0x80000000u||p>0xfffe0000u||(p&0x1ffffu))return 0;
    return p;
}
int nx_net_inventory_with(NxNetInventory*out,NxNetPciRead pci,void*ctx){
    if(!out||!pci)return 0;
    zero((uint8_t*)out,sizeof(*out));out->version=1u;
    uint8_t seen[256],queue[32];zero(seen,sizeof(seen));seen[0]=1;queue[0]=0;unsigned tail=1;
    unsigned best_rank=0,header_type=0;
    for(unsigned q=0;q<tail;q++){
        uint8_t b=queue[q];
        for(uint8_t d=0;d<32;d++){
            uint32_t id0=pci(b,d,0,0,ctx);
            if(!(id0&65535u)||(id0&65535u)==65535u)continue;
            uint32_t h0=pci(b,d,0,0x0cu,ctx);unsigned nf=(h0&(1u<<23))?8u:1u;
            for(uint8_t f=0;f<nf;f++){
                uint32_t id=f?pci(b,d,f,0,ctx):id0;
                if(!(id&65535u)||(id&65535u)==65535u)continue;
                uint32_t cl=pci(b,d,f,8,ctx),hd=f?pci(b,d,f,0x0c,ctx):h0;
                uint8_t cls=(uint8_t)(cl>>24),sub=(uint8_t)(cl>>16),ht=(uint8_t)((hd>>16)&127u);
                if(cls==2u){
                    uint32_t a=adapter_type((uint16_t)id,(uint16_t)(id>>16),sub);
                    unsigned rank=adapter_rank(a);out->devices++;
                    if(out->devices==1u||rank>best_rank){
                        best_rank=rank;header_type=ht;out->adapter=a;out->vendor=(uint16_t)id;out->device=(uint16_t)(id>>16);
                        out->bus=b;out->slot=d;out->function=f;out->subclass=sub;
                    }
                }
                if(cls==6u&&sub==4u&&ht==1u){
                    uint32_t buses=pci(b,d,f,0x18u,ctx);
                    uint8_t primary=(uint8_t)buses,secondary=(uint8_t)(buses>>8),subord=(uint8_t)(buses>>16);
                    if(primary!=b||!secondary||secondary==b||subord<secondary||seen[secondary])continue;
                    if(tail>=sizeof(queue)){out->flags|=NX_NET_SCAN_INCOMPLETE;continue;}
                    seen[secondary]=1;queue[tail++]=secondary;
                }
            }
        }
    }
    if(out->devices&&header_type==0u){
        out->io_base=inventory_io(pci,ctx,out);if(out->io_base)out->flags|=NX_NET_IO_BAR_VALID;
        out->mmio_base=inventory_mmio(pci,ctx,out);if(out->mmio_base)out->flags|=NX_NET_MMIO_BAR_VALID;
    }
    return 1;
}
#ifndef NX_NET_HOST
/* Dedicated test-device driver. No cross-TU callback addresses, no arbitrary
 * PCI configuration or nonvirtual control, no interrupts. DMA memory is
 * statically allocated in the kernel's low identity-mapped EFI image. */
static _Alignas(256) volatile uint8_t rxring[8192+16+2048];
static _Alignas(256) uint8_t txbuf[4][1536];
static int e_dma_quarantined;
static NxDhcp *dhcp_owner;
static uint16_t io,old_command;static uint32_t mmio;static uint8_t slot,txslot,active;static uint16_t rxoff;
static inline void out8(uint16_t p,uint8_t v){__asm__ volatile("outb %0,%1"::"a"(v),"Nd"(p):"memory");}
static inline void out16(uint16_t p,uint16_t v){__asm__ volatile("outw %0,%1"::"a"(v),"Nd"(p):"memory");}
static inline void out32(uint16_t p,uint32_t v){__asm__ volatile("outl %0,%1"::"a"(v),"Nd"(p):"memory");}
static inline uint8_t in8(uint16_t p){uint8_t v;__asm__ volatile("inb %1,%0":"=a"(v):"Nd"(p):"memory");return v;}
static inline uint32_t in32(uint16_t p){uint32_t v;__asm__ volatile("inl %1,%0":"=a"(v):"Nd"(p):"memory");return v;}
static uint32_t cfg_read_bdf(uint8_t b,uint8_t d,uint8_t f,uint8_t reg,void*ctx){(void)ctx;out32(0xcf8,UINT32_C(0x80000000)|((uint32_t)b<<16)|((uint32_t)d<<11)|((uint32_t)f<<8)|(reg&0xfcu));return in32(0xcfc);}
static uint32_t cfg_read(uint8_t d,uint8_t reg){return cfg_read_bdf(0,d,0,reg,0);}
static void cfg_command(uint8_t d,uint16_t cmd){out32(0xcf8,UINT32_C(0x80000000)|((uint32_t)d<<11)|4u);out16(0xcfc,cmd);}
static int tcg(void){
    uint32_t a,b,c,d;__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(1u),"c"(0u));
    if(!(c&UINT32_C(0x80000000)))return 0;
    __asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(UINT32_C(0x40000000)),"c"(0u));
    return a>=UINT32_C(0x40000000)&&a<=UINT32_C(0x4000ffff)&&b==UINT32_C(0x54474354)&&c==UINT32_C(0x43544743)&&d==UINT32_C(0x47435447);
}
static int vmware(void){
    uint32_t a,b,c,d;__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(1u),"c"(0u));
    if(!(c&UINT32_C(0x80000000)))return 0;
    __asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(UINT32_C(0x40000000)),"c"(0u));
    return a>=UINT32_C(0x40000000)&&a<=UINT32_C(0x4000ffff)&&b==UINT32_C(0x61774d56)&&c==UINT32_C(0x4d566572)&&d==UINT32_C(0x65726177);
}
extern int nx_net_mmio_allow(uint32_t base,uint32_t length);
static uint32_t e1000_read(uint32_t base,uint32_t reg){return *(volatile uint32_t*)(uintptr_t)(base+reg);}
static void e1000_write(uint32_t base,uint32_t reg,uint32_t value){*(volatile uint32_t*)(uintptr_t)(base+reg)=value;}
static int mac_valid(const uint8_t mac[6]){
    unsigned nonzero=0;for(unsigned i=0;i<6;i++)nonzero|=mac[i];return nonzero&&!(mac[0]&1u);
}
static int e1000_mac(uint32_t port,uint8_t mac[6]){
    uint32_t lo=e1000_read(port,0x5400u),hi=e1000_read(port,0x5404u);
    if(!(hi&(1u<<31))||hi==UINT32_MAX)return 0;
    for(unsigned i=0;i<4;i++)mac[i]=(uint8_t)(lo>>(8u*i));
    mac[4]=(uint8_t)hi;mac[5]=(uint8_t)(hi>>8);return mac_valid(mac);
}
int nx_net_inventory(NxNetInventory*out){
    if(!nx_net_inventory_with(out,cfg_read_bdf,0))return 0;
    int is_tcg=tcg(),is_vmware=vmware();
    /* Never access device registers on physical/unknown hosts. Only known
     * emulated Ethernet functions, assigned register windows and already
     * enabled PCI decode. E1000 uses an independently admitted uncached
     * mapping (QEMU's legacy E1000 I/O BAR is a stub). No busmaster/decode
     * or device-control changes for status. */
    if(!is_tcg&&!is_vmware)return 1;
    int rtl=out->adapter==NX_NET_ADAPTER_RTL8139&&out->io_base;
    int e1k=out->adapter==NX_NET_ADAPTER_E1000&&out->mmio_base&&(out->device==0x100eu||out->device==0x100fu);
    if(!rtl&&!e1k)return 1;
    out->driver=NX_NET_DRIVER_STATUS;
    uint32_t command=cfg_read_bdf(out->bus,out->slot,out->function,4,0);
    uint8_t mac[6];zero(mac,sizeof(mac));int valid=0;
    if(rtl){
        if(!(command&1u))return 1;
        uint8_t media=in8((uint16_t)(out->io_base+0x58));
        if(media!=255u)out->link=(media&4u)?NX_NET_LINK_DOWN:NX_NET_LINK_UP;
        for(unsigned i=0;i<6;i++)mac[i]=in8((uint16_t)(out->io_base+i));
        valid=mac_valid(mac);
    }else{
        if(!(command&2u)||!nx_net_mmio_allow(out->mmio_base,0x20000u))return 1;
        uint32_t status=e1000_read(out->mmio_base,8u);
        if(status!=UINT32_MAX)out->link=(status&2u)?NX_NET_LINK_UP:NX_NET_LINK_DOWN;
        valid=e1000_mac(out->mmio_base,mac);
    }
    if(valid){
        copy(out->mac,mac,6);out->flags|=NX_NET_MAC_VALID;
        if(is_tcg&&out->bus==0u&&out->function==0u&&(rtl||out->device==0x100eu)&&eq(mac,guestmac,6))out->driver=NX_NET_DRIVER_FIXTURE;
    }
    return 1;
}
static int rtl_reset(void){
    out8(io+0x37,0x10);for(uint32_t i=0;i<100000u;i++)if(!(in8(io+0x37)&0x10))return 1;return 0;
}
static int rtl_stop(void){
    if(active!=1u)return 0;
    /* Remove DMA capability before stopping/resetting. The fixture has
     * overwritten the previous context, so NEVER restore busmaster. */
    cfg_command(slot,(uint16_t)((old_command|1u)&~4u));
    int initially_disabled=!(cfg_read(slot,4)&4u);
    out16(io+0x3c,0);out8(io+0x37,0);
    int ok=rtl_reset();cfg_command(slot,(uint16_t)(old_command&~4u));
    int disabled=!(cfg_read(slot,4)&4u);active=0;return initially_disabled&&ok&&disabled;
}
static int rtl_init(NxNet*s){
    if(!tcg()){s->diagnostic=1;return 0;}
    if(active||e_dma_quarantined){s->diagnostic=7;return 0;}
    uintptr_t r=(uintptr_t)rxring,t=(uintptr_t)txbuf;
    if(r>UINT32_MAX-(sizeof(rxring)-1)||t>UINT32_MAX-(sizeof(txbuf)-1)){s->diagnostic=2;return 0;}
    unsigned match=0;uint8_t selected=0;uint16_t base=0;
    for(uint8_t d=0;d<32;d++){
        if(cfg_read(d,0)!=UINT32_C(0x813910ec)||(cfg_read(d,8)>>16)!=0x0200u||((cfg_read(d,0x0cu)>>16)&127u)!=0u)continue;
        uint32_t bar=cfg_read(d,0x10);if(!(bar&1u))continue;
        uint32_t port=bar&~3u;if(port<0x1000||port>0xff00||(port&255u))continue;
        selected=d;base=(uint16_t)port;match++;
    }
    if(match!=1){s->diagnostic=3;return 0;}
    slot=selected;io=base;old_command=(uint16_t)cfg_read(slot,4);
    /* Read the MAC before taking ownership. If decode is disabled, only
     * temporarily enable it when no preexisting busmaster is active. No
     * ring/device state is changed before identity is established. */
    if(!(old_command&1u)){
        if(old_command&4u){s->diagnostic=4;return 0;}
        cfg_command(slot,(uint16_t)(old_command|1u));
        if(!(cfg_read(slot,4)&1u)){cfg_command(slot,old_command);s->diagnostic=5;return 0;}
    }
    uint8_t mac[6];for(unsigned i=0;i<6;i++)mac[i]=in8(io+i);
    if(!eq(mac,guestmac,6)){if(!(old_command&1u))cfg_command(slot,old_command);s->diagnostic=4;return 0;}
    cfg_command(slot,(uint16_t)((old_command|1u)&~4u));active=1;
    /* Reset and initialize owned addresses while DMA capability is off. */
    if((cfg_read(slot,4)&5u)!=1u||!rtl_reset()){rtl_stop();s->diagnostic=5;return 0;}
    for(uint32_t i=0;i<sizeof(rxring);i++)rxring[i]=0;zero(&txbuf[0][0],sizeof(txbuf));
    rxoff=0;txslot=0;
    out16(io+0x3c,0);out16(io+0x3e,0xffff);
    out32(io+0x30,(uint32_t)r);
    for(unsigned i=0;i<4;i++)out32((uint16_t)(io+0x20+i*4),(uint32_t)(uintptr_t)txbuf[i]);
    /* 8KiB ring + tail padding, accept own unicast/broadcast; no promiscuous mode. */
    out32(io+0x44,0x0000e78au);out32(io+0x40,0x03000600u);
    cfg_command(slot,(uint16_t)(old_command|5u));
    if((cfg_read(slot,4)&5u)!=5u){rtl_stop();s->diagnostic=5;return 0;}
    out8(io+0x37,0x0c);
    return 1;
}
static int rtl_send(const uint8_t*p,uint32_t n){
    if(!active||n<60||n>1514)return -1;
    uint16_t tsd=(uint16_t)(io+0x10+txslot*4);uint32_t s=in32(tsd);if(!(s&0x2000u))return 0;
    copy(txbuf[txslot],p,n);__asm__ volatile("":::"memory");out32(tsd,n&0x1fffu);txslot=(txslot+1)&3u;return 1;
}
static int rtl_receive(uint8_t*out,uint32_t*len){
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
/* Legacy E1000 (QEMU 82540EM) isolated private-wire DMA driver. No
 * generic Ethernet, no VMware transport claim; uncached MMIO admission.
 * The only packets it can emit are the existing fixed peer ARP/UDP fixture. */
#define E_RX_N 64u
#define E_TX_N 8u
typedef struct {uint64_t address;uint16_t length,checksum;uint8_t status,errors;uint16_t special;} E1000Rx;
typedef struct {uint64_t address;uint16_t length;uint8_t cso,cmd,status,css;uint16_t special;} E1000Tx;
_Static_assert(sizeof(E1000Rx)==16,"legacy receive descriptor");
_Static_assert(sizeof(E1000Tx)==16,"legacy transmit descriptor");
static _Alignas(128) volatile E1000Rx e_rx[E_RX_N];
static _Alignas(128) volatile E1000Tx e_tx[E_TX_N];
static _Alignas(128) volatile uint8_t e_rxbuf[E_RX_N][2048];
static _Alignas(128) uint8_t e_txbuf[E_TX_N][1536];
static unsigned e_rxnext,e_txnext;
static void dma_fence(void){__asm__ volatile("mfence":::"memory");}
static int e_reset(void){
    uint32_t ctrl=e1000_read(mmio,0);if(ctrl==UINT32_MAX)return 0;
    e1000_write(mmio,0,ctrl|(1u<<26));
    for(unsigned i=0;i<100000u;i++){ctrl=e1000_read(mmio,0);if(ctrl!=UINT32_MAX&&!(ctrl&(1u<<26)))return 1;}
    return 0;
}
static int e_stop(void){
    if(active!=2u)return 0;
    cfg_command(slot,(uint16_t)((old_command|2u)&~4u));
    int initially_disabled=!(cfg_read(slot,4)&4u);
    e1000_write(mmio,0x0d8u,UINT32_MAX);
    e1000_write(mmio,0x100u,0);e1000_write(mmio,0x400u,0);
    /* QEMU models CTRL.RST as self-clearing, so explicitly remove every
     * owned ring before restoring old PCI decode; no stale DMA context. */
    e1000_write(mmio,0x2810u,0);e1000_write(mmio,0x2818u,0);e1000_write(mmio,0x2808u,0);
    e1000_write(mmio,0x2800u,0);e1000_write(mmio,0x2804u,0);
    e1000_write(mmio,0x3810u,0);e1000_write(mmio,0x3818u,0);e1000_write(mmio,0x3808u,0);
    e1000_write(mmio,0x3800u,0);e1000_write(mmio,0x3804u,0);
    /* Our fixture has overwritten the old device context; busmaster must
     * remain disabled regardless of reset outcome. */
    int ok=e_reset();cfg_command(slot,(uint16_t)(old_command&~4u));
    int disabled=!(cfg_read(slot,4)&4u);active=0;
    int clean=initially_disabled&&ok&&disabled;
    if(!clean)e_dma_quarantined=1;return clean;
}
static int e_read_eeprom_mac(uint8_t mac[6]){
    /* Only the emulated 82540EM EERD read command; no EEPROM writes. */
    for(unsigned w=0;w<3;w++){
        e1000_write(mmio,0x14u,1u|(w<<8));
        uint32_t v=0;int done=0;
        for(unsigned j=0;j<10000u;j++){v=e1000_read(mmio,0x14u);if(v==UINT32_MAX)return 0;if(v&0x10u){done=1;break;}}
        if(!done)return 0;
        mac[2*w]=(uint8_t)(v>>16);mac[2*w+1]=(uint8_t)(v>>24);
    }
    return mac_valid(mac);
}
static int fits_dma(const volatile void*p,size_t n){return (uintptr_t)p<=UINT32_MAX-(n-1u);}
static int e_init(NxNet*s,uint8_t selected,int generic,uint8_t *observed_mac){
    if(active||e_dma_quarantined){s->diagnostic=7;return 0;}
    if(!fits_dma(e_rx,sizeof(e_rx))||!fits_dma(e_tx,sizeof(e_tx))||
       !fits_dma(e_rxbuf,sizeof(e_rxbuf))||!fits_dma(e_txbuf,sizeof(e_txbuf))){s->diagnostic=2;return 0;}
    NxNetInventory q={0};q.bus=0;q.slot=selected;q.function=0;q.device=0x100e;q.adapter=NX_NET_ADAPTER_E1000;
    uint32_t base=inventory_mmio(cfg_read_bdf,0,&q);if(!base||!nx_net_mmio_allow(base,0x20000u)){s->diagnostic=3;return 0;}
    slot=selected;mmio=base;old_command=(uint16_t)cfg_read(slot,4);
    /* Distinct reason for prior PCI DMA ownership; no config write. */
    if(generic&&(old_command&4u)){s->diagnostic=8;return 0;}
    /* Observe MAC with decode already enabled whenever possible. A temporary
     * memory-decode-only change is allowed only if no prior DMA is active;
     * on generic-MAC refusal this restores the untouched, non-DMA state. */
    if(!(old_command&2u)){
        if(old_command&4u){s->diagnostic=4;return 0;}
        cfg_command(slot,(uint16_t)(old_command|2u));
        if(!(cfg_read(slot,4)&2u)){cfg_command(slot,old_command);s->diagnostic=5;return 0;}
    }
    uint8_t mac[6];if((!e1000_mac(mmio,mac)&&!e_read_eeprom_mac(mac))||(!generic&&!eq(mac,guestmac,6))){
        if(!(old_command&2u))cfg_command(slot,old_command);s->diagnostic=4;return 0;
    }
    cfg_command(slot,(uint16_t)((old_command|2u)&~4u));active=2;
    if((cfg_read(slot,4)&6u)!=2u||!e_reset()){e_stop();s->diagnostic=5;return 0;}
    e1000_write(mmio,0x0d8u,UINT32_MAX);(void)e1000_read(mmio,0x0c0u);
    e1000_write(mmio,0x100u,0);e1000_write(mmio,0x400u,0);
    /* Fixed known MAC (captured from the virtual adapter), no promiscuous
     * reception. Receive own unicast plus broadcast only. */
    uint32_t lo=(uint32_t)mac[0]|(uint32_t)mac[1]<<8|(uint32_t)mac[2]<<16|(uint32_t)mac[3]<<24;
    e1000_write(mmio,0x5400u,lo);e1000_write(mmio,0x5404u,(uint32_t)mac[4]|(uint32_t)mac[5]<<8|(1u<<31));
    e1000_write(mmio,0,e1000_read(mmio,0)|(1u<<6));
    for(unsigned i=0;i<E_RX_N;i++){
        e_rx[i].address=(uintptr_t)e_rxbuf[i];e_rx[i].length=0;e_rx[i].checksum=0;e_rx[i].status=0;e_rx[i].errors=0;e_rx[i].special=0;
    }
    for(unsigned i=0;i<E_TX_N;i++){
        e_tx[i].address=(uintptr_t)e_txbuf[i];e_tx[i].length=0;e_tx[i].cso=0;e_tx[i].cmd=0;e_tx[i].status=1;e_tx[i].css=0;e_tx[i].special=0;
    }
    dma_fence();e_rxnext=e_txnext=0;
    e1000_write(mmio,0x2800u,(uint32_t)(uintptr_t)e_rx);e1000_write(mmio,0x2804u,0);
    e1000_write(mmio,0x2808u,sizeof(e_rx));e1000_write(mmio,0x2810u,0);e1000_write(mmio,0x2818u,E_RX_N-1u);
    e1000_write(mmio,0x3800u,(uint32_t)(uintptr_t)e_tx);e1000_write(mmio,0x3804u,0);
    e1000_write(mmio,0x3808u,sizeof(e_tx));e1000_write(mmio,0x3810u,0);e1000_write(mmio,0x3818u,0);
    e1000_write(mmio,0x410u,10u|(8u<<10)|(6u<<20));
    cfg_command(slot,(uint16_t)(old_command|6u));
    if((cfg_read(slot,4)&6u)!=6u){e_stop();s->diagnostic=5;return 0;}
    /* Transmit short-frame padding; 2048-byte actual receive buffers,
     * strip Ethernet CRC, broadcast accepted; no promiscuous/jumbo mode. */
    e1000_write(mmio,0x400u,0x0004010au);e1000_write(mmio,0x100u,0x04008002u);
    if(!(e1000_read(mmio,0x400u)&2u)||!(e1000_read(mmio,0x100u)&2u)){e_stop();s->diagnostic=5;return 0;}
    if(observed_mac)copy(observed_mac,mac,6);
    return 1;
}
static int e_send(const uint8_t*p,uint32_t n){
    if(active!=2u||n<60u||n>1514u)return -1;
    unsigned i=e_txnext;if(!(e_tx[i].status&1u))return 0;
    copy(e_txbuf[i],p,n);e_tx[i].length=(uint16_t)n;e_tx[i].cso=0;e_tx[i].css=0;e_tx[i].special=0;
    e_tx[i].cmd=0x0bu;/* EOP | IFCS | RS */ e_tx[i].status=0;dma_fence();
    e_txnext=(i+1u)%E_TX_N;e1000_write(mmio,0x3818u,e_txnext);return 1;
}
static int e_receive(uint8_t*out,uint32_t*len){
    if(active!=2u)return -1;unsigned i=e_rxnext;
    uint8_t st=e_rx[i].status;if(!(st&1u))return 0;
    dma_fence();uint16_t n=e_rx[i].length;
    if(!(st&2u)||e_rx[i].errors||n<60u||n>1514u)return -1;
    for(unsigned j=0;j<n;j++)out[j]=e_rxbuf[i][j];*len=n;
    e_rx[i].length=0;e_rx[i].checksum=0;e_rx[i].errors=0;e_rx[i].special=0;e_rx[i].status=0;
    dma_fence();e1000_write(mmio,0x2818u,i);e_rxnext=(i+1u)%E_RX_N;return 1;
}
static int init_nic(NxNet*s){
    /* Active DMA is deliberately limited to an explicitly configured QEMU
     * TCG fixture, on bus0 function0 with its fixed MAC and one supported NIC. */
    if(!tcg()){s->diagnostic=1;return 0;}
    if(active||e_dma_quarantined){s->diagnostic=7;return 0;}
    unsigned matches=0;uint32_t chosen=0;uint8_t device=0;
    for(uint8_t d=0;d<32;d++){
        uint32_t id=cfg_read(d,0);
        if((id==UINT32_C(0x813910ec)||id==UINT32_C(0x100e8086))&&(cfg_read(d,8)>>16)==0x0200u&&((cfg_read(d,0x0cu)>>16)&127u)==0u){
            matches++;chosen=id;device=d;
        }
    }
    if(matches!=1u){s->diagnostic=3;return 0;}
    return chosen==UINT32_C(0x100e8086)?e_init(s,device,0,0):rtl_init(s);
}
static int stop_nic(void){return active==2u?e_stop():active==1u?rtl_stop():0;}
static int send_frame(const uint8_t*p,uint32_t n){return active==2u?e_send(p,n):rtl_send(p,n);}
static int receive_frame(uint8_t*out,uint32_t*len){return active==2u?e_receive(out,len):rtl_receive(out,len);}
int nx_net_native_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick){
    if(active||e_dma_quarantined)return 0;
    if(!nx_net_protocol_begin(s,n,mask,tick))return 0;
    if(!init_nic(s)){s->status=NX_NET_DEVICE;return 0;}return 1;
}
static uint32_t finish(NxNet*s,uint32_t status){
    if(!stop_nic()){s->diagnostic=7;s->count=0;status=NX_NET_DEVICE;}
    return s->status=status;
}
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
/* Only explicit TCG E1000 admission. A generic MAC is not by itself
 * evidence of a trusted hypervisor, or permission to replace existing DMA. */
static uint32_t dhcp_finish(NxDhcp*s){
    if(dhcp_owner!=s)return nx_dhcp_fail(s,NX_DHCP_DEVICE);
    int stopped=e_stop();dhcp_owner=0;s->dma_stopped=(uint32_t)stopped;
    if(!stopped){s->diagnostic=7;return nx_dhcp_fail(s,NX_DHCP_DEVICE);}
    return s->status;
}
int nx_dhcp_native_begin(NxDhcp*s,uint64_t tick){
    if(!s||nx_dhcp_active(s))return 0;
    uint32_t previous=s->xid;
    nx_dhcp_fail(s,NX_DHCP_DEVICE);s->dma_stopped=0;s->diagnostic=0;s->tx=s->rx=s->ignored=0;
    if(!tcg()){s->diagnostic=1;return 0;}
    if(active||dhcp_owner||e_dma_quarantined){s->diagnostic=7;return 0;}
    NxNetInventory q;
    if(!nx_net_inventory_with(&q,cfg_read_bdf,0)||q.devices!=1u||
       q.flags&NX_NET_SCAN_INCOMPLETE||!(q.flags&NX_NET_MMIO_BAR_VALID)||
       q.adapter!=NX_NET_ADAPTER_E1000||q.vendor!=0x8086u||q.device!=0x100eu||
       q.bus||q.function||q.subclass){s->diagnostic=3;return 0;}
    NxNet setup={0};uint8_t mac[6];
    if(!e_init(&setup,q.slot,1,mac)){s->diagnostic=setup.diagnostic;return 0;}
    uint32_t lo,hi;__asm__ volatile("rdtsc":"=a"(lo),"=d"(hi));
    uint32_t xid=lo^hi^(uint32_t)tick^(uint32_t)s->seq;
    if(!xid||xid==previous)xid=previous==UINT32_MAX?1u:previous+1u;
    if(!nx_dhcp_begin(s,mac,xid,tick)){
        s->dma_stopped=(uint32_t)e_stop();s->diagnostic=7;
        return 0;
    }
    dhcp_owner=s;return 1;
}
uint32_t nx_dhcp_native_step(NxDhcp*s,uint64_t tick){
    if(!s)return NX_DHCP_DEVICE;
    if(!nx_dhcp_active(s))return s->status;
    if(dhcp_owner!=s||active!=2u){s->diagnostic=7;return nx_dhcp_fail(s,NX_DHCP_DEVICE);}
    nx_dhcp_deadline(s,tick);
    if(!nx_dhcp_active(s))return dhcp_finish(s);
    uint8_t frame[NX_DHCP_MAX_FRAME];uint32_t n=nx_dhcp_frame(s,tick,frame,sizeof(frame));
    if(n){int r=e_send(frame,n);if(r<0){s->diagnostic=6;nx_dhcp_fail(s,NX_DHCP_DEVICE);return dhcp_finish(s);}
        if(r&&!nx_dhcp_sent(s,tick)){s->diagnostic=6;nx_dhcp_fail(s,NX_DHCP_DEVICE);return dhcp_finish(s);}}
    for(unsigned i=0;i<4;i++){
        int r=e_receive(frame,&n);
        if(r<0){s->diagnostic=6;nx_dhcp_fail(s,NX_DHCP_DEVICE);return dhcp_finish(s);}
        if(!r)break;
        nx_dhcp_receive(s,frame,n,tick);
        if(!nx_dhcp_active(s))return dhcp_finish(s);
    }
    return s->status;
}
void nx_dhcp_native_cancel(NxDhcp*s){
    if(!s)return;nx_dhcp_fail(s,NX_DHCP_CANCELED);
    if(dhcp_owner==s)(void)dhcp_finish(s);
}
#else
int nx_net_inventory(NxNetInventory*out){if(!out)return 0;zero((uint8_t*)out,sizeof(*out));out->version=1;return 1;}
int nx_net_native_begin(NxNet*s,uint64_t n,uint64_t mask,uint64_t tick){(void)s;(void)n;(void)mask;(void)tick;return 0;}
uint32_t nx_net_native_step(NxNet*s,uint64_t tick){(void)s;(void)tick;return NX_NET_DEVICE;}
#endif
