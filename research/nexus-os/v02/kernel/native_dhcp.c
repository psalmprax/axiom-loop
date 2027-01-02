/* Bounded RFC 2131/2132 subset: direct server, DISCOVER/OFFER/REQUEST/ACK,
 * and on-link gateway ARP. No relay, overload, fragmentation, DNS queries,
 * renewal or ongoing route. DHCP and ARP are unauthenticated protocols;
 * exact transaction and peer binding refuse malformed/stale traffic, not
 * a malicious on-link server impersonating the selected peer. */
#include "native_dhcp.h"
#include <stddef.h>
static void z(void*p,size_t n){uint8_t*q=p;while(n--)*q++=0;}
static void cp(void*p,const void*q,size_t n){uint8_t*a=p;const uint8_t*b=q;while(n--)*a++=*b++;}
static int eq(const void*p,const void*q,size_t n){const uint8_t*a=p,*b=q;while(n--)if(*a++!=*b++)return 0;return 1;}
static uint16_t g16(const uint8_t*p){return (uint16_t)((uint16_t)p[0]<<8|p[1]);}
static uint32_t g32(const uint8_t*p){return (uint32_t)p[0]<<24|(uint32_t)p[1]<<16|(uint32_t)p[2]<<8|p[3];}
static void p16(uint8_t*p,uint16_t v){p[0]=(uint8_t)(v>>8);p[1]=(uint8_t)v;}
static void p32(uint8_t*p,uint32_t v){p[0]=(uint8_t)(v>>24);p[1]=(uint8_t)(v>>16);p[2]=(uint8_t)(v>>8);p[3]=(uint8_t)v;}
static uint32_t sum(uint32_t s,const uint8_t*p,uint32_t n){while(n>=2){s+=g16(p);p+=2;n-=2;}if(n)s+=(uint32_t)*p<<8;while(s>>16)s=(s&65535u)+(s>>16);return s;}
static uint16_t ip_ck(const uint8_t*p){return (uint16_t)~sum(0,p,20);}
static uint16_t udp_ck(const uint8_t*ip,const uint8_t*p,uint16_t n){uint32_t s=sum(0,ip+12,8);return (uint16_t)~sum(s+17u+n,p,n);}
static const uint8_t broadcast[6]={255,255,255,255,255,255};
static int mac_ok(const uint8_t*m){unsigned nonzero=0;for(unsigned i=0;i<6;i++)nonzero|=m[i];return nonzero&&!(m[0]&1u);}
static int ip_ok(uint32_t ip){unsigned a=ip>>24;return a&&a<224u&&a!=127u;}
static int endpoint(uint32_t ip,uint32_t mask){
    uint32_t host=ip&~mask;return ip_ok(ip)&&host&&host!=~mask;
}
static int config_ok(const NxDhcpConfig*c){
    uint32_t hm=~c->mask;
    if(!c->mask||hm<3u||(hm&(hm+1u))||!endpoint(c->address,c->mask)||
       !endpoint(c->router,c->mask)||c->router==c->address||
       (c->address&c->mask)!=(c->router&c->mask)||!ip_ok(c->server)||
       (c->dns&&!ip_ok(c->dns))||c->lease_seconds<60u||c->lease_seconds>31536000u)return 0;
    return 1;
}
static void next_phase(NxDhcp*s,uint32_t status,uint64_t tick){s->status=status;s->phase_start=tick;s->last_send=tick;s->attempts=0;}
static void inc(uint32_t*p){if(*p<UINT32_MAX)(*p)++;}
int nx_dhcp_active(const NxDhcp*s){return s&&s->status>=NX_DHCP_DISCOVER&&s->status<=NX_DHCP_ARP;}
int nx_dhcp_begin(NxDhcp*s,const uint8_t mac[6],uint32_t xid,uint64_t tick){
    if(!s||!mac||!mac_ok(mac)||!xid||nx_dhcp_active(s)||s->seq==UINT64_MAX)return 0;
    uint64_t seq=s->seq+1u;uint8_t m[6];cp(m,mac,6);z(s,sizeof(*s));s->seq=seq;s->xid=xid;s->started=tick;cp(s->mac,m,6);
    next_phase(s,NX_DHCP_DISCOVER,tick);return 1;
}
uint32_t nx_dhcp_fail(NxDhcp*s,uint32_t status){
    if(!s)return NX_DHCP_DEVICE;
    if(status<NX_DHCP_REFUSED||status>NX_DHCP_CANCELED)status=NX_DHCP_REFUSED;
    s->status=status;s->attempts=0;z(&s->candidate,sizeof(s->candidate));z(&s->lease,sizeof(s->lease));
    z(s->gateway_mac,6);z(s->server_mac,6);s->lease_tick=0;return status;
}
static int dead(const NxDhcp*s,uint64_t tick){
    return tick<s->started||tick<s->phase_start||tick<s->last_send||
           tick-s->started>=NX_DHCP_TOTAL_TIMEOUT||tick-s->phase_start>=NX_DHCP_PHASE_TIMEOUT;
}
uint32_t nx_dhcp_deadline(NxDhcp*s,uint64_t tick){
    if(!s)return NX_DHCP_DEVICE;
    if(nx_dhcp_active(s)&&dead(s,tick))return nx_dhcp_fail(s,NX_DHCP_TIMEOUT);
    return s->status;
}
static int due(const NxDhcp*s,uint64_t tick){return nx_dhcp_active(s)&&!dead(s,tick)&&s->attempts<3u&&(!s->attempts||tick-s->last_send>=NX_DHCP_RETRY);}
int nx_dhcp_sent(NxDhcp*s,uint64_t tick){if(!due(s,tick))return 0;s->attempts++;inc(&s->tx);s->last_send=tick;return 1;}
static uint32_t dhcp_packet(const NxDhcp*s,uint64_t tick,uint8_t*out,uint32_t cap){
    if(!out||cap<NX_DHCP_TX_BYTES||(s->status==NX_DHCP_REQUEST&&!config_ok(&s->candidate)))return 0;
    z(out,NX_DHCP_TX_BYTES);cp(out,broadcast,6);cp(out+6,s->mac,6);p16(out+12,0x800);
    uint8_t*ip=out+14;ip[0]=0x45;p16(ip+2,328);p16(ip+4,(uint16_t)s->xid);p16(ip+6,0x4000);ip[8]=64;ip[9]=17;
    p32(ip+16,UINT32_MAX);p16(ip+10,ip_ck(ip));
    uint8_t*udp=ip+20;p16(udp,68);p16(udp+2,67);p16(udp+4,308);
    uint8_t*b=udp+8;b[0]=1;b[1]=1;b[2]=6;p32(b+4,s->xid);p16(b+8,(uint16_t)((tick-s->started)/NX_DHCP_TICKS_PER_SECOND));p16(b+10,0x8000);cp(b+28,s->mac,6);p32(b+236,0x63825363);
    unsigned i=240;b[i++]=53;b[i++]=1;b[i++]=s->status==NX_DHCP_DISCOVER?1:3;
    b[i++]=61;b[i++]=7;b[i++]=1;cp(b+i,s->mac,6);i+=6;
    if(s->status==NX_DHCP_REQUEST){b[i++]=50;b[i++]=4;p32(b+i,s->candidate.address);i+=4;b[i++]=54;b[i++]=4;p32(b+i,s->candidate.server);i+=4;}
    b[i++]=55;b[i++]=5;b[i++]=1;b[i++]=3;b[i++]=6;b[i++]=51;b[i++]=54;
    b[i++]=57;b[i++]=2;p16(b+i,576);i+=2;b[i]=255;
    uint16_t c=udp_ck(ip,udp,308);p16(udp+6,c?c:65535u);return NX_DHCP_TX_BYTES;
}
static uint32_t arp_packet(const NxDhcp*s,uint8_t*out,uint32_t cap){
    if(!out||cap<60u||!config_ok(&s->lease))return 0;
    z(out,60);cp(out,broadcast,6);cp(out+6,s->mac,6);p16(out+12,0x806);
    p16(out+14,1);p16(out+16,0x800);out[18]=6;out[19]=4;p16(out+20,1);
    cp(out+22,s->mac,6);p32(out+28,s->lease.address);p32(out+38,s->lease.router);return 60;
}
uint32_t nx_dhcp_frame(const NxDhcp*s,uint64_t tick,uint8_t*out,uint32_t cap){
    if(!due(s,tick)||!mac_ok(s->mac))return 0;
    return s->status==NX_DHCP_ARP?arp_packet(s,out,cap):dhcp_packet(s,tick,out,cap);
}
/* All parsing uses length checks before indexing. Ethernet pad past IP length
 * is ignored, but hidden TLV data after the END option is refused. */
