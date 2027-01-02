/* Read-only native PCI/link inventory display. No SSID scan, DHCP, routing,
 * Internet assertion, or external traffic is implied by a virtual NIC. */
#define NX_NETWORK_BADGE_X 1054u
#define NX_NETWORK_BADGE_W 352u
static inline int network_badge_hit(unsigned x,unsigned y){
    return x>=NX_NETWORK_BADGE_X&&x<NX_NETWORK_BADGE_X+NX_NETWORK_BADGE_W&&y<50;
}
static const char* network_adapter_label(const NxNetInventory*n){
    if(n->version!=1)return "Inventory unavailable";
    switch(n->adapter){
    case 0:return (n->flags&NX_NET_SCAN_INCOMPLETE)?"Scan incomplete":"No adapter detected";
    case 1:return "RTL8139 Ethernet";
    case 2:return "Intel E1000 Ethernet";
    case 3:return "VMXNET3 Ethernet";
    case 4:return "Other Ethernet controller";
    case 5:return "Other network controller";
    default:return "Unknown adapter";
    }
}
static const char* network_carrier_label(const NxNetInventory*n){
    if(n->version!=1||!n->adapter)return "Not established";
    return n->link==NX_NET_LINK_UP?"Link up (carrier only)":n->link==NX_NET_LINK_DOWN?"Link down":"Link unknown";
}
static const char* network_driver_label(const NxNetInventory*n){
    if(n->version!=1||!n->adapter)return "Unavailable";
    return n->driver==NX_NET_DRIVER_FIXTURE?"Private fixture only":n->driver==NX_NET_DRIVER_STATUS?"Read-only status":"Unsupported / status unknown";
}
static const char* network_badge_label(const NxNetInventory*n){
    if(n->version!=1)return "Network status unknown";
    if(!n->adapter)return (n->flags&NX_NET_SCAN_INCOMPLETE)?"Network scan incomplete":"No network adapter";
    return n->link==NX_NET_LINK_UP?"Network: link up":n->link==NX_NET_LINK_DOWN?"Network: link down":"Network: adapter detected";
}
static char net_hex(unsigned x){return "0123456789ABCDEF"[x&15u];}
static const char* network_mac_string(const NxNetInventory*n,char mac[18]){
    if(n->version!=1||!n->adapter||!(n->flags&NX_NET_MAC_VALID))return "Not observed";
    for(unsigned i=0;i<6;i++){mac[3*i]=net_hex(n->mac[i]>>4);mac[3*i+1]=net_hex(n->mac[i]);if(i<5)mac[3*i+2]=':';}
    mac[17]=0;return mac;
}
static const char* network_pci_string(const NxNetInventory*n,char pci[10]){
    if(n->version!=1||!n->adapter)return "Not observed";
    for(unsigned i=0;i<4;i++){pci[i]=net_hex((unsigned)n->vendor>>(12-4*i));pci[5+i]=net_hex((unsigned)n->device>>(12-4*i));}
    pci[4]=':';pci[9]=0;return pci;
}
static void network_top_badge(const DesktopState*d){
    const NxNetInventory*n=&d->network_inventory;
    rounded(NX_NETWORK_BADGE_X,7,NX_NETWORK_BADGE_W,36,9,0x203249);
    uint32_t col=n->version==1&&n->adapter&&n->link==NX_NET_LINK_UP?MINT:GOLD;
    /* Wired network icon; never display fake Wi-Fi bars. */
    int x=NX_NETWORK_BADGE_X+14,y=15;
    rounded(x,y,20,13,3,col);fill(x+3,y+3,14,7,0x203249);
    fill(x+8,y+13,4,5,col);fill(x+3,y+18,14,2,col);
    text(x+34,30,6,network_badge_label(n),col);
    right(NX_NETWORK_BADGE_X+NX_NETWORK_BADGE_W-12,30,6," > ",DIM);
}
static void network_system_card(int x,int y,int w,int h,const DesktopState*d){
    const NxNetInventory*n=&d->network_inventory;
    char mac[18],pci[10];
    panel(x,y,w,h);text(x+24,y+43,2,"Network connection",INK);
    const char*k[]={"Adapter","PCI vendor : device","Link state","MAC address","Native driver","IP / Internet"};
    const char*v[]={network_adapter_label(n),network_pci_string(n,pci),network_carrier_label(n),network_mac_string(n,mac),network_driver_label(n),"Not established"};
    unsigned ok[]={n->version==1&&n->adapter!=0,n->version==1&&n->adapter!=0,n->version==1&&n->adapter&&n->link==NX_NET_LINK_UP,n->version==1&&(n->flags&NX_NET_MAC_VALID)!=0,0,0};
    for(unsigned i=0;i<6;i++){int yy=y+83+(int)i*43;if(i)fill(x+24,yy-27,w-48,1,LINE);text(x+24,yy,0,k[i],MUTED);right(x+w-24,yy,7,v[i],ok[i]?MINT:GOLD);}
    text(x+24,y+h-52,6,"VMware: virtual Ethernet through the host's network.",MUTED);
    text(x+24,y+h-26,6,"No guest Wi-Fi scan, DHCP or Internet route. Desktop status refreshes.",DIM);
}
