/* Host compositor test only. Real adapter data comes from native QEMU test. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "desktop.h"
#include "generated_programs.h"
typedef struct {uint64_t base,size;uint32_t width,height,stride,format;} Display;
static Display screen;
static uint32_t color(uint32_t rgb){if(screen.format==1)return rgb;return ((rgb&0xff)<<16)|(rgb&0xff00)|((rgb>>16)&0xff);}
#include "desktop_fhd.c"
static void save(const char*out,const char*name){
    char path[512];assert(snprintf(path,sizeof path,"%s/%s.ppm",out,name)>0);
    FILE*f=fopen(path,"wb");assert(f);fprintf(f,"P6\n%u %u\n255\n",screen.width,screen.height);
    uint32_t*p=(uint32_t*)(uintptr_t)screen.base;
    for(unsigned y=0;y<screen.height;y++)for(unsigned x=0;x<screen.width;x++){
        uint32_t v=p[y*screen.stride+x];unsigned char rgb[3]={(unsigned char)(v>>16),(unsigned char)(v>>8),(unsigned char)v};
        assert(fwrite(rgb,1,3,f)==3);
    }assert(fclose(f)==0);
}
static uint64_t screen_hash(void){
    uint32_t*p=(uint32_t*)(uintptr_t)screen.base;uint64_t h=14695981039346656037ull;
    for(unsigned i=0;i<screen.stride*screen.height;i++){h^=p[i];h*=1099511628211ull;}return h;
}
int main(int argc,char**argv){
    assert(argc==2);DesktopState d={0};NxJob jobs[3]={preset_stream_10m,preset_entangle,preset_phase};
    for(unsigned i=0;i<3;i++)d.jobs[i]=&jobs[i];d.view=3;d.nx_enabled=1;d.sparse_verified=1;
    d.storage_ok=1;d.faults=2;d.mouse_present=1;
    char mac[18],pci[10];NxNetInventory*n=&d.network_inventory;
    assert(!strcmp(network_adapter_label(n),"Inventory unavailable"));
    assert(!strcmp(network_badge_label(n),"Network status unknown"));
    n->version=1;assert(!strcmp(network_adapter_label(n),"No adapter detected"));
    assert(!strcmp(network_carrier_label(n),"Not established"));
    n->flags=NX_NET_SCAN_INCOMPLETE;assert(!strcmp(network_adapter_label(n),"Scan incomplete"));
    n->flags=0;
    assert(network_badge_hit(1230,25));assert(network_badge_hit(1054,49));
    assert(!network_badge_hit(1053,25)&&!network_badge_hit(1406,25)&&!network_badge_hit(1230,50));
    assert(shell_shortcut_app_at(80,810)==3);assert(shell_shortcut_app_at(80,904)==NX_DESKTOP_APPS);
    assert(welcome_action_at(&d,500,450)==NX_WELCOME_SCIENCE);
    assert(welcome_action_at(&d,1100,450)==NX_WELCOME_QUANTUM);
    assert(welcome_action_at(&d,500,650)==NX_WELCOME_FILES);
    assert(welcome_action_at(&d,1100,650)==NX_WELCOME_NETWORK);
    assert(!welcome_action_at(&d,970,450)&&!welcome_action_at(&d,500,537));
    screen=(Display){.width=1920,.height=1080,.stride=1920,.format=1,.size=1920ull*1080*4};
    screen.base=(uintptr_t)calloc(screen.stride*screen.height,4);assert(screen.base);
    nx_draw(&d);uint64_t absent=screen_hash();save(argv[1],"network-ui-absent-host-fixture");
    *n=(NxNetInventory){.version=1,.devices=1,.adapter=NX_NET_ADAPTER_E1000,.link=NX_NET_LINK_UP,.driver=NX_NET_DRIVER_STATUS,.flags=NX_NET_MAC_VALID,.vendor=0x8086,.device=0x100e,.mac={0x52,0x54,0,0x11,0x22,0x33}};
    assert(!strcmp(network_adapter_label(n),"Intel E1000 Ethernet"));assert(!strcmp(network_mac_string(n,mac),"52:54:00:11:22:33"));
    assert(!strcmp(network_pci_string(n,pci),"8086:100E"));assert(!strcmp(network_carrier_label(n),"Link up (carrier only)"));
    assert(!strcmp(network_driver_label(n),"Read-only status"));assert(!strcmp(network_badge_label(n),"Network: link up"));
    nx_draw(&d);uint64_t link=screen_hash();assert(link!=absent);save(argv[1],"network-ui-e1000-host-fixture");
    n->link=NX_NET_LINK_DOWN;assert(!strcmp(network_badge_label(n),"Network: link down"));nx_draw(&d);assert(screen_hash()!=link);
    n->link=NX_NET_LINK_UNKNOWN;assert(!strcmp(network_badge_label(n),"Network: adapter detected"));n->flags=0;
    assert(!strcmp(network_mac_string(n,mac),"Not observed"));n->adapter=NX_NET_ADAPTER_NET_OTHER;assert(!strcmp(network_adapter_label(n),"Other network controller"));
    n->adapter=NX_NET_ADAPTER_VMXNET3;assert(!strcmp(network_adapter_label(n),"VMXNET3 Ethernet"));
    d.shell_enabled=1;d.view=3;d.shell_focus=0;nx_draw(&d);save(argv[1],"welcome-host-fixture");d.shell_focus=4;d.windows[3]=(NxWindow){.x=320,.y=115,.w=1420,.h=830,.opened=1,.z=1};
    assert(!welcome_visible(&d)&&!welcome_action_at(&d,500,450));nx_draw(&d);save(argv[1],"network-ui-desktop-host-fixture");
    free((void*)(uintptr_t)screen.base);
    puts("R15 network UI: status and welcome-card hit-test assertions, actual compositor absent/link/fallback fixture, no real device claim.");
    return 0;
}