static int options(const uint8_t*p,uint32_t n,NxDhcpConfig*c,unsigned*type){
    unsigned seen=0,end=0;*type=0;
    for(uint32_t i=0;i<n;){
        unsigned tag=p[i++];if(!tag)continue;
        if(tag==255u){end=1;while(i<n)if(p[i++])return 0;break;}
        if(i==n)return 0;
        unsigned len=p[i++];if(len>n-i)return 0;
        const uint8_t*v=p+i;i+=len;unsigned bit=0;
        switch(tag){
        case 53:bit=1;if(len!=1)return 0;*type=v[0];break;
        case 54:bit=2;if(len!=4)return 0;c->server=g32(v);break;
        case 1:bit=4;if(len!=4)return 0;c->mask=g32(v);break;
        case 3:case 6:bit=tag==3?8u:16u;if(!len||len%4u)return 0;
            for(unsigned j=0;j<len;j+=4)if(!ip_ok(g32(v+j)))return 0;
            if(tag==3)c->router=g32(v);else c->dns=g32(v);break;
        case 51:bit=32;if(len!=4)return 0;c->lease_seconds=g32(v);break;
        case 52:return 0; /* option overload / relay not supported */
        default:break;
        }
        if(bit&seen)return 0;
        seen|=bit;
    }
    if(!end||!(seen&1u)||!(seen&2u)||!ip_ok(c->server))return 0;
    if(*type==6u)return !(seen&~(1u|2u))&&!c->address;
    if(*type!=2u&&*type!=5u)return 0;
    return (seen&47u)==47u&&config_ok(c);
}
static int dhcp_response(const NxDhcp*s,const uint8_t*p,uint32_t n,NxDhcpConfig*c,unsigned*type){
    if(!p||n<14u+20u+8u+240u||n>NX_DHCP_MAX_FRAME||
       (!eq(p,broadcast,6)&&!eq(p,s->mac,6))||!mac_ok(p+6)||eq(p+6,s->mac,6)||g16(p+12)!=0x800u)return 0;
    const uint8_t*ip=p+14;uint32_t ilen=g16(ip+2);
    if(ip[0]!=0x45||ilen<20u+8u+240u||ilen>n-14u||!ip[8]||ip[9]!=17u||
       (g16(ip+6)&0xbfffu)||ip_ck(ip))return 0;
    const uint8_t*udp=ip+20;uint16_t ulen=g16(udp+4);
    if(g16(udp)!=67u||g16(udp+2)!=68u||ulen!=ilen-20u||(g16(udp+6)&&udp_ck(ip,udp,ulen)))return 0;
    const uint8_t*b=udp+8;uint32_t bn=ulen-8u;
    if(b[0]!=2u||b[1]!=1u||b[2]!=6u||b[3]||g32(b+4)!=s->xid||
       g32(b+12)||g32(b+24)||!eq(b+28,s->mac,6)||g32(b+236)!=0x63825363u)return 0;
    z(c,sizeof(*c));c->address=g32(b+16);
    if(!options(b+240,bn-240u,c,type)||g32(ip+12)!=c->server)return 0;
    uint32_t dst=g32(ip+16);
    return dst==UINT32_MAX||(c->address&&dst==c->address);
}
static int selected(const NxDhcp*s,const NxDhcpConfig*c,const uint8_t*p){
    return c->server==s->candidate.server&&eq(p+6,s->server_mac,6);
}
static int arp_response(const NxDhcp*s,const uint8_t*p,uint32_t n){
    return p&&n>=42u&&n<=NX_DHCP_MAX_FRAME&&eq(p,s->mac,6)&&mac_ok(p+6)&&!eq(p+6,s->mac,6)&&
           g16(p+12)==0x806u&&g16(p+14)==1u&&g16(p+16)==0x800u&&p[18]==6u&&p[19]==4u&&g16(p+20)==2u&&
           eq(p+22,p+6,6)&&g32(p+28)==s->lease.router&&eq(p+32,s->mac,6)&&g32(p+38)==s->lease.address;
}
uint32_t nx_dhcp_receive(NxDhcp*s,const uint8_t*p,uint32_t n,uint64_t tick){
    if(!s)return NX_DHCP_DEVICE;
    if(!nx_dhcp_active(s))return s->status;
    if(dead(s,tick))return nx_dhcp_fail(s,NX_DHCP_TIMEOUT);
    inc(&s->rx);
    if(!s->attempts){inc(&s->ignored);return s->status;}
    if(s->status==NX_DHCP_ARP){
        if(arp_response(s,p,n)){cp(s->gateway_mac,p+6,6);s->status=NX_DHCP_VERIFIED;return s->status;}
        inc(&s->ignored);return s->status;
    }
    NxDhcpConfig c;unsigned type=0;
    if(!dhcp_response(s,p,n,&c,&type)){inc(&s->ignored);return s->status;}
    if(s->status==NX_DHCP_DISCOVER&&type==2u){
        s->candidate=c;cp(s->server_mac,p+6,6);next_phase(s,NX_DHCP_REQUEST,tick);return s->status;
    }
    if(s->status==NX_DHCP_REQUEST&&selected(s,&c,p)){
        if(type==6u)return nx_dhcp_fail(s,NX_DHCP_REFUSED);
        if(type==5u&&c.address==s->candidate.address&&c.mask==s->candidate.mask&&
           c.router==s->candidate.router&&c.dns==s->candidate.dns){
            s->lease=c;s->lease_tick=tick;next_phase(s,NX_DHCP_ARP,tick);return s->status;
        }
    }
    inc(&s->ignored);return s->status;
}
int nx_dhcp_receipt_valid(const NxDhcp*s,uint64_t tick){
    return s&&s->status==NX_DHCP_VERIFIED&&s->dma_stopped&&config_ok(&s->lease)&&mac_ok(s->gateway_mac)&&
           tick>=s->lease_tick&&tick-s->lease_tick<(uint64_t)s->lease.lease_seconds*NX_DHCP_TICKS_PER_SECOND;
}
