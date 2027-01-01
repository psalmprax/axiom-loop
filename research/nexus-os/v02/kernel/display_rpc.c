/* Small allowlisted VMware Tools TCLO subset. GuestRPC protocol identifiers
 * are public in open-vm-tools. Only display negotiation and ping/reset are
 * supported. No remote command execution or unrelated VMware services. */
#define NX_BD_MAGIC 0x564d5868u
#define NX_RPC_CAPACITY 512u
typedef struct {uint32_t a,b,c,d,si,di;} NxBd;
typedef struct {uint32_t id,hi,lo;unsigned open;} NxRpc;
#ifndef NX_RPC_HOST_TEST
static void nx_bd_io(NxBd*r){
    uint32_t a=r->a,b=r->b,c=r->c,d=r->d,s=r->si,t=r->di;
    __asm__ volatile("inl %%dx,%%eax":"+a"(a),"+b"(b),"+c"(c),"+d"(d),"+S"(s),"+D"(t)::"memory","cc");
    *r=(NxBd){a,b,c,d,s,t};
}
static int nx_bd_high(NxRpc*ch,unsigned direction,uint8_t*p,unsigned n){
    uint64_t a=NX_BD_MAGIC,b=0x10000,c=n,d=(ch->id<<16)|0x5659u,s,t;
    uint32_t cookie;
    if(direction){s=(uintptr_t)p;t=ch->lo;cookie=ch->hi;
        __asm__ volatile("push %%rbp; mov %k[cookie],%%ebp; cld; rep outsb; pop %%rbp"
          :"+a"(a),"+b"(b),"+c"(c),"+d"(d),"+S"(s),"+D"(t):[cookie]"r"(cookie):"memory","cc");}
    else{s=ch->hi;t=(uintptr_t)p;cookie=ch->lo;
        __asm__ volatile("push %%rbp; mov %k[cookie],%%ebp; cld; rep insb; pop %%rbp"
          :"+a"(a),"+b"(b),"+c"(c),"+d"(d),"+S"(s),"+D"(t):[cookie]"r"(cookie):"memory","cc");}
    return !!(b&0x10000u)&&!(b&0x7c0000u);
}
#endif
static NxBd nx_rpc_call(NxRpc*ch,unsigned op,uint32_t val){
    NxBd r={NX_BD_MAGIC,val,(op<<16)|30u,(ch->id<<16)|0x5658u,ch->hi,ch->lo};
    nx_bd_io(&r);return r;
}
static int nx_rpc_good(NxBd r){return (r.c&0x10000u)!=0&&!(r.c&0x7c0000u);}
static int nx_rpc_open(NxRpc*ch,uint32_t proto){
    *ch=(NxRpc){0};
    for(unsigned i=0;i<2;i++){
        NxBd r=nx_rpc_call(ch,0,proto|(i?0u:0x80000000u));
        if(nx_rpc_good(r)){*ch=(NxRpc){r.d>>16,r.si,r.di,1};return 1;}
    }
    return 0;
}
static void nx_rpc_close(NxRpc*ch){if(ch->open)(void)nx_rpc_call(ch,6,0);*ch=(NxRpc){0};}
static unsigned nx_rpc_len(const char*s){unsigned n=0;while(n<NX_RPC_CAPACITY&&s[n])n++;return n;}
static int nx_rpc_send(NxRpc*ch,const char*s,unsigned n){
    if(!ch->open||n>NX_RPC_CAPACITY)return 0;
    NxBd r=nx_rpc_call(ch,1,n);if(!nx_rpc_good(r))return 0;
    if(n&&(r.c&0x800000u))return nx_bd_high(ch,1,(uint8_t*)(uintptr_t)s,n);
    for(unsigned i=0;i<n;i+=4){uint32_t v=0;for(unsigned k=0;k<4&&i+k<n;k++)v|=(uint32_t)(uint8_t)s[i+k]<<(k*8);if(!nx_rpc_good(nx_rpc_call(ch,2,v)))return 0;}
    return 1;
}
static int nx_rpc_recv(NxRpc*ch,char*s,unsigned cap){
    if(!ch->open||!cap||cap>NX_RPC_CAPACITY)return -1;
    NxBd r=nx_rpc_call(ch,3,0);
    if(!nx_rpc_good(r))return -1;
    if(!(r.c&0x20000u)){s[0]=0;return 0;}
    unsigned n=r.b;
    if((r.d>>16)!=1||n>=cap){(void)nx_rpc_call(ch,n?4:5,0);return -1;}
    if(n&&(r.c&0x800000u)){
        if(!nx_bd_high(ch,0,(uint8_t*)s,n)){(void)nx_rpc_call(ch,4,0);return -1;}
    }else{
        for(unsigned i=0;i<n;i+=4){NxBd part=nx_rpc_call(ch,4,1);if(!nx_rpc_good(part)||(part.d>>16)!=2){(void)nx_rpc_call(ch,4,0);return -1;}
            for(unsigned k=0;k<4&&i+k<n;k++)s[i+k]=(char)(part.b>>(8*k));
        }
    }
    if(!nx_rpc_good(nx_rpc_call(ch,5,1)))return -1;
    s[n]=0;return (int)n;
}
static int nx_rpc_text_valid(const char*s,unsigned n){
    if(n&&s[n-1]==0)n--;
    for(unsigned i=0;i<n;i++)if((unsigned char)s[i]<32||(unsigned char)s[i]>126)return 0;
    return s[n]==0;
}
static int nx_rpc_out(const char*s,unsigned nul){
    NxRpc ch;char buf[NX_RPC_CAPACITY];
    if(!nx_rpc_open(&ch,0x49435052u))return 0; /* RPCI */
    int result=nx_rpc_send(&ch,s,nx_rpc_len(s)+nul)?nx_rpc_recv(&ch,buf,sizeof buf):-1;
    nx_rpc_close(&ch);return result>=2&&buf[0]=='1'&&buf[1]==' ';
}
static int nx_rpc_caps(void){
    /* Register only supported capabilities. A single-display topology can
     * be resized; never advertise multi-monitor or full VMware Tools. */
    int a=nx_rpc_out("tools.capability.resolution_server toolbox 1",0);
    int b=nx_rpc_out("tools.capability.display_topology_set 2",1);
    int c=nx_rpc_out("tools.capability.resolution_set 1",1);
    /* Unmanaged version is the open-vm-tools convention. */
    (void)nx_rpc_out("tools.set.version 2147483647",1);
    return a&&b&&c;
}
typedef struct {const char*reply;unsigned resized,capability,reset;} NxDisplayReply;
typedef int (*NxDisplayModeRequest)(void*,unsigned,unsigned);
typedef int (*NxDisplayCapability)(void*);
static NxDisplayReply nx_display_dispatch(const char*s,unsigned n,NxDisplayModeRequest change,
                                           NxDisplayCapability caps,void*ctx){
    if(n>=NX_RPC_CAPACITY||!nx_rpc_text_valid(s,n))return (NxDisplayReply){"ERROR invalid message",0,0,0};
    if(nx_live_control(s,"reset"))return (NxDisplayReply){"OK ATR toolbox",0,0,1};
    if(nx_live_control(s,"ping"))return (NxDisplayReply){"OK ",0,0,0};
    if(nx_live_control(s,"Capabilities_Register")){
        int okay=caps&&caps(ctx);return (NxDisplayReply){okay?"OK ":"ERROR display capability refused",0,okay?1u:2u,0};
    }
    unsigned w,h;
    if(nx_live_request(s,&w,&h)){
        int okay=change&&change(ctx,w,h);
        return (NxDisplayReply){okay?"OK ":"ERROR unsupported display mode",okay?1u:0u,0,0};
    }
    return (NxDisplayReply){"ERROR unsupported command",0,0,0};
}
#ifndef NX_RPC_HOST_TEST
static NxRpc nx_tclo;
static const char*nx_tclo_reply="";
static uint64_t nx_tclo_next;
static void nx_rpc_down(void){
    nx_rpc_close(&nx_tclo);nx_tclo_reply="";nx_live_rpc_ready=0;
    nx_live_mode=nx_live_active?1:0;state.display_live=nx_live_mode;dirty=1;
    nx_tclo_next=nx_ticks+200;serial("NX16:TCLO_RETRY\r\n");
}
static int nx_rpc_mode_request(void*ctx,unsigned w,unsigned h){(void)ctx;nx_live_report("NX16:HOST_REQUEST:",w,h);return nx_live_resize(w,h);}
static int nx_rpc_cap_handler(void*ctx){(void)ctx;return nx_rpc_caps();}
static int nx_live_poll(void){
    if(!nx_live_active||!nx_live_vmware||nx_ticks<nx_tclo_next)return 0;
    nx_tclo_next=nx_ticks+10;
    if(!nx_tclo.open){
        /* Backdoor GETVERSION confirms hypervisor protocol, not physical IO. */
        NxBd v={NX_BD_MAGIC,0,10,0x5658,0,0};nx_bd_io(&v);
        if(v.b!=NX_BD_MAGIC||v.a==UINT32_MAX){nx_tclo_next=nx_ticks+500;return 0;}
        if(!nx_rpc_open(&nx_tclo,0x4f4c4354u)){nx_tclo_next=nx_ticks+200;return 0;}
        nx_tclo_reply="";serial("NX16:TCLO_OPEN\r\n");
    }
    char buf[NX_RPC_CAPACITY];
    if(!nx_rpc_send(&nx_tclo,nx_tclo_reply,nx_rpc_len(nx_tclo_reply))){nx_rpc_down();return 0;}
    nx_tclo_reply="";
    int n=nx_rpc_recv(&nx_tclo,buf,sizeof buf);
    if(n<0){nx_rpc_down();return 0;}
    if(!n)return 0;
    NxDisplayReply d=nx_display_dispatch(buf,(unsigned)n,nx_rpc_mode_request,nx_rpc_cap_handler,0);
    nx_tclo_reply=d.reply;
    if(d.reset){nx_live_rpc_ready=0;nx_live_mode=1;state.display_live=1;dirty=1;}
    if(d.capability){
        nx_live_rpc_ready=d.capability==1;nx_live_mode=nx_live_rpc_ready?2:1;
        state.display_live=nx_live_mode;dirty=1;
        serial(nx_live_rpc_ready?"NX16:TCLO_DISPLAY_REGISTERED\r\n":"NX16:TCLO_DISPLAY_REFUSED\r\n");
    }
    if(d.resized){nx_live_mode=3;state.display_live=3;dirty=1;return 1;}
    return 0;
}
static int display_command(const char*cmd,const char*path,const char*extra){
    if(!nx_live_eq(cmd,"display"))return 0;
    if(!*extra&&nx_live_eq(path,"info")){
        nx_live_report("NX16:DISPLAY_INFO:",screen.width,screen.height);
        reply(nx_live_mode>=2?"VMware resize channel registered.":nx_live_active?"Live SVGA. Use display WIDTH HEIGHT.":"Boot-fixed mode; SVGA unavailable.");return 1;
    }
    const char*p=path,*q=extra;unsigned w,h;
    if(nx_live_number(&p,&w)&&nx_live_end(p)&&nx_live_number(&q,&h)&&nx_live_end(q)&&nx_live_resize(w,h)){
        reply("Display resolution changed. Existing work preserved.");return 1;
    }
    reply("Display request refused. Use display info or display WIDTH HEIGHT.");serial("NX16:DISPLAY_REFUSED\r\n");return 1;
}
#endif
