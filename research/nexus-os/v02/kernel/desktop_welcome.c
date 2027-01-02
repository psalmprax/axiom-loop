/* Native first-run dashboard. The cards execute actual existing app routes;
 * they do not simulate browser/office apps or advertise unsupported hardware. */
#define NX_WELCOME_SCIENCE 1u
#define NX_WELCOME_QUANTUM 2u
#define NX_WELCOME_FILES 3u
#define NX_WELCOME_NETWORK 4u
static int welcome_visible(const DesktopState*d){
    if(d->shell_launcher)return 0;
    for(unsigned i=0;i<NX_DESKTOP_APPS;i++)if(d->windows[i].opened&&!d->windows[i].minimized)return 0;
    return 1;
}
static inline unsigned welcome_action_at(const DesktopState*d,unsigned x,unsigned y){
    if(!welcome_visible(d))return 0;
    /* Four nonoverlapping cards; match the precise painter rectangles. */
    if(x>=452&&x<960&&y>=368&&y<537)return NX_WELCOME_SCIENCE;
    if(x>=980&&x<1488&&y>=368&&y<537)return NX_WELCOME_QUANTUM;
    if(x>=452&&x<960&&y>=557&&y<726)return NX_WELCOME_FILES;
    if(x>=980&&x<1488&&y>=557&&y<726)return NX_WELCOME_NETWORK;
    return 0;
}
static void welcome_card(int x,int y,unsigned icon_id,const char*title,const char*line1,const char*line2,const char*action){
    rounded(x,y,508,169,16,0x35485d);rounded(x+1,y+1,506,167,15,0x22334b);
    shell_icon(x+21,y+24,icon_id,53);
    text(x+92,y+44,7,title,INK);text(x+92,y+78,6,line1,MUTED);text(x+92,y+104,6,line2,DIM);
    rounded(x+92,y+122,255,30,8,0x255149);text(x+105,y+143,6,action,MINT);
}
static void welcome_draw(const DesktopState*d){
    if(!welcome_visible(d))return;
    rounded(414,224,1120,570,23,0x0d1526);rounded(420,215,1100,565,22,0x536780);
    rounded(421,216,1098,563,21,0x142235);
    text(452,271,3,"Welcome to NEXUS-QOS",INK);
    text(454,309,0,"Start an actual native experiment, inspect the output, or open your workspace.",MUTED);
    fill(452,337,1036,1,LINE);
    welcome_card(452,368,6,"Discover an equation","Use real integer observations.","Find a law, test held-out data.","Open Science Studio  >");
    welcome_card(980,368,1,"Run a quantum demo","Execute a bounded Grover search.","Inspect the actual probability receipt.","Run native demo  >");
    welcome_card(452,557,5,"Browse your files","Open, edit, save and run supported files.","Research records persist on your state disk.","Open Files  >");
    welcome_card(980,557,3,"System & network","Inspect display mode and virtual adapter.","Network status is not Internet connectivity.","Open System  >");
    text(453,756,6,"All current quantum operations are simulations on your classical CPU. F11 toggles the workspace.",DIM);
}
