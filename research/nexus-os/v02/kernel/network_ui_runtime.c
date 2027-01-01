/* Read-only UI inventory. Scanning does not configure a NIC or send packets.
 * Do not turn a link-carrier bit into an IP/Internet connectivity claim. */
static uint64_t network_last_refresh;
static int network_inventory_equal(const NxNetInventory*a,const NxNetInventory*b){
    if(a->version!=b->version||a->devices!=b->devices||a->adapter!=b->adapter||a->link!=b->link||a->driver!=b->driver||a->flags!=b->flags||a->vendor!=b->vendor||a->device!=b->device||a->bus!=b->bus||a->slot!=b->slot||a->function!=b->function||a->subclass!=b->subclass||a->io_base!=b->io_base||a->mmio_base!=b->mmio_base)return 0;
    for(unsigned i=0;i<6;i++)if(a->mac[i]!=b->mac[i])return 0;
    return 1;
}
static void network_inventory_refresh(unsigned force){
    if(!force&&nx_ticks-network_last_refresh<1000u)return;
    network_last_refresh=nx_ticks;
    NxNetInventory n={0};
    (void)nx_net_inventory(&n);
    if(force||!network_inventory_equal(&n,&state.network_inventory)){
        copy_bytes(&state.network_inventory,&n,sizeof n);
        dirty=1;
        serial("NX15:NET_UI:");
        serial_num(n.version);serial(":");serial_num(n.devices);serial(":");
        serial_num(n.adapter);serial(":");serial_num(n.link);serial(":");
        serial_num(n.driver);serial(":");serial_num(n.flags);serial(":");
        serial_num(n.vendor);serial(":");serial_num(n.device);serial("\r\n");
    }
}
