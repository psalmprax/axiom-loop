/* Native software compositor: original UI, antialiased licensed text atlas.
 * All displayed measurements come from DesktopState; no mock metric values. */
#define CW 1280u
#define CH 800u
#define INK 0xe9f0fa
#define MUTED 0x94a9c1
#define DIM 0x61778e
#define MINT 0x59e1be
#define VIOLET 0xa39aff
#define PANEL 0x172337
#define LINE 0x293950
#define BG 0x0d1523
static uint32_t canvas[CW*CH];
extern __attribute__((visibility("hidden"))) const unsigned char nx_font_start[],nx_font_end[];
static void pixel(int x,int y,uint32_t c){if((unsigned)x<CW&&(unsigned)y<CH)canvas[(unsigned)y*CW+(unsigned)x]=c;}
static void fill(int x,int y,int w,int h,uint32_t c){if(w<=0||h<=0)return;int a=x<0?0:x,b=y<0?0:y,r=x+w>(int)CW?(int)CW:x+w,t=y+h>(int)CH?(int)CH:y+h;for(int j=b;j<t;j++)for(int i=a;i<r;i++)canvas[(unsigned)j*CW+(unsigned)i]=c;}
static void blend(int x,int y,uint32_t c,unsigned alpha){if((unsigned)x>=CW||(unsigned)y>=CH||!alpha)return;uint32_t dst=canvas[(unsigned)y*CW+(unsigned)x];if(alpha==255){canvas[(unsigned)y*CW+(unsigned)x]=c;return;}unsigned b=((dst&255)*(255-alpha)+(c&255)*alpha+127)/255,g=(((dst>>8)&255)*(255-alpha)+((c>>8)&255)*alpha+127)/255,r=(((dst>>16)&255)*(255-alpha)+((c>>16)&255)*alpha+127)/255;canvas[(unsigned)y*CW+(unsigned)x]=(r<<16)|(g<<8)|b;}
static void rounded(int x,int y,int w,int h,int radius,uint32_t c){if(w<radius*2||h<radius*2)return;fill(x+radius,y,w-radius*2,h,c);fill(x,y+radius,radius,h-radius*2,c);fill(x+w-radius,y+radius,radius,h-radius*2,c);for(int dy=0;dy<radius;dy++)for(int dx=0;dx<radius;dx++){int a=radius-1-dx,b=radius-1-dy,dist=a*a+b*b;if(dist<=radius*radius){unsigned alpha=dist>(radius-1)*(radius-1)?180:255;blend(x+dx,y+dy,c,alpha);blend(x+w-1-dx,y+dy,c,alpha);blend(x+dx,y+h-1-dy,c,alpha);blend(x+w-1-dx,y+h-1-dy,c,alpha);}}}
static void panel(int x,int y,int w,int h){rounded(x,y,w,h,14,LINE);rounded(x+1,y+1,w-2,h-2,13,PANEL);}
static unsigned le16(const unsigned char *p){return (unsigned)p[0]|((unsigned)p[1]<<8);}
static unsigned le32(const unsigned char *p){return le16(p)|(le16(p+2)<<16);}
static const unsigned char *glyph(unsigned f,unsigned c){return nx_font_start+12+f*(4+950)+4+(c-32)*10;}
static int textwidth(unsigned f,const char *s){unsigned x=0;for(;*s;s++){unsigned c=(unsigned char)*s;if(c>=32&&c<=126)x+=le16(glyph(f,c)+4);}return (int)((x+32)/64);}
static void text(int x,int baseline,unsigned f,const char *s,uint32_t c){if(f>4)return;unsigned xpos=0;const unsigned char *bitmap=nx_font_start+12+le32(nx_font_start+8);for(;*s;s++){unsigned ch=(unsigned char)*s;if(ch<32||ch>126)continue;const unsigned char *g=glyph(f,ch);int gx=(int)(int8_t)g[0],gy=(int)(int8_t)g[1];unsigned w=g[2],h=g[3];const unsigned char *p=bitmap+le32(g+6);if(p+w*h>nx_font_end)return;int left=x+(int)((xpos+32)/64)+gx;for(unsigned j=0;j<h;j++)for(unsigned i=0;i<w;i++)blend(left+(int)i,baseline+gy+(int)j,c,p[j*w+i]);xpos+=le16(g+4);}}
static void centered(int x,int y,int w,unsigned f,const char *s,uint32_t c){text(x+(w-textwidth(f,s))/2,y,f,s,c);}
static char *number(uint64_t value,char out[32]){char rev[32];unsigned n=0,k=0;do{if(k&&k%3==0)rev[n++]=',';rev[n++]=(char)('0'+value%10);value/=10;k++;}while(value);unsigned i=0;while(n)out[i++]=rev[--n];out[i]=0;return out;}
static char *percent(uint64_t count,uint64_t total,char out[32]){uint64_t x=total?count*1000/total:0;unsigned i=0;if(x>=1000){out[i++]='1';out[i++]='0';out[i++]='0';}else{if(x>=100)out[i++]=(char)('0'+x/100);out[i++]=(char)('0'+(x/10)%10);}out[i++]='.';out[i++]=(char)('0'+x%10);out[i++]='%';out[i]=0;return out;}
static void line(int x0,int y0,int x1,int y1,uint32_t c){int dx=x1>x0?x1-x0:x0-x1,sx=x0<x1?1:-1,dy=y1>y0?y0-y1:y1-y0,sy=y0<y1?1:-1,err=dx+dy;for(;;){pixel(x0,y0,c);if(x0==x1&&y0==y1)break;int e=2*err;if(e>=dy){err+=dy;x0+=sx;}if(e<=dx){err+=dx;y0+=sy;}}}
static void icon(int x,int y,unsigned n,uint32_t c){
    if(n==0){rounded(x,y,7,7,2,c);rounded(x+11,y,7,7,2,c);rounded(x,y+11,7,7,2,c);rounded(x+11,y+11,7,7,2,c);}
    else if(n==1){for(int i=0;i<3;i++){fill(x,y+3+i*6,18,1,c);rounded(x+3+i*4,y+i*6,5,7,1,c);}}
    else if(n==2){for(int i=0;i<3;i++){rounded(x,y+i*6,3,3,1,c);fill(x+6,y+i*6+1,12,1,c);}}
    else if(n==3){rounded(x,y,18,18,4,c);rounded(x+3,y+3,12,12,2,0x26374a);fill(x+7,y+6,4,6,c);}
    else{line(x,y+3,x+6,y+9,c);line(x+6,y+9,x,y+15,c);fill(x+8,y+14,9,2,c);}
}
static void nav(const DesktopState *d){
    fill(0,0,228,CH,0x111e30);fill(227,0,1,CH,LINE);
    rounded(24,22,44,44,12,0x233d51);line(35,51,35,36,MINT);line(35,36,55,51,MINT);line(55,51,55,36,MINT);fill(39,44,13,2,MINT);
    text(81,43,2,"NEXUS",INK);text(81,61,0,"Quantum OS",MUTED);
    const char *names[]={"Overview","Circuit lab","Job queue","System","Terminal"};
    text(25,112,0,"WORKSPACE",DIM);
    for(unsigned i=0;i<5;i++){int y=126+(int)i*54;uint32_t c=i==d->view?MINT:MUTED;if(i==d->view){rounded(14,y,200,45,9,0x23384a);rounded(14,y+8,3,29,1,MINT);}icon(30,y+14,i,c);text(61,y+28,1,names[i],i==d->view?INK:MUTED);}
    panel(16,602,196,104);text(28,627,0,"HOST ENVIRONMENT",DIM);rounded(29,640,8,8,4,MINT);text(45,649,1,"Native x86-64",INK);text(28,675,0,"CPU pilot / ideal model",MUTED);text(28,693,0,"No attached QPU",DIM);
    fill(20,724,188,1,LINE);text(25,751,0,"NEXUS-KERNEL",MUTED);text(25,774,0,"v0.2  /  Developer preview",DIM);
}
static void button(int x,int y,int w,const char *s,int primary){rounded(x,y,w,36,8,primary?MINT:0x293d53);centered(x,y+23,w,0,s,primary?0x0b2d26:INK);}
static void metric(int x,int y,int w,const char *label,const char *value,const char *note,uint32_t accent){panel(x,y,w,108);text(x+18,y+28,0,label,MUTED);text(x+18,y+62,3,value,INK);text(x+18,y+88,0,note,accent);}
static void circuit(int x,int y,int w,int h,const NxJob *j){
    panel(x,y,w,h);text(x+22,y+35,2,"Circuit workspace",INK);text(x+22,y+59,0,"NEXUS-Q  /  compiled native IR",MUTED);
    rounded(x+w-104,y+18,82,28,8,0x2d3e56);centered(x+w-104,y+37,82,0,"GHZ / 40",VIOLET);
    int xs=x+84,xe=x+w-32;int ys=y+102;for(int row=0;row<4;row++){int yy=ys+row*40;const char *name=row==0?"q[0]":row==1?"q[1]":row==2?"q[2]":"q[39]";text(x+23,yy+5,4,name,MUTED);line(xs,yy,xe,yy,LINE);}
    int gg=xs+22;const char *ops[]={"H","T","H"};for(int i=0;i<3;i++){rounded(gg+i*61,ys-16,38,33,7,i==1?0x50406c:0x245d65);centered(gg+i*61,ys+5,38,1,ops[i],i==1?0xe1ceff:0x97ffe5);}
    for(int q=0;q<3;q++){int xx=gg+210+q*63;if(xx>xe-16)break;int yy=ys+40*(q+1);fill(xx,ys,2,yy-ys,MUTED);rounded(xx-4,ys-4,10,10,5,MINT);rounded(xx-13,yy-13,27,27,13,0x2d5264);fill(xx-6,yy,13,2,MINT);fill(xx,yy-6,2,13,MINT);}
    text(x+22,y+h-35,0,"Fanout view: remaining controlled-X gates folded",MUTED);
    char b[32];text(x+22,y+h-15,0,"Gates",DIM);text(x+76,y+h-15,0,number(j->ngates,b),MINT);text(x+134,y+h-15,0,"Terminal Z measurement",DIM);
}
static void outcomes(int x,int y,int w,int h,const NxJob *j){
    panel(x,y,w,h);text(x+20,y+35,2,"Measurement",INK);text(x+20,y+59,0,"Observed counts / independent shots",MUTED);
    uint64_t sum=j->counts[0]+j->counts[1];char b[32],p[32];
    for(unsigned i=0;i<2;i++){int yy=y+92+(int)i*85;text(x+20,yy,1,i?"All one":"All zero",INK);const char *s=percent(j->counts[i],sum,p);text(x+w-20-textwidth(1,s),yy,1,s,i?VIOLET:MINT);int linew=w-40;rounded(x+20,yy+13,linew,13,6,0x26374b);if(sum){int len=(int)((uint64_t)linew*j->counts[i]/sum);if(len>=12)rounded(x+20,yy+13,len,13,6,i?VIOLET:MINT);else fill(x+20,yy+13,len,13,i?VIOLET:MINT);}text(x+20,yy+48,0,number(j->counts[i],b),MUTED);}
    fill(x+20,y+h-65,w-40,1,LINE);text(x+20,y+h-43,0,"Exact model: 85.36% / 14.64%",MUTED);text(x+20,y+h-22,0,"32-bit finite-grid sampling",DIM);
}
static void queue_rows(int x,int y,int w,int h,const DesktopState *d){
    panel(x,y,w,h);text(x+20,y+32,2,"Execution queue",INK);char b[32];text(x+w-135,y+32,0,"CR3 switches",DIM);text(x+w-52,y+32,0,number(d->switches,b),MINT);
    const char *names[]={"Biased GHZ / 40","Bell pair / 2","Phase probe / 3"};
    for(unsigned i=0;i<3;i++){int yy=y+57+(int)i*34;const NxJob *j=d->jobs[i];if(i)fill(x+20,yy-19,w-40,1,LINE);rounded(x+20,yy-13,8,8,4,j->status==2?MINT:VIOLET);text(x+38,yy,1,names[i],INK);text(x+245,yy,0,"Ring 3",MUTED);text(x+332,yy,0,number(j->done,b),INK);if(j->target){int bw=(int)((uint64_t)(w-520)*j->done/j->target);rounded(x+430,yy-10,w-520,8,4,0x26374b);fill(x+430,yy-10,bw,8,j->status==2?MINT:VIOLET);}text(x+w-74,yy,0,j->status==2?"Done":j->status==3?"Failed":"Ready",j->status==2?MINT:VIOLET);}
}
static void details(const DesktopState *d,int x,int y,int w,int h){
    panel(x,y,w,h);const char *head=d->view==1?"Compiled programs":d->view==2?"Scheduler and jobs":d->view==3?"Kernel and devices":"Native console";text(x+24,y+40,2,head,INK);
    char b[32];if(d->view==1){text(x+24,y+76,1,"quantum fn biased_ghz() {",MINT);text(x+38,y+104,4,"template = qubits[40]();",INK);text(x+38,y+130,4,"H(template[0]); T(template[0]); H(template[0]);",INK);text(x+38,y+156,4,"for i in 1..40 { CX(template[0], template[i]); }",INK);text(x+38,y+182,4,"ensemble = repeat_independent(template, copies = 250_000);",INK);text(x+38,y+208,4,"execute_stream(ensemble);",INK);text(x+24,y+234,4,"}",MINT);text(x+24,y+270,0,"Hosted parser lowers source to validated native job ABI. Editing is not yet supported.",MUTED);circuit(x+22,y+290,w-44,h-312,d->jobs[0]);}
    else if(d->view==2){text(x+24,y+80,1,"Bounded round-robin batches / per-job page tables",MUTED);queue_rows(x+22,y+107,w-44,183,d);text(x+24,y+330,1,"Scheduler context switches",INK);text(x+24,y+370,3,number(d->switches,b),MINT);text(x+24,y+420,0,"Timer ticks",MUTED);text(x+24,y+452,2,number(d->ticks,b),INK);text(x+24,y+504,0,"Each invocation returns through an interrupt gate; no cross-process memory sharing.",MUTED);}
    else if(d->view==3){const char *names[]={"Virtual memory","Privilege separation","NX protection","Interrupt timer","PS/2 input","Checkpoint device","Distributed workers","Physical GPU / QPU","Native CPython"};const char *values[]={"Own CR3 / 4 KiB user pages","Ring 3 / fault return",d->nx_enabled?"Enabled":"Unsupported","PIT 100 Hz",d->mouse_present?"Keyboard + mouse":"Keyboard polling",d->storage_ok?"ATA journal verified":"Not available","External reference only","Not attached","Not ported"};for(unsigned i=0;i<9;i++){int yy=y+79+(int)i*48;fill(x+24,yy+19,w-48,1,LINE);text(x+24,yy,1,names[i],INK);text(x+320,yy,1,values[i],i<6?MINT:MUTED);} }
    else{text(x+24,y+80,4,"[kernel] ExitBootServices complete",MINT);text(x+24,y+107,4,"[kernel] isolated page tables + GDT + IDT",MINT);text(x+24,y+134,4,"[runtime] native bounded quantum program execution",MINT);text(x+24,y+161,4,d->storage_ok?"[disk] dedicated two-slot checkpoint journal":"[disk] no validated dedicated disk",MUTED);text(x+24,y+188,4,"[device] physical GPU and QPU not attached",MUTED);text(x+24,y+242,1,"Keyboard shortcuts",INK);text(x+24,y+274,0,"1-5  switch workspace    R  run again    P  pause/resume",MUTED);text(x+24,y+298,0,"S  checkpoint    L  recover    T  console window    Esc  close",MUTED);text(x+24,y+350,0,"Native CPython is not yet installed; this is a status console, not a shell.",MUTED);}
}
static void nx_draw(const DesktopState *d){
    const NxJob *j=d->jobs[0];char b[32],c[32],e[32];
    for(unsigned y=0;y<CH;y++){uint32_t bg=((13+y/160)<<16)|((21+y/100)<<8)|(35+y/75);fill(0,(int)y,CW,1,bg);}nav(d);
    text(252,39,0,"NEXUS OS  /  WORKSPACE",MUTED);rounded(1067,22,180,30,9,0x223b40);rounded(1080,33,8,8,4,MINT);text(1096,42,0,"Native runtime online",MINT);
    text(252,85,3,d->view==0?"Quantum control center":d->view==1?"Circuit lab":d->view==2?"Job scheduler":d->view==3?"System settings":"Developer terminal",INK);
    text(252,111,0,"Independent quantum preparations  /  native CPU pilot",MUTED);
    button(1035,67,103,d->paused?"Resume":"Pause",0);button(1148,67,99,"Run again",1);
    if(d->view==0){
        metric(252,132,238,"LOGICAL SLOTS",number(j->done*j->width,b),"Independent stream",MINT);
        metric(502,132,238,"COHERENT WIDTH",number(j->width,c),"GHZ template",VIOLET);
        metric(752,132,238,"JOBS COMPLETED",number(d->completed,e),"Isolated user tasks",MINT);
        metric(1002,132,245,"CHECKPOINT",d->storage_ok?(d->checkpoint_seq?"Saved":"Ready"):"Offline",d->restored?"Journal recovered":d->storage_ok?"ATA dual-slot journal":"No device attached",d->storage_ok?MINT:MUTED);
        circuit(252,255,623,313,j);outcomes(887,255,360,313,j);queue_rows(252,580,995,157,d);
    }else details(d,252,132,995,605);
    fill(228,747,CW-228,53,0x121f30);fill(228,747,CW-228,1,LINE);text(252,778,0,"Ring 3 / independent processes",MINT);text(508,778,0,"1-5 switch workspace",MUTED);button(884,755,100,"Checkpoint",0);button(995,755,102,"Recover",0);button(1108,755,139,"Open console",0);
    if(d->overlay){int x=390,y=183,w=690,h=344;rounded(x+8,y+12,w,h,17,0x080e18);panel(x,y,w,h);rounded(x+1,y+1,w-2,44,13,0x21354b);icon(x+18,y+14,4,MINT);text(x+48,y+29,1,"Native console",INK);button(x+w-57,y+5,46,"X",0);text(x+24,y+80,4,"NEXUS-KERNEL 0.2",MINT);text(x+24,y+108,4,"User-space mathematical pilot: online",INK);text(x+24,y+136,4,"Memory: separate CR3 / user mappings",INK);text(x+24,y+164,4,"Fault probes: kernel read and NX data execution",INK);text(x+24,y+192,4,"Real device backends: not attached",MUTED);text(x+24,y+238,0,"Esc to close  /  M opens workspace",MUTED);}
    if(d->mouse_present){int x=(int)((uint64_t)d->mouse_x*CW/screen.width),y=(int)((uint64_t)d->mouse_y*CH/screen.height);for(int i=0;i<17;i++)for(int k=0;k<=i/2;k++)pixel(x+k,y+i,k==0||k==i/2||i==16?0x08101b:0xf3f7ff);}
    if(!screen.base)return;volatile uint32_t *target=(volatile uint32_t*)(uintptr_t)screen.base;
    if(screen.width==CW&&screen.height==CH&&screen.format==1){for(unsigned y=0;y<CH;y++)for(unsigned x=0;x<CW;x++)target[(uint64_t)y*screen.stride+x]=canvas[y*CW+x];}
    else for(unsigned y=0;y<screen.height;y++)for(unsigned x=0;x<screen.width;x++)target[(uint64_t)y*screen.stride+x]=color(canvas[((uint64_t)y*CH/screen.height)*CW+(uint64_t)x*CW/screen.width]);
}
