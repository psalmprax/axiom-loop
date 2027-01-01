/* Host-only test of the actual v0.2 boot mode selection with a mock GOP using
 * the real inherited UEFI ABI. The firmware/physical VMware path is separate. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define efi_main test_unused_efi_main
#define serial test_unused_hardware_serial
#include "../../kernel/boot.c"
#undef serial
#undef efi_main

static char logbuf[32768];static size_t logat;
static void serial(const char*s){size_t n=strlen(s);assert(n<sizeof(logbuf)-logat);memcpy(logbuf+logat,s,n+1);logat+=n;}
static void serial_num(uint64_t n){char b[32];snprintf(b,sizeof(b),"%llu",(unsigned long long)n);serial(b);}
#include "display_gop.c"

enum {OK,SET_FAIL,SET_SHORT,SET_HIGH,SET_LIES,SET_ALTER,QUERY_FAIL,QUERY_SHORT};
typedef struct {ModeInfo info;unsigned outcome;} MockMode;
static MockMode modes[260];static GopMode mode;static Gop gop;
static BootServices services;
static unsigned release_count,alloc_count,query_count,set_count,attempts[260],located;
static ModeInfo altered;
static status_t EFI query(Gop*g,uint32_t m,uint64_t*bytes,ModeInfo**out){
    assert(g==&gop&&m<mode.max_mode);query_count++;
    if(modes[m].outcome==QUERY_FAIL)return EFI_INVALID_PARAMETER;
    *out=malloc(sizeof(**out));assert(*out);**out=modes[m].info;alloc_count++;
    *bytes=modes[m].outcome==QUERY_SHORT?1:sizeof(**out);
    return 0;
}
static void activate(unsigned m){
    mode.mode=m;mode.info=&modes[m].info;mode.info_size=sizeof(ModeInfo);
    mode.base=UINT64_C(0xe0000000);mode.size=UINT64_C(64)*1024*1024;
    if(modes[m].outcome==SET_SHORT)mode.size=32;
    if(modes[m].outcome==SET_HIGH)mode.base=UINT64_C(0x100000000);
    if(modes[m].outcome==SET_ALTER){altered=modes[m].info;altered.width--;mode.info=&altered;}
}
static status_t EFI set(Gop*g,uint32_t m){
    assert(g==&gop&&m<mode.max_mode&&set_count<260);attempts[set_count++]=m;
    if(modes[m].outcome==SET_FAIL)return EFI_INVALID_PARAMETER;
    if(modes[m].outcome!=SET_LIES)activate(m);
    return 0;
}
static status_t EFI release(void*p){assert(p);free(p);release_count++;return 0;}
static status_t EFI locate(const Guid*id,void*reg,void**out){
    (void)reg;assert(!memcmp(id,&gop_guid,sizeof(*id)));located++;
    *out=&gop;return 0;
}
static void add(unsigned n,unsigned w,unsigned h,unsigned stride,unsigned format,unsigned outcome){
    assert(n<260);modes[n]=(MockMode){.info={.width=w,.height=h,.format=format,.stride=stride},.outcome=outcome};
}
static void reset(unsigned n,unsigned original){
    memset(&services,0,sizeof services);memset(modes,0,sizeof modes);
    logbuf[0]=0;logat=release_count=alloc_count=query_count=set_count=located=0;
    for(unsigned i=0;i<n;i++)add(i,1024,576,1024,1,OK);
    mode.max_mode=n;activate(original);
    gop=(Gop){.query=(void*)query,.set=(void*)set,.mode=&mode};
    services.locate_protocol=locate;services.before_exit[1]=(void*)release;
}
static void run(void){
    select_display_v02(&services);
    assert(located==1&&alloc_count==release_count);
}
static void selected(unsigned n,unsigned w,unsigned h){
    assert(mode.mode==n&&screen.width==w&&screen.height==h&&screen.base);
    char mark[96];snprintf(mark,sizeof mark,"NX15:GOP_SELECTED:%u:%u:%u:",n,w,h);
    assert(strstr(logbuf,mark));
}
static uint64_t oracle_detail(NxGopChoice c){
    // Independent integer calculation, without production descriptor helper.
    if(c.format>=2||c.width<320||c.height<200||c.width>3840||c.height>2160||
       c.stride<c.width||c.stride>8192||4ULL*c.stride*c.height>67108864)return 0;
    uint64_t a=c.width,b=c.height;
    if(9*a>16*b)a=16*b/9;
    else if(9*a<16*b)b=9*a/16;
    if(a>1920)a=1920;
    if(b>1080)b=1080;
    return a*b;
}
static unsigned rng=12345678;
static unsigned rand32(void){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
int main(void){
    // Reproduce the old regression: 1024x576 was exact 16:9 and beat 1366x768;
    // 1600x1200 was excluded. Now the actually larger usable viewport wins.
    reset(3,0);add(1,1366,768,1376,1,OK);add(2,1600,1200,1600,1,OK);
    run();selected(2,1600,1200);assert(query_count==3&&set_count==1&&attempts[0]==2);
    // FHD exact wins over QHD/4K (same canvas detail at less redraw cost).
    reset(4,0);add(0,3840,2160,3840,1,OK);add(1,2560,1440,2560,1,OK);
    add(2,1920,1200,1920,1,OK);add(3,1920,1080,1920,1,OK);
    activate(0);run();selected(3,1920,1080);
    // Larger safe firmware mode remains available even when FHD absent.
    reset(2,0);add(1,2560,1440,2560,0,OK);run();selected(1,2560,1440);
    // Try several failed/unsupported mappings, not merely a single SetMode.
    reset(8,0);add(1,1920,1080,1920,1,SET_FAIL);add(2,1920,1200,1920,1,SET_SHORT);
    add(3,2560,1440,2560,1,SET_HIGH);add(4,1600,900,1600,1,SET_LIES);
    add(5,1440,900,1440,1,SET_ALTER);add(6,1366,768,1376,1,OK);
    add(7,3840,2160,3839,1,OK);run();selected(6,1366,768);
    assert(set_count==6);for(unsigned i=0;i<6;i++)assert(attempts[i]==i+1);
    // Invalid format, oversized stride, query failure, short allocation and
    // invalid pitch cannot lead to a framebuffer write.
    reset(6,0);add(1,1920,1080,1920,2,OK);add(2,1920,1080,8193,1,OK);
    add(3,1920,1080,1920,1,QUERY_FAIL);add(4,1920,1080,1920,1,QUERY_SHORT);
    add(5,1920,1080,1919,1,OK);run();selected(0,1024,576);
    assert(set_count==0&&release_count==5&&strstr(logbuf,"NX15:GOP_QUERY_FAILED:3:")&&strstr(logbuf,"NX15:GOP_QUERY_SHORT:4:"));
    // If enumeration fails for the current valid mode, restore it. No stale
    // framebuffer from an un-mappable successful SetMode may survive.
    reset(2,0);add(0,1024,576,1024,1,QUERY_FAIL);add(1,1920,1080,1920,1,SET_HIGH);
    activate(0);run();selected(0,1024,576);assert(strstr(logbuf,"NX15:GOP_FALLBACK:0"));
    assert(set_count==2&&attempts[0]==1&&attempts[1]==0);
    // Missing query function uses an actual validated active framebuffer.
    reset(1,0);gop.query=NULL;run();selected(0,1024,576);
    assert(!query_count&&strstr(logbuf,"NX15:GOP_ENUM_UNAVAILABLE"));
    // An unmapped original with no working alternate remains safely unavailable.
    reset(1,0);modes[0].outcome=SET_HIGH;activate(0);run();
    assert(!screen.base&&strstr(logbuf,"NX15:GOP_UNAVAILABLE"));
    // Bounded enumeration, strict deterministic (lower-index) ties.
    reset(260,5);run();selected(0,1024,576);
    assert(query_count==256&&strstr(logbuf,"NX15:GOP_ENUM_TRUNCATED"));
    // Exact independent scoring oracle over random boundary and realistic modes.
    for(unsigned k=0;k<50000;k++){
        NxGopChoice c={k,rand32()%4100,rand32()%2300,rand32()%8500,rand32()%4};
        assert(nx_gop_detail(c)==oracle_detail(c));
    }
    puts("R15 display GOP: 9 complete firmware mock scenarios, 50,000 independent scoring checks; PASS");
    return 0;
}
