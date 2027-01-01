/* Included by services_runtime.c after reply/serial/terminal helpers. */
static NxHostBridge nx_bridge;
static int bridge_decimal(const char*s,uint64_t*out){if(!*s)return 0;uint64_t n=0;for(;*s;s++){if(*s<'0'||*s>'9'||n>(UINT64_MAX-(unsigned)(*s-'0'))/10)return 0;n=n*10+(unsigned)(*s-'0');}*out=n;return 1;}
static void bridge_start(uint32_t op,const char*ns,const char*as){
    uint64_t n,arg=42;if(!bridge_decimal(ns,&n)||(op==NX_BRIDGE_PARITY&&!bridge_decimal(as,&arg))||
       n<2||(op==NX_BRIDGE_PARITY?n>100000000u:n>250000u)){
        reply("Offload refused: parity 2..100000000 MASK; GHZ40 2..250000 preparations.");serial("NX02:BRIDGE_INPUT_REFUSED\r\n");return;}
    if(nx_bridge.status==NX_BRIDGE_BUSY){reply("Host bridge busy; existing job unchanged.");serial("NX02:BRIDGE_BUSY\r\n");return;}
    if(!nx_bridge_uart_init()){reply("No guest COM2 transport; connect an explicitly configured local host bridge.");serial("NX02:BRIDGE_UNAVAILABLE\r\n");return;}
    if(!nx_bridge_begin(&nx_bridge,op,n,arg,nx_ticks)){reply("Bridge request refused.");serial("NX02:BRIDGE_INPUT_REFUSED\r\n");return;}
    serial("NX02:BRIDGE_STARTED:");serial_num(nx_bridge.seq);serial(":");serial_num(op);serial(":");serial_num(n);serial("\r\n");reply("Host request queued; guest verifies all returned results independently.");
}
static void bridge_result_reply(void){
    char b[128];strcopy(b,nx_bridge.op==NX_BRIDGE_GHZ40?"Verified GHZ40 ones/preparations: ":"Verified parity odd count/N: ",sizeof(b));
    unsigned at=append_uint(b,strn(b),sizeof(b),nx_bridge.count);
    strcopy(b+at," / ",sizeof(b)-at);at=append_uint(b,strn(b),sizeof(b),nx_bridge.n);
    if(nx_bridge.op==NX_BRIDGE_GHZ40){strcopy(b+at,"; hash ",sizeof(b)-at);append_uint(b,strn(b),sizeof(b),nx_bridge.hash);}
    reply(b);
}
static void bridge_poll(void){
    if(nx_bridge.status!=NX_BRIDGE_BUSY)return;
    unsigned s=nx_bridge_step(&nx_bridge,nx_ticks,nx_bridge_uart_send,nx_bridge_uart_recv,0);
    if(s==NX_BRIDGE_BUSY)return;
    if(s==NX_BRIDGE_VERIFIED){
        serial("NX02:BRIDGE_VERIFIED:");serial_num(nx_bridge.seq);serial(":");serial_num(nx_bridge.op);serial(":");serial_num(nx_bridge.n);serial(":");serial_num(nx_bridge.arg);serial(":");serial_num(nx_bridge.count);serial(":");serial_num(nx_bridge.hash);serial("\r\n");
        bridge_result_reply();
    }else{
        serial("NX02:BRIDGE_FAILED:");serial_num(nx_bridge.seq);serial(":");serial_num(s);serial("\r\n");
        reply(s==NX_BRIDGE_TIMEOUT?"Host bridge timed out; no result admitted.":"Host result/transport refused; no result admitted.");
    }
}
static void bridge_status(void){serial("NX02:BRIDGE_STATUS:");serial_num(nx_bridge.seq);serial(":");serial_num(nx_bridge.status);serial("\r\n");if(nx_bridge.status==NX_BRIDGE_VERIFIED)bridge_result_reply();else reply(nx_bridge.status==NX_BRIDGE_BUSY?"Host request pending.":"Host bridge idle or last receipt refused.");}
