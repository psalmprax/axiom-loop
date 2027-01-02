/* Included after R10 services helpers, before command dispatcher.
 * No general routing or device access; fixed isolated Ethernet test peer. */
#include "native_net.h"
#include "native_dhcp.h"
static NxDhcp nx_dhcp;
static NxNet nx_net;
static int net_decimal(const char*s,uint64_t*out){if(!*s)return 0;uint64_t n=0;for(;*s;s++){if(*s<'0'||*s>'9'||n>(UINT64_MAX-(unsigned)(*s-'0'))/10)return 0;n=n*10+(unsigned)(*s-'0');}*out=n;return 1;}
static void net_result(void){char b[128];strcopy(b,"Verified native UDP parity odd count/N: ",sizeof(b));unsigned at=append_uint(b,strn(b),sizeof(b),nx_net.count);strcopy(b+at," / ",sizeof(b)-at);append_uint(b,strn(b),sizeof(b),nx_net.n);reply(b);}
static void net_report_status(void){serial("NX11:NET_STATUS:");serial_num(nx_net.seq);serial(":");serial_num(nx_net.status);serial(":");serial_num(nx_net.diagnostic);serial("\r\n");if(nx_net.status==NX_NET_VERIFIED)net_result();else reply(nx_net.status==NX_NET_ARP||nx_net.status==NX_NET_REPLY?"Native isolated Ethernet request pending.":"Native Ethernet idle/refused; no result admitted.");}
/* Keep fixture reports distinct from actual PCI/media observation. */
static void net_report_inventory(void){
    NxNetInventory q;if(!nx_net_inventory(&q)){reply("Network inventory unavailable.");serial("NX15:NET_INVENTORY_FAILED\r\n");return;}
    serial("NX15:NET_INVENTORY:");serial_num(q.devices);serial(":");serial_num(q.adapter);serial(":");serial_num(q.link);serial(":");serial_num(q.driver);serial(":");serial_num(q.flags);
    serial(":");serial_num(q.vendor);serial(":");serial_num(q.device);serial(":");serial_num(q.bus);serial(":");serial_num(q.slot);serial(":");serial_num(q.function);
    for(unsigned i=0;i<6;i++){serial(":");serial_num(q.mac[i]);}serial("\r\n");
    if(!q.devices){reply(q.flags&NX_NET_SCAN_INCOMPLETE?"PCI network scan incomplete; adapter not yet identified.":"No PCI network adapter observed. IP and Internet unavailable.");return;}
    if(q.adapter==NX_NET_ADAPTER_VMXNET3){reply("VMXNET3 detected; driver not implemented. IP and Internet unverified.");return;}
    if(!q.driver){reply("Network controller detected; no admitted transport. IP and Internet unverified.");return;}
    if(q.link==NX_NET_LINK_UP)reply("Virtual Ethernet link observed UP; IP and Internet unverified.");
    else if(q.link==NX_NET_LINK_DOWN)reply("Virtual Ethernet link observed DOWN; IP and Internet unverified.");
    else reply("Virtual Ethernet detected; link unknown; IP and Internet unverified.");
}
static void dhcp_field(uint64_t value){serial(":");serial_num(value);}
static void dhcp_ipstr(uint32_t ip,char b[16]){
    unsigned at=0;b[0]=0;
    for(unsigned i=0;i<4;i++){if(i)b[at++]='.';b[at]=0;at=append_uint(b,at,16,(ip>>(24-8*i))&255u);}
}
static void dhcp_status(void){
    int valid=nx_dhcp_receipt_valid(&nx_dhcp,nx_ticks);
    serial("NX17:DHCP_IP:");serial_num((unsigned)valid);dhcp_field(nx_dhcp.status);dhcp_field(nx_dhcp.seq);serial("\r\n");
    if(!valid){reply("No valid recorded DHCP/ARP lease. No active IP or Internet route.");return;}
    char b[128],ip[16];strcopy(b,"Recorded IP ",sizeof(b));
    dhcp_ipstr(nx_dhcp.lease.address,ip);strcopy(b+strn(b),ip,sizeof(b)-strn(b));
    strcopy(b+strn(b),"; gateway ",sizeof(b)-strn(b));
    dhcp_ipstr(nx_dhcp.lease.router,ip);strcopy(b+strn(b),ip,sizeof(b)-strn(b));
    strcopy(b+strn(b),"; DMA stopped (not an active route).",sizeof(b)-strn(b));reply(b);
}
static void dhcp_poll(void){
    if(!nx_dhcp_active(&nx_dhcp))return;
    unsigned s=nx_dhcp_native_step(&nx_dhcp,nx_ticks);
    if(nx_dhcp_active(&nx_dhcp))return;
    if(s==NX_DHCP_VERIFIED&&nx_dhcp_receipt_valid(&nx_dhcp,nx_ticks)){
        serial("NX17:DHCP_VERIFIED:");serial_num(nx_dhcp.seq);
        dhcp_field(nx_dhcp.lease.address);dhcp_field(nx_dhcp.lease.mask);dhcp_field(nx_dhcp.lease.router);
        dhcp_field(nx_dhcp.lease.dns);dhcp_field(nx_dhcp.lease.server);dhcp_field(nx_dhcp.lease.lease_seconds);
    }else{
        serial("NX17:DHCP_FAILED:");serial_num(nx_dhcp.seq);dhcp_field(s);dhcp_field(nx_dhcp.diagnostic);
    }
    dhcp_field(nx_dhcp.tx);dhcp_field(nx_dhcp.rx);dhcp_field(nx_dhcp.ignored);dhcp_field(nx_dhcp.dma_stopped);serial("\r\n");
    dhcp_status();
}
static void net_poll(void){
    dhcp_poll();
    if(nx_net.status!=NX_NET_ARP&&nx_net.status!=NX_NET_REPLY)return;
    unsigned s=nx_net_native_step(&nx_net,nx_ticks);
    if(s==NX_NET_ARP||s==NX_NET_REPLY)return;
    if(s==NX_NET_VERIFIED){serial("NX11:NET_VERIFIED:");serial_num(nx_net.seq);serial(":");serial_num(nx_net.n);serial(":");serial_num(nx_net.mask);serial(":");serial_num(nx_net.count);serial(":");serial_num(nx_net.tx);serial(":");serial_num(nx_net.rx);serial(":");serial_num(nx_net.ignored);serial("\r\n");net_result();}
    else{serial("NX11:NET_FAILED:");serial_num(nx_net.seq);serial(":");serial_num(s);serial(":");serial_num(nx_net.diagnostic);serial(":");serial_num(nx_net.tx);serial(":");serial_num(nx_net.rx);serial(":");serial_num(nx_net.ignored);serial("\r\n");reply(s==NX_NET_TIMEOUT?"Native Ethernet request timed out; no result admitted.":"Native Ethernet invalid result or device error; no result admitted.");}
}
static int net_command(const char*cmd,const char*path,char*p){
    if(same(cmd,"netinfo")){if(*path||*p){reply("Usage: netinfo");serial("NX11:NET_INPUT_REFUSED\r\n");}else net_report_inventory();return 1;}
    if(same(cmd,"netstatus")){if(*path||*p){reply("Usage: netstatus");serial("NX11:NET_INPUT_REFUSED\r\n");}else net_report_status();return 1;}
    if(same(cmd,"netdhcp")||same(cmd,"netip")||same(cmd,"netdhcpcancel")){
        if(*path||*p){reply("Usage: netdhcp | netip | netdhcpcancel");serial("NX17:DHCP_INPUT_REFUSED\r\n");return 1;}
        if(same(cmd,"netip")){dhcp_status();return 1;}
        if(same(cmd,"netdhcpcancel")){nx_dhcp_native_cancel(&nx_dhcp);dhcp_status();return 1;}
        if(nx_dhcp_active(&nx_dhcp)||nx_net.status==NX_NET_ARP||nx_net.status==NX_NET_REPLY){reply("Native network busy.");serial("NX17:DHCP_BUSY\r\n");return 1;}
        if(!nx_dhcp_native_begin(&nx_dhcp,nx_ticks)){serial("NX17:DHCP_UNAVAILABLE:");serial_num(nx_dhcp.diagnostic);serial("\r\n");reply("Experimental DHCP requires one QEMU TCG 82540EM; no VMware/physical DMA attempted.");return 1;}
        serial("NX17:DHCP_STARTED:");serial_num(nx_dhcp.seq);dhcp_field(nx_dhcp.xid);serial("\r\n");
        reply("Experimental DHCP and gateway ARP pending. No Internet connection is implied.");return 1;
    }
    if(!same(cmd,"netcalc"))return 0;
    uint64_t n,mask;char*ms=word(&p);while(*p==' ')p++;
    if(*p||!net_decimal(path,&n)||!net_decimal(ms,&mask)||!n||n>NX_NET_MAX_N){reply("Usage: netcalc N MASK, 1..100000000.");serial("NX11:NET_INPUT_REFUSED\r\n");return 1;}
    if(nx_dhcp_active(&nx_dhcp)||nx_net.status==NX_NET_ARP||nx_net.status==NX_NET_REPLY){reply("Native network busy.");serial("NX11:NET_BUSY\r\n");return 1;}
    if(!nx_net_native_begin(&nx_net,n,mask,nx_ticks)){serial("NX11:NET_UNAVAILABLE:");serial_num(nx_net.diagnostic);serial("\r\n");reply("Opt-in QEMU TCG isolated Ethernet fixture unavailable; no physical network attempted.");return 1;}
    serial("NX11:NET_STARTED:");serial_num(nx_net.seq);serial(":");serial_num(n);serial("\r\n");reply("Native ARP/UDP request pending; host result must match exact mathematical oracle.");return 1;
}
