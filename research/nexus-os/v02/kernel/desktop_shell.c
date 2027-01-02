/* Native desktop shell. Original procedural artwork and iconography; no third-party desktop assets. */
#define SHELL_LIMIT NX_DESKTOP_APPS
#define SHELL_TOP 50
#define SHELL_BOTTOM 986
#define SHELL_DOCK_X 696
#define SHELL_DOCK_Y 1000
#define SHELL_DOCK_W 599
#define SHELL_DOCK_H 66
static const char* shell_names[]={"Mission Control","Circuit Lab","Task Manager","System & Network","Terminal","Files","Science Studio"};
static const char* shell_notes[]={"Quantum workspace","Gate explorer","Execution monitor","Display and network","Command workspace","Persistent storage","Scientific tools"};
static const uint32_t shell_colors[]={0x53e1c4,0xb9a9ff,0x86caff,0x9ca8f5,0x80e5bc,0xf4ca91,0x63d9cd};
static unsigned wallpaper_ready;
extern __attribute__((visibility("hidden"))) const unsigned char nx_wallpaper_start[],nx_wallpaper_end[];
static unsigned clampu(int n,unsigned max){return n<0?0:(unsigned)n>max?max:(unsigned)n;}
static int between(int x,int a,int b){return x>=a&&x<b;}
static unsigned glow(int x,int y,int cx,int cy,int rx,int ry){int64_t a=(int64_t)(x-cx)*(x-cx)*256/(rx*rx),b=(int64_t)(y-cy)*(y-cy)*256/(ry*ry);unsigned q=clampu(256-(int)(a+b),256);return q*q/256;}
static uint32_t wallpaper_at(int x,int y){
    /* Smooth original folded ribbon: elliptical light fields and three curved
       sheets, all computed on integer geometry and cached once per boot. */
    uint32_t c=mixrgb(0x101a34,0x101b2c,(unsigned)y*240/1080);
    c=mixrgb(c,0x24446c,glow(x,y,1420,420,1120,920)*3/4);
    c=mixrgb(c,0x243b59,glow(x,y,500,1080,1100,680)/2);
    c=mixrgb(c,0x4c3b75,glow(x,y,1800,120,1100,660)/2);
    int t=x-1260;int curve=402+(t*t)/4300-(t*3)/11;
    int v=y-curve;int w=146+(x>420?(x-420)/16:0);
    if(v>=-w&&v<=w){unsigned p=(unsigned)(v+w)*256/(2*w);uint32_t r=mixrgb(0x14356a,0x566db4,p);r=mixrgb(r,0x8d99ed,glow(x,y,1610,300,800,550)/2);unsigned edge=clampu((w-(v<0?-v:v))*18,236);c=mixrgb(c,r,edge);}
    int curve2=curve+224-(t*t)/8500;v=y-curve2;w=138+(x>440?(x-440)/14:0);
    if(v>=-w&&v<=w){unsigned p=(unsigned)(v+w)*256/(2*w);uint32_t r=mixrgb(0x173f75,0x224d74,p);r=mixrgb(r,0x6bb2c4,glow(x,y,1200,520,960,590)*3/4);unsigned edge=clampu((w-(v<0?-v:v))*20,249);c=mixrgb(c,r,edge);}
    int curve3=curve2+256+(t*t)/7500;v=y-curve3;w=76+(x>600?(x-600)/16:0);
    if(v>=-w&&v<=w){unsigned p=(unsigned)(v+w)*256/(2*w);uint32_t r=mixrgb(0x183a62,0x183341,p);r=mixrgb(r,0x358a97,glow(x,y,1620,770,970,430)*3/4);unsigned edge=clampu((w-(v<0?-v:v))*22,236);c=mixrgb(c,r,edge);}
    /* Subtle darkness behind desktop shortcuts, no fake screen telemetry. */
    c=mixrgb(c,0x10172b,glow(x,y,-110,400,850,1020)/2);
    return c;
}
static uint32_t wallpaper_rgb(unsigned x,unsigned y){const unsigned char*p=nx_wallpaper_start+((unsigned)y*512u+x)*3u;return (uint32_t)p[0]<<16|(uint32_t)p[1]<<8|p[2];}
static void wallpaper(void){if(!wallpaper_ready){unsigned valid=(uintptr_t)nx_wallpaper_end-(uintptr_t)nx_wallpaper_start==512u*288u*3u;for(unsigned y=0;y<CH;y++){uint64_t fy=(uint64_t)y*(287u<<16)/(CH-1);unsigned ay=(unsigned)(fy>>16),by=ay<287?ay+1:ay,dy=(unsigned)(fy>>8)&255;for(unsigned x=0;x<CW;x++){uint64_t fx=(uint64_t)x*(511u<<16)/(CW-1);unsigned ax=(unsigned)(fx>>16),bx=ax<511?ax+1:ax,dx=(unsigned)(fx>>8)&255;wallpaper_pixels[y*CW+x]=valid?mixrgb(mixrgb(wallpaper_rgb(ax,ay),wallpaper_rgb(bx,ay),dx),mixrgb(wallpaper_rgb(ax,by),wallpaper_rgb(bx,by),dx),dy):wallpaper_at((int)x,(int)y);}}wallpaper_ready=1;}for(unsigned i=0;i<CW*CH;i++)canvas[i]=wallpaper_pixels[i];}
static void nx_mark(int x,int y,int s){rounded(x,y,s,s,s/4,0x153b50);int a=s/4,b=s/2;thick(x+a,y+s-a,x+a,y+a,MINT);thick(x+a,y+a,x+a+b,y+s-a,MINT);thick(x+a+b,y+s-a,x+a+b,y+a,MINT);dot(x+a,y+a,3,MINT);dot(x+a+b,y+s-a,3,MINT);}
static void shell_icon(int x,int y,unsigned app,int size){uint32_t c=shell_colors[app];rounded(x,y,size,size,size/4,0x1e324e);rounded(x+2,y+2,size-4,size-4,size/4-1,0x22334c);icon(x+(size-25)/2,y+(size-25)/2,app,c);}
#include "desktop_welcome.c"
static const NxWindow* shell_window(const DesktopState*d,unsigned i){return &d->windows[i];}
static void shell_client(const NxWindow*w,int *cx,int *cy,int *cw,int *ch){int aw=w->w-16,ah=w->h-62;*cw=aw;*ch=aw*1080/1640;if(*ch>ah){*ch=ah;*cw=ah*1640/1080;}*cx=w->x+8+(aw-*cw)/2;*cy=w->y+54+(ah-*ch)/2;}
static int shell_to_workspace(const NxWindow*w,unsigned x,unsigned y,unsigned*ox,unsigned*oy){int px,py,pw,ph;shell_client(w,&px,&py,&pw,&ph);if(!between((int)x,px,px+pw)||!between((int)y,py,py+ph))return 0;*ox=280u+(unsigned)((uint64_t)(x-(unsigned)px)*1640/(unsigned)pw);*oy=(unsigned)((uint64_t)(y-(unsigned)py)*1080/(unsigned)ph);return 1;}
static void shell_window_draw(const DesktopState*d,unsigned app){const NxWindow*w=shell_window(d,app);int x=w->x,y=w->y,ww=w->w,hh=w->h,focus=d->shell_focus==app+1;for(int z=24;z>=4;z-=4){int a=24-z;rounded(x-z/2,y+5-z/4,ww+z,hh+z,18,0x101928+(unsigned)a*0x000101);}
    rounded(x,y,ww,hh,15,focus?0x789db6:0x43536d);rounded(x+1,y+1,ww-2,hh-2,14,0x142032);rounded(x+2,y+2,ww-4,51,13,focus?0x2a3d54:0x223248);fill(x+2,y+40,ww-4,12,focus?0x2a3d54:0x223248);shell_icon(x+14,y+10,app,32);text(x+58,y+34,7,shell_names[app],INK);text(x+ww-340,y+33,6,focus?"ACTIVE WINDOW":"BACKGROUND",focus?MINT:DIM);
    int bx=x+ww-153;for(unsigned i=0;i<3;i++){rounded(bx+(int)i*47,y+9,43,33,7,i==2?0x542a3c:0x25364a);int q=bx+(int)i*47;if(i==0)fill(q+13,y+29,17,2,INK);else if(i==1){fill(q+13,y+18,17,2,INK);fill(q+13,y+31,17,2,INK);fill(q+13,y+18,2,15,INK);fill(q+28,y+18,2,15,INK);}else{thick(q+15,y+18,q+28,y+31,0xffa4ac);thick(q+28,y+18,q+15,y+31,0xffa4ac);}}
    if(app==6){scientific_draw(d,sci_client(w));}else if(app==5){files_draw(d,sci_client(w));}else if(app==2){tasks_draw(d,sci_client(w));}else{
    DesktopState view=*d;view.view=app;view.overlay=0;canvas=app_pixels;render_workspace(&view);canvas=desktop_pixels;
    int cx,cy,cw,ch;shell_client(w,&cx,&cy,&cw,&ch);uint64_t stepx=(UINT64_C(1640)<<16)/(unsigned)cw,stepy=(UINT64_C(1080)<<16)/(unsigned)ch;for(int j=0;j<ch;j++){uint64_t fy=(uint64_t)j*stepy;unsigned a=(unsigned)(fy>>16),dy=(unsigned)(fy>>8)&255,b=a+1<CH?a+1:a;for(int i=0;i<cw;i++){uint64_t fx=((uint64_t)280<<16)+(uint64_t)i*stepx;unsigned u=(unsigned)(fx>>16),dx=(unsigned)(fx>>8)&255,v=u+1<CW?u+1:u;uint32_t p=mixrgb(mixrgb(app_pixels[a*CW+u],app_pixels[a*CW+v],dx),mixrgb(app_pixels[b*CW+u],app_pixels[b*CW+v],dx),dy);pixel(cx+i,cy+j,p);}}}
    if(!w->maximized){for(int i=0;i<3;i++)line(x+ww-8-i*4,y+hh-6,x+ww-6,y+hh-8-i*4,DIM);}
}
static void shell_dock(const DesktopState*d){rounded(SHELL_DOCK_X-3,SHELL_DOCK_Y+5,SHELL_DOCK_W+6,SHELL_DOCK_H,22,0x0d1526);rounded(SHELL_DOCK_X,SHELL_DOCK_Y,SHELL_DOCK_W,SHELL_DOCK_H,20,0x35445c);rounded(SHELL_DOCK_X+1,SHELL_DOCK_Y+1,SHELL_DOCK_W-2,SHELL_DOCK_H-2,19,0x142135);nx_mark(SHELL_DOCK_X+13,SHELL_DOCK_Y+11,44);fill(SHELL_DOCK_X+69,SHELL_DOCK_Y+14,1,38,LINE);for(unsigned n=0;n<SHELL_LIMIT;n++){int x=SHELL_DOCK_X+81+(int)n*71;int y=SHELL_DOCK_Y+9;if(d->shell_focus==n+1&&!d->windows[n].minimized)rounded(x-6,y-3,60,55,12,0x344a60);shell_icon(x,y,n,46);if(d->windows[n].opened)rounded(x+14,SHELL_DOCK_Y+58,18,3,1,d->shell_focus==n+1&&!d->windows[n].minimized?MINT:DIM);}}
static void launcher(const DesktopState*d){(void)d;int x=626,y=395,w=875,h=584;rounded(x-7,y+6,w+14,h+7,24,0x101829);rounded(x,y,w,h,22,0x4c607a);rounded(x+1,y+1,w-2,h-2,21,0x19283d);text(x+32,y+48,3,"Applications",INK);text(x+34,y+79,0,"Start with Science Studio, Files or System & Network",MUTED);fill(x+32,y+102,w-64,1,LINE);for(unsigned i=0;i<SHELL_LIMIT;i++){int q=i==6?x+649:x+28+(int)(i%3)*207,r=i==6?y+126:y+126+(int)(i/3)*174;rounded(q,r,194,154,16,0x24364c);shell_icon(q+68,r+19,i,58);centered(q,r+106,194,7,shell_names[i],INK);centered(q,r+133,194,6,shell_notes[i],DIM);}rounded(x+649,y+300,194,154,16,0x1d3445);text(x+663,y+334,6,"Start here",MINT);text(x+663,y+365,6,"Science: run examples",MUTED);text(x+663,y+394,6,"System: network status",DIM);fill(x+32,y+h-94,w-64,1,LINE);text(x+34,y+h-56,0,"F10 launcher  |  1-7 apps  |  F11 full screen",MUTED);right(x+w-30,y+h-23,6,"NEXUS-QOS  /  Developer preview",DIM);}
static unsigned shell_launcher_app_at(unsigned x,unsigned y){
    if(x>=1275&&x<1469&&y>=521&&y<675)return 6;
    if(x>=654&&x<1262&&y>=521&&y<849){
        unsigned i=(x-654)/207,j=(y-521)/174;
        if(i<3&&j<2&&(x-654)%207<194&&(y-521)%174<154)return j*3+i;
    }
    return NX_DESKTOP_APPS;
}
static unsigned shell_shortcut_app_at(unsigned x,unsigned y){
    static const unsigned a[]={0,1,5,4,6,3};
    if(x<165&&y>=92&&y<903){unsigned i=(y-92)/140;if(i<6&&(y-92)%140<111)return a[i];}
    return NX_DESKTOP_APPS;
}
static void render_shell(const DesktopState*d){wallpaper();fill(0,0,CW,SHELL_TOP,0x111d2f);fill(0,SHELL_TOP-1,CW,1,0x35445c);nx_mark(18,9,32);text(63,31,7,"NEXUS",INK);text(159,31,0,"Desktop",MUTED);network_top_badge(d);dot(1710,25,5,d->paused?GOLD:MINT);text(1724,30,6,d->paused?"Paused":"Native CPU online",d->paused?GOLD:MINT);text(1438,30,6,"x86-64  /  Ideal model",DIM);char b[32];text(24,1053,6,"Workspace 01",MUTED);right(1893,1053,6,"Uptime ticks ",MUTED);right(1893,1032,6,number(d->ticks,b),INK);
    /* Desktop shortcuts are real app launch targets, not decorative tiles. */
    const unsigned shortcuts[]={0,1,5,4,6,3};for(unsigned k=0;k<6;k++){unsigned app=shortcuts[k];int yy=92+(int)k*140;shell_icon(54,yy,app,64);centered(9,yy+87,154,0,shell_names[app],INK);}
    /* Preserve complete per-app views; paint all non-minimized windows back to front. */
    unsigned done=0;for(unsigned pass=0;pass<SHELL_LIMIT;pass++){unsigned best=SHELL_LIMIT,bz=UINT32_MAX;for(unsigned i=0;i<SHELL_LIMIT;i++){const NxWindow*w=&d->windows[i];if(!(done&(1u<<i))&&w->opened&&!w->minimized&&(best==SHELL_LIMIT||w->z<bz)){best=i;bz=w->z;}}if(best==SHELL_LIMIT)break;done|=1u<<best;shell_window_draw(d,best);}
    welcome_draw(d);shell_dock(d);if(d->shell_launcher)launcher(d);
}
