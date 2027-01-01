#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include "display_live_policy.h"
#define NX_RPC_HOST_TEST
typedef struct {uint32_t a,b,c,d,si,di;} TestRegs;
static void nx_bd_io(void*);
static int nx_bd_high(void*,unsigned,uint8_t*,unsigned);
#define nx_bd_io(raw) nx_bd_io((void*)(raw))
#define nx_bd_high(ch,dir,p,n) nx_bd_high((void*)(ch),dir,p,n)
#include "display_rpc.c"
#undef nx_bd_io
#undef nx_bd_high
static char sent[512], incoming[512];static unsigned length,ix,rxlen,rxpos,ack,mode,failopen,failat,steps,close_count;
static void reset_fixture(unsigned flags){memset(sent,0,sizeof sent);memset(incoming,0,sizeof incoming);length=ix=rxlen=rxpos=ack=failopen=failat=steps=close_count=0;mode=flags;}
static void nx_bd_io(void*raw){
    NxBd*r=raw;assert(r->a==0x564d5868u&&(r->c&65535)==30&&(r->d&65535)==0x5658);
    unsigned op=r->c>>16,b=r->b;
    r->c=0x10000;r->d=0x5658;r->b=0;
    steps++;
    if(steps==failat){r->c=0x400000;return;}
    if(op==0){if(failopen){failopen--;r->c=0;return;}assert(b==0x4f4c4354u||b==0xcf4c4354u||b==0x49435052u||b==0xc9435052u);r->d=7u<<16;r->si=0xabcd;r->di=0xbeef;return;}
    assert(r->si==0xabcd&&r->di==0xbeef);
    if(op==1){length=b;ix=0;if(mode&1)r->c|=0x800000;}
    else if(op==2){for(unsigned k=0;k<4&&ix<length;k++)sent[ix++]=(char)(b>>(8*k));}
    else if(op==3){if(rxlen){r->c|=0x20000;r->b=rxlen;r->d=1u<<16;if(mode&1)r->c|=0x800000;}else r->b=0;}
    else if(op==4){if(b==0){ack=2;return;}assert(b==1);r->d=2u<<16;for(unsigned k=0;k<4&&rxpos<rxlen;k++)r->b|=(uint32_t)(uint8_t)incoming[rxpos++]<<(8*k);}
    else if(op==5){ack=b?1:2;}
    else if(op==6){close_count++;}
    else assert(0);
}
static int nx_bd_high(void*ch,unsigned direction,uint8_t*p,unsigned n){
    NxRpc*c=ch;assert(c->open&&c->id==7&&c->hi==0xabcd&&c->lo==0xbeef);
    if(direction){assert(n==length);memcpy(sent,p,n);ix=n;}else{assert(n==rxlen);memcpy(p,incoming,n);rxpos=n;}return !(mode&2);
}
typedef struct{unsigned w,h,called,caps,allow;} MockScreen;
static int expect_mode(void*raw,unsigned w,unsigned h){
    MockScreen*m=raw;m->called++;
    if(!nx_live_dims(w,h,3840,2160,64ull<<20))return 0;
    m->w=w;m->h=h;return 1;
}
static int expect_caps(void*raw){MockScreen*m=raw;m->caps++;return m->allow;}
static NxDisplayReply invoke_display(MockScreen*m,const char*s){return nx_display_dispatch(s,(unsigned)strlen(s),expect_mode,expect_caps,m);}
int main(void){
    unsigned w,h,f=99;
    assert(nx_live_request("Resolution_Set 1920 1080",&w,&h)&&w==1920&&h==1080);
    assert(nx_live_request("DisplayTopology_Set 1 , 0 0 1366 768",&w,&h)&&w==1366&&h==768);
    const char*bad[]={"Resolution_Set","Resolution_Set -1 4","Resolution_Set 99999999 480","Resolution_Set 800 600 x","DisplayTopology_Set 2 , 0 0 800 600","DisplayTopology_Set 1 , 1 0 800 600","DisplayTopology_Set 1 , 0 0 800 600 , 0 0 3 4","exec rm","Resolution_Set 800,600","Resolution_Set 800\n600","DisplayTopology_Set 1 , -1 0 1024 768"};
    for(unsigned i=0;i<sizeof bad/sizeof *bad;i++)assert(!nx_live_request(bad[i],&w,&h));
    assert(nx_live_readback(1920,1080,1920,1080,7680,32,0xff0000,0xff00,0xff,0,1ull<<26,&f)&&f==1);
    assert(nx_live_readback(1366,768,1366,768,5504,32,0xff,0xff00,0xff0000,0,1ull<<26,&f)&&f==0);
    assert(!nx_live_readback(1366,768,1360,768,5504,32,0xff,0xff00,0xff0000,0,1ull<<26,&f));
    assert(!nx_live_readback(3840,2160,3840,2160,15360,32,0xff0000,0xff00,0xff,0,1ull<<24,&f));
    assert(!nx_live_readback(1920,1080,1920,1080,7680,24,0xff0000,0xff00,0xff,0,1ull<<26,&f));
    assert(nx_live_span(0x80000000,4096)&&!nx_live_span(0x7ffff000,4096)&&!nx_live_span(0xfffff000,8192));
    unsigned checked=0;
    for(unsigned a=600;a<=4000;a+=17)for(unsigned b=400;b<=2300;b+=19){int expect=a>=640&&a<=3840&&b>=480&&b<=2160&&(uint64_t)a*b*4<=(1ull<<25);assert(nx_live_dims(a,b,5000,3000,1ull<<25)==expect);checked++;}
    for(unsigned hb=0;hb<2;hb++)for(unsigned n=0;n<511;n++){
        reset_fixture(hb);NxRpc ch;assert(nx_rpc_open(&ch,0x4f4c4354));char msg[512],out[512];
        for(unsigned j=0;j<n;j++){msg[j]=(char)('a'+(j%26));incoming[j]=msg[j];}msg[n]=0;rxlen=n;
        assert(nx_rpc_send(&ch,msg,n)&&ix==n&&!memcmp(sent,msg,n));
        int size=nx_rpc_recv(&ch,out,sizeof out);assert(size==(int)n&&!memcmp(msg,out,n)&&out[n]==0);
        assert(!n||ack==1);nx_rpc_close(&ch);assert(close_count==1&&!ch.open);checked++;
    }
    reset_fixture(0);NxRpc c;failopen=1;assert(nx_rpc_open(&c,0x4f4c4354));rxlen=512;char out[512];assert(nx_rpc_recv(&c,out,sizeof out)==-1&&ack==2);nx_rpc_close(&c);
    reset_fixture(3);assert(nx_rpc_open(&c,0x4f4c4354));assert(!nx_rpc_send(&c,"abc",3));rxlen=3;assert(nx_rpc_recv(&c,out,sizeof out)==-1&&ack==2);
    reset_fixture(0);assert(nx_rpc_open(&c,0x4f4c4354));failat=steps+1;assert(!nx_rpc_send(&c,"x",1));
    assert(nx_rpc_text_valid("reset",5)&&nx_rpc_text_valid("ping",5)&&!nx_rpc_text_valid("reset\000suffix",12));
    MockScreen ui={1920,1080,0,0,1};
    NxDisplayReply reply=invoke_display(&ui,"reset ");assert(reply.reset&&!strcmp(reply.reply,"OK ATR toolbox"));
    reply=invoke_display(&ui,"Capabilities_Register ");assert(reply.capability==1&&ui.caps==1);
    reply=invoke_display(&ui,"Resolution_Set 1280 720");assert(reply.resized&&ui.w==1280&&ui.h==720&&ui.called==1);
    reply=invoke_display(&ui,"DisplayTopology_Set 1 , 0 0 1920 1080");assert(reply.resized&&ui.w==1920&&ui.h==1080&&ui.called==2);
    for(unsigned i=0;i<sizeof bad/sizeof *bad;i++){reply=invoke_display(&ui,bad[i]);assert(!reply.resized&&!reply.capability&&ui.called==2);}
    reply=invoke_display(&ui,"Resolution_Set 99999 99999");assert(!reply.resized&&ui.w==1920&&ui.h==1080&&ui.called==3);
    reply=invoke_display(&ui,"ping ");assert(!strcmp(reply.reply,"OK ")&&ui.called==3);
    ui.allow=0;reply=invoke_display(&ui,"Capabilities_Register");assert(reply.capability==2&&ui.caps==2);
    reply=nx_display_dispatch("ping\0bad",8,expect_mode,expect_caps,&ui);assert(!strcmp(reply.reply,"ERROR invalid message")&&ui.called==3);
    printf("R16 display policy and actual codec: %u bounded cases passed (LP/HB mocked transport); malformed and range controls passed\n",checked);
    return 0;
}
