/* Native FHD renderer, separate from preserved legacy desktop source. */
#define CW 1920u
#define CH 1080u
#define BG 0x0b1220u
#define SIDEBAR 0x101a2au
#define PANEL 0x152235u
#define INSET 0x101b2du
#define LINE 0x2a3a50u
#define INK 0xf0f5fbu
#define MUTED 0xaabbd0u
#define DIM 0x8298b0u
#define MINT 0x53e1c4u
#define VIOLET 0xb9a9ffu
#define CYAN 0x86caffu
#define GOLD 0xf4ca91u
#define ERROR 0xff9a9au
#define SX 280
#define MAIN 318
#define RIGHT 1880
#define GAP 20
#define NAV_Y 188
#define NAV_STEP 66
static uint32_t desktop_pixels[CW*CH],app_pixels[CW*CH],wallpaper_pixels[CW*CH];
static uint32_t *canvas=desktop_pixels;
static int clip_x=0,clip_y=0,clip_r=(int)CW,clip_b=(int)CH;
extern __attribute__((visibility("hidden"))) const unsigned char nx_font_start[],nx_font_end[];
static void pixel(int x,int y,uint32_t c){if((unsigned)x<CW&&(unsigned)y<CH&&x>=clip_x&&x<clip_r&&y>=clip_y&&y<clip_b)canvas[(unsigned)y*CW+(unsigned)x]=c;}
static void fill(int x,int y,int w,int h,uint32_t c){if(w<=0||h<=0)return;int a=x<0?0:x,b=y<0?0:y,r=x+w>(int)CW?(int)CW:x+w,t=y+h>(int)CH?(int)CH:y+h;if(a<clip_x)a=clip_x;if(b<clip_y)b=clip_y;if(r>clip_r)r=clip_r;if(t>clip_b)t=clip_b;for(int j=b;j<t;j++)for(int i=a;i<r;i++)canvas[(unsigned)j*CW+(unsigned)i]=c;}
static void blend(int x,int y,uint32_t c,unsigned alpha){if((unsigned)x>=CW||(unsigned)y>=CH||x<clip_x||x>=clip_r||y<clip_y||y>=clip_b||!alpha)return;uint32_t dst=canvas[(unsigned)y*CW+(unsigned)x];if(alpha==255){canvas[(unsigned)y*CW+(unsigned)x]=c;return;}unsigned b=((dst&255)*(255-alpha)+(c&255)*alpha+127)/255,g=(((dst>>8)&255)*(255-alpha)+((c>>8)&255)*alpha+127)/255,r=(((dst>>16)&255)*(255-alpha)+((c>>16)&255)*alpha+127)/255;canvas[(unsigned)y*CW+(unsigned)x]=(r<<16)|(g<<8)|b;}
static void rounded(int x,int y,int w,int h,int radius,uint32_t c){if(w<radius*2||h<radius*2)return;fill(x+radius,y,w-radius*2,h,c);fill(x,y+radius,radius,h-radius*2,c);fill(x+w-radius,y+radius,radius,h-radius*2,c);for(int dy=0;dy<radius;dy++)for(int dx=0;dx<radius;dx++){int a=radius-1-dx,b=radius-1-dy,dist=a*a+b*b;if(dist<=radius*radius){unsigned alpha=dist>(radius-1)*(radius-1)?180:255;blend(x+dx,y+dy,c,alpha);blend(x+w-1-dx,y+dy,c,alpha);blend(x+dx,y+h-1-dy,c,alpha);blend(x+w-1-dx,y+h-1-dy,c,alpha);}}}
static void panel(int x,int y,int w,int h){rounded(x,y,w,h,14,LINE);rounded(x+1,y+1,w-2,h-2,13,PANEL);}
static unsigned le16(const unsigned char *p){return (unsigned)p[0]|((unsigned)p[1]<<8);}
static unsigned le32(const unsigned char *p){return le16(p)|(le16(p+2)<<16);}
static const unsigned char *glyph(unsigned f,unsigned c){return nx_font_start+12+f*(4+950)+4+(c-32)*10;}
static int textwidth(unsigned f,const char *s){unsigned x=0;for(;*s;s++){unsigned c=(unsigned char)*s;if(c>=32&&c<=126)x+=le16(glyph(f,c)+4);}return (int)((x+32)/64);}
static void text(int x,int baseline,unsigned f,const char *s,uint32_t c){if(f>7)return;unsigned xpos=0;const unsigned char *bitmap=nx_font_start+12+le32(nx_font_start+8);for(;*s;s++){unsigned ch=(unsigned char)*s;if(ch<32||ch>126)continue;const unsigned char *g=glyph(f,ch);int gx=(int)(int8_t)g[0],gy=(int)(int8_t)g[1];unsigned w=g[2],h=g[3];const unsigned char *p=bitmap+le32(g+6);if(p+w*h>nx_font_end)return;int left=x+(int)((xpos+32)/64)+gx;for(unsigned j=0;j<h;j++)for(unsigned i=0;i<w;i++)blend(left+(int)i,baseline+gy+(int)j,c,p[j*w+i]);xpos+=le16(g+4);}}
static void centered(int x,int y,int w,unsigned f,const char *s,uint32_t c){text(x+(w-textwidth(f,s))/2,y,f,s,c);}
static char *number(uint64_t value,char out[32]){char rev[32];unsigned n=0,k=0;do{if(k&&k%3==0)rev[n++]=',';rev[n++]=(char)('0'+value%10);value/=10;k++;}while(value);unsigned i=0;while(n)out[i++]=rev[--n];out[i]=0;return out;}
static char *percent(uint64_t count,uint64_t total,char out[32]){uint64_t x=total?(count*1000+total/2)/total:0;unsigned i=0;if(x>=1000){out[i++]='1';out[i++]='0';out[i++]='0';}else{if(x>=100)out[i++]=(char)('0'+x/100);out[i++]=(char)('0'+(x/10)%10);}out[i++]='.';out[i++]=(char)('0'+x%10);out[i++]='%';out[i]=0;return out;}
static void line(int x0,int y0,int x1,int y1,uint32_t c){int dx=x1>x0?x1-x0:x0-x1,sx=x0<x1?1:-1,dy=y1>y0?y0-y1:y1-y0,sy=y0<y1?1:-1,err=dx+dy;for(;;){pixel(x0,y0,c);if(x0==x1&&y0==y1)break;int e=2*err;if(e>=dy){err+=dy;x0+=sx;}if(e<=dx){err+=dx;y0+=sy;}}}
static void right(int x,int y,unsigned f,const char*s,uint32_t c){text(x-textwidth(f,s),y,f,s,c);}
static void dot(int x,int y,int r,uint32_t c){rounded(x-r,y-r,2*r+1,2*r+1,r,c);}
static void thick(int x0,int y0,int x1,int y1,uint32_t c){line(x0,y0,x1,y1,c);line(x0+1,y0,x1+1,y1,c);line(x0,y0+1,x1,y1+1,c);}
static void icon(int x,int y,unsigned n,uint32_t c){
    if(n==0){rounded(x,y,10,10,2,c);rounded(x+15,y,10,10,2,c);rounded(x,y+15,10,10,2,c);rounded(x+15,y+15,10,10,2,c);}
    else if(n==1){for(int i=0;i<3;i++){fill(x,y+4+i*8,25,2,c);rounded(x+4+i*6,y+i*8,7,10,2,c);}}
    else if(n==2){for(int i=0;i<3;i++){dot(x+3,y+4+i*8,2,c);fill(x+9,y+3+i*8,15,2,c);}}
    else if(n==3){rounded(x,y,25,25,5,c);rounded(x+3,y+3,19,19,3,SIDEBAR);rounded(x+9,y+9,7,7,2,c);}
    else if(n==6){/* Scientific studio: bounded geometry and verification mark. */line(x+2,y+22,x+12,y+2,c);line(x+12,y+2,x+23,y+22,c);line(x+23,y+22,x+2,y+22,c);dot(x+2,y+22,3,c);dot(x+12,y+2,3,c);dot(x+23,y+22,3,c);dot(x+12,y+15,3,c);line(x+2,y+22,x+12,y+15,c);line(x+12,y+15,x+23,y+22,c);}else if(n==4){thick(x+1,y+4,x+9,y+12,c);thick(x+9,y+12,x+1,y+20,c);fill(x+14,y+20,10,2,c);}else{rounded(x,y+5,25,20,3,c);rounded(x+2,y,11,8,2,c);rounded(x+3,y+8,19,14,2,SIDEBAR);fill(x+6,y+12,13,2,c);fill(x+6,y+17,10,2,c);}
}
static const char *names[]={"Biased GHZ","Bell pair","Phase probe"};
static const char *subnames[]={"40-wire template","2-wire circuit","3-wire circuit"};
static const char *status(const NxJob*j){return j->status==2?"Complete":j->status==3?"Rejected":j->status==1?"Running":"Ready";}
static uint32_t statuscolor(const NxJob*j){return j->status==2?MINT:j->status==3?ERROR:VIOLET;}
static void badge(int x,int y,int w,const char*s,uint32_t fg,uint32_t bg){rounded(x,y,w,34,10,bg);centered(x,y+23,w,6,s,fg);}
static void button(int x,int y,int w,const char*s,int primary){rounded(x,y,w,48,10,primary?MINT:LINE);if(!primary)rounded(x+1,y+1,w-2,46,9,0x1d2b3f);centered(x,y+31,w,7,s,primary?0x092921:INK);}
static void bar(int x,int y,int w,int h,uint64_t n,uint64_t total,uint32_t c){rounded(x,y,w,h,h/2,0x293950);int len=total?(int)((uint64_t)w*(n>total?total:n)/total):0;if(len>=h)rounded(x,y,len,h,h/2,c);else if(len)fill(x,y,len,h,c);}
static void nav(const DesktopState*d){
    fill(0,0,SX,CH,SIDEBAR);fill(SX-1,0,1,CH,LINE);
    rounded(27,30,55,55,15,0x18394a);thick(38,70,38,43,MINT);thick(38,43,69,70,MINT);thick(69,70,69,43,MINT);dot(38,43,4,MINT);dot(69,70,4,MINT);text(97,58,2,"NEXUS",INK);text(98,80,6,"Q U A N T U M   O S",CYAN);
    fill(26,113,228,1,LINE);text(28,158,6,"WORKSPACE",DIM);const char* labels[]={"Overview","Circuit lab","Job queue","System","Terminal","Files","Scientific Studio"};
    for(unsigned i=0;i<NX_DESKTOP_APPS;i++){int y=NAV_Y+(int)i*NAV_STEP;uint32_t c=i==d->view?MINT:DIM;if(i==d->view){rounded(14,y,252,55,12,0x20384a);rounded(14,y+10,4,35,2,MINT);}icon(30,y+14,i,c);text(73,y+34,i==6?0:1,labels[i],i==d->view?INK:MUTED);char b[2]={(char)('1'+i),0};right(246,y+33,6,b,DIM);}
    rounded(20,665,240,214,15,0x152638);text(36,691,6,"EXECUTION PROFILE",CYAN);dot(42,720,5,MINT);text(57,727,7,"Native CPU",INK);text(36,760,0,"Ideal circuit model",MUTED);text(36,788,6,"No physical QPU attached",DIM);fill(36,805,208,1,LINE);text(36,828,6,"SPARSE RUST PILOT",DIM);text(36,852,0,d->sparse_verified?"64-wire probe passed":"Not verified",d->sparse_verified?MINT:GOLD);
    fill(26,931,228,1,LINE);text(28,966,6,"NEXUS-KERNEL  /  0.2",MUTED);text(28,994,6,"Developer preview",DIM);text(28,1025,6,"VM guest  |  x86-64",DIM);
}
static void metric(int x,int y,int w,const char* label,const char* val,const char* note,uint32_t c){panel(x,y,w,142);fill(x+18,y+21,4,24,c);text(x+34,y+40,0,label,MUTED);text(x+23,y+94,3,val,INK);text(x+23,y+121,6,note,c);}
static void top(const DesktopState*d){
    text(MAIN,44,6,"NEXUS  /  CONTROL CENTER",CYAN);badge(1614,20,266,d->paused?"SCHEDULER PAUSED":"NATIVE RUNTIME ONLINE",d->paused?GOLD:MINT,d->paused?0x423629:0x173b38);
    const char* title[]={"Quantum mission control","Circuit lab","Execution queue","System capabilities","Runtime terminal","File manager","Scientific Studio"};
    const char* subtitle[]={"Inspect native execution, model measurements and checkpoint state.","Inspect compiled gates and measured output of each native job.","Monitor bounded ring-3 jobs and actual scheduler activity.","Inspect verified guest isolation, runtime limits and device availability.","Live kernel state and bounded native file/program commands.","Persistent native files on the dedicated Rust filesystem.","Choose a bounded scientific route and inspect its verified operation receipt."};
    text(MAIN,108,3,title[d->view],INK);text(MAIN,148,1,subtitle[d->view],MUTED);button(1578,88,142,d->paused?"Resume":"Pause",0);button(1734,88,146,"Run again",1);
}
static void gatebox(int x,int y,const char*s,uint32_t c){rounded(x-22,y-22,44,44,8,c==VIOLET?0x40385e:0x204b55);centered(x-22,y+8,44,7,s,c);}
static void target(int x,int y){dot(x,y,18,0x204b55);fill(x-10,y-1,21,3,MINT);fill(x-1,y-10,3,21,MINT);}
static const char* opname(unsigned op){switch(op){case NX_H:return "H";case NX_T:return "T";case NX_X:return "X";case NX_Y:return "Y";case NX_Z:return "Z";case NX_S:return "S";case NX_TDG:return "T*";case NX_SDG:return "S*";default:return "?";}}
static int row_for(unsigned q,unsigned width){if(width==40){if(q==39)return 3;if(q<3)return (int)q;return -1;}return (int)q;}
static void draw_gate(const NxGate*g,int x,int ys,int spacing,unsigned width){int a=row_for(g->a,width);if(a<0)return;int ya=ys+a*spacing;if(g->op==NX_CX||g->op==NX_CZ||g->op==NX_CCX||g->op==NX_CCZ){int b=row_for(g->b,width),c=row_for(g->c,width);if(b<0)return;int yb=ys+b*spacing;int lo=ya<yb?ya:yb,hi=ya>yb?ya:yb;if(g->op==NX_CCX||g->op==NX_CCZ){if(c<0)return;int yc=ys+c*spacing;if(yc<lo)lo=yc;if(yc>hi)hi=yc;fill(x-1,lo,3,hi-lo+1,CYAN);dot(x,ya,6,MINT);dot(x,yb,6,MINT);if(g->op==NX_CCX)target(x,yc);else gatebox(x,yc,"Z",VIOLET);}else{fill(x-1,lo,3,hi-lo+1,CYAN);dot(x,ya,6,MINT);if(g->op==NX_CX)target(x,yb);else gatebox(x,yb,"Z",VIOLET);}}else gatebox(x,ya,opname(g->op),g->op==NX_T||g->op==NX_TDG?VIOLET:MINT);}
static void circuit(int x,int y,int w,int h,const NxJob*j,unsigned which){
    panel(x,y,w,h);text(x+24,y+42,2,"Compiled circuit",INK);text(x+24,y+72,0,"Actual gate trace  /  terminal Z readout",MUTED);badge(x+w-180,y+20,156,subnames[which],CYAN,0x20354d);
    int sx=x+92,ex=x+w-32,ys=y+139,spacing=57;unsigned rows=j->width==40?4:j->width;if(rows>4)rows=4;
    rounded(x+20,y+94,w-40,h-163,13,INSET);
    for(unsigned i=0;i<rows;i++){int yy=ys+(int)i*spacing;char label[6]={'q','[',(char)('0'+i),']',0,0};if(j->width==40&&i==3){label[2]='3';label[3]='9';label[4]=']';label[5]=0;}text(x+35,yy+6,4,label,DIM);fill(sx,yy,ex-sx,2,LINE);}
    int first=sx+65;for(unsigned n=0;n<j->ngates&&n<7;n++){if(j->width==40&&n==5)break;int xx=first+(int)n*103;draw_gate(&j->gates[n],xx,ys,spacing,j->width);char b[32];centered(xx-25,ys-39,50,6,number(n+1,b),DIM);}
    if(j->width==40){int xx=first+5*103;for(unsigned i=0;i<rows;i++)for(int n=0;n<3;n++)dot(xx+n*12,ys+(int)i*spacing,3,DIM);int last=first+6*103;if(j->ngates>5){draw_gate(&j->gates[j->ngates-1],last,ys,spacing,j->width);char b[32];centered(last-25,ys-39,50,6,number(j->ngates,b),DIM);}text(x+35,y+h-58,6,"Fanout view: q[3]...q[38] and intermediate CX gates folded, not omitted from execution.",DIM);}
    else text(x+35,y+h-58,6,"All compiled gates shown. Measurements are sampled from the exact terminal distribution.",DIM);
    char b[32];text(x+24,y+h-32,0,"Gates",MUTED);text(x+88,y+h-32,7,number(j->ngates,b),INK);text(x+180,y+h-32,0,"Width",MUTED);text(x+248,y+h-32,7,number(j->width,b),INK);right(x+w-24,y+h-32,0,"Native ring-3 job",MINT);
}
static char *bits_label(const NxJob*j,unsigned i,char out[48]){if(j->width==40){const char*s=i?"|1...1>":"|0...0>";unsigned k=0;while(s[k]){out[k]=s[k];k++;}out[k]=0;return out;}unsigned k=0;out[k++]='|';unsigned n=j->width>32?32:j->width;for(unsigned b=0;b<n;b++)out[k++]=(char)('0'+((i>>(n-1-b))&1));out[k++]='>';out[k]=0;return out;}
static unsigned ideal_permil(const NxJob*j,unsigned i){int64_t a=j->probs[i].a,b=j->probs[i].b;if(j->exp>50||a>INT64_C(1000000000)||a<INT64_C(-1000000000)||b>INT64_C(1000000000)||b<INT64_C(-1000000000))return 0;int64_t v=a*INT64_C(1000000)+b*INT64_C(1414214);if(v<=0)return 0;uint64_t den=(UINT64_C(1)<<j->exp)*1000,r=((uint64_t)v+den/2)/den;return r>1000?1000:(unsigned)r;}
static void outcomes(int x,int y,int w,int h,const NxJob*j){
    panel(x,y,w,h);text(x+24,y+42,2,"Measurement distribution",INK);text(x+24,y+72,0,"Observed shots vs exact ideal model",MUTED);
    fill(x+24,y+95,16,5,MINT);text(x+49,y+102,6,"Observed",MUTED);fill(x+158,y+92,2,13,VIOLET);text(x+172,y+102,6,"Ideal share",MUTED);
    unsigned n=j->outcomes;if(!n)n=j->width<=3?1u<<j->width:2;if(n>8)n=8;int row=n>4?29:n>2?54:101;int ys=y+145;uint64_t sum=j->done;char label[48],b[32],p[32],ideal[32];
    for(unsigned i=0;i<n;i++){int yy=ys+(int)i*row;uint64_t nobs=j->counts[i];unsigned targetp=ideal_permil(j,i);text(x+24,yy,4,bits_label(j,i,label),INK);right(x+w-128,yy,6,number(nobs,b),MUTED);right(x+w-24,yy,0,percent(nobs,sum,p),MINT);int linew=w-360;int bx=x+116;int by=n>4?yy-9:yy+12;bar(bx,by,linew,8,nobs,sum,MINT);int marker=bx+(int)((uint64_t)linew*targetp/1000);fill(marker,by-3,2,14,VIOLET);if(n<=2){right(x+w-90,yy+49,6,"Ideal",DIM);right(x+w-24,yy+49,6,percent(targetp,1000,ideal),VIOLET);}}
    fill(x+24,y+h-65,w-48,1,LINE);text(x+24,y+h-35,0,"Shots",MUTED);text(x+88,y+h-35,7,number(sum,b),INK);right(x+w-24,y+h-35,6,"Ideal model, no hardware noise",GOLD);
}
static void job_rows(int x,int y,int w,int h,const DesktopState*d,int large){
    panel(x,y,w,h);text(x+24,y+39,2,"Execution queue",INK);right(x+w-24,y+38,0,"Independent isolated processes",MUTED);int row=large?88:43;int ys=y+(large?105:94);int textshift=large?10:4;char b[32];
    text(x+30,ys-26,6,"PROGRAM",DIM);text(x+395,ys-26,6,"WIDTH",DIM);text(x+525,ys-26,6,"PROGRESS",DIM);text(x+w-400,ys-26,6,"SHOTS",DIM);text(x+w-141,ys-26,6,"STATUS",DIM);
    for(unsigned i=0;i<3;i++){const NxJob*j=d->jobs[i];int yy=ys+(int)i*row;if(i)fill(x+24,yy-20,w-48,1,LINE);dot(x+35,yy+1,5,statuscolor(j));text(x+55,yy+textshift,7,names[i],INK);text(x+395,yy+textshift,0,number(j->width,b),MUTED);bar(x+525,yy-7,w-990,12,j->done,j->target,statuscolor(j));text(x+w-400,yy+textshift,0,number(j->done,b),INK);badge(x+w-160,yy-20,136,status(j),statuscolor(j),j->status==3?0x47303b:0x203b42);if(large){text(x+55,yy+36,6,subnames[i],DIM);text(x+525,yy+35,6,"Bounded batch scheduling / independent preparations",DIM);}}
}
static void overview(const DesktopState*d){const NxJob*j=d->jobs[0];char b[32],c[32],e[32];int w=374;metric(MAIN,188,w,"Independent stream slots",number(j->done*j->width,b),"Preparations x 40 wires",MINT);metric(MAIN+w+GAP,188,w,"Coherent template width",number(j->width,c),"GHZ model  /  not 10M simultaneous",VIOLET);metric(MAIN+2*(w+GAP),188,w,"Native jobs complete",number(d->completed,e),"Three isolated user processes",CYAN);metric(MAIN+3*(w+GAP),188,380,"Checkpoint",d->storage_ok?(d->checkpoint_seq?"Saved":"Ready"):"Offline",d->restored?"Previous journal recovered":d->storage_ok?"ATA dual-slot journal":"Journal unavailable",d->storage_ok?MINT:GOLD);
    circuit(MAIN,350,968,402,j,0);outcomes(MAIN+988,350,574,402,j);job_rows(MAIN,772,1562,227,d,0);
}
static void tabs(const DesktopState*d){for(unsigned i=0;i<3;i++){int x=MAIN+(int)i*310;rounded(x,190,294,52,10,i==d->selected_job?0x22433f:0x1c2a3e);text(x+18,222,7,names[i],i==d->selected_job?MINT:MUTED);char b[2]={(char)('A'+i),0};right(x+276,222,6,b,DIM);}}
static void lab(const DesktopState*d){unsigned idx=d->selected_job<3?d->selected_job:0;const NxJob*j=d->jobs[idx];tabs(d);circuit(MAIN,260,968,435,j,idx);outcomes(MAIN+988,260,574,435,j);panel(MAIN,715,1562,284);text(MAIN+24,757,2,"Source / native intermediate representation",INK);badge(RIGHT-170,735,146,"READ ONLY",CYAN,0x20354d);rounded(MAIN+24,776,1514,174,11,INSET);
    const char* lines0[]={"quantum fn biased_ghz() {","  template = qubits[40](); H(template[0]); T(template[0]); H(template[0]);","  for i in 1..40 { CX(template[0], template[i]); }","  ensemble = repeat_independent(template, copies = 250_000); execute_stream(ensemble);","}"};const char* lines1[]={"quantum fn bell_pair() -> bits[2] {","  q = qubits[2]();","  H(q[0]); CX(q[0], q[1]);","  return measure(q);","}"};const char* lines2[]={"quantum fn phase_probe() -> bits[3] {","  q = qubits[3](); H(q[0]); T(q[0]); H(q[0]);","  H(q[1]); CX(q[1], q[2]); CCX(q[0], q[1], q[2]);","  return measure(q);","}"};
    const char**lines=idx==0?lines0:idx==1?lines1:lines2;for(int i=0;i<5;i++){char b[2]={(char)('1'+i),0};text(MAIN+43,808+i*30,4,b,DIM);text(MAIN+83,808+i*30,4,lines[i],i==0||i==4?MINT:INK);}text(MAIN+24,980,6,"Compiled preset program. Guest editing and general program loading are not implemented.",MUTED);
}
static void scheduler(const DesktopState*d){char b[32],c[32],e[32];metric(MAIN,188,506,"Context switches",number(d->switches,b),"Actual CR3 changes",CYAN);metric(MAIN+526,188,506,"Timer ticks",number(d->ticks,c),"PIT clock / 100 Hz",MINT);metric(MAIN+1052,188,510,"Completed jobs",number(d->completed,e),"Three isolated user tasks",VIOLET);job_rows(MAIN,350,1562,390,d,1);panel(MAIN,760,1562,239);text(MAIN+24,804,2,"Execution pipeline",INK);const char* title[]={"Compile preset","Isolated user task","Validate output","Write journal"};const char* note[]={"Native gate ABI","Ring 3 / separate CR3","Counts + canary checks","GHZ stream checkpoint"};for(int i=0;i<4;i++){int x=MAIN+24+i*388;rounded(x,829,350,125,14,INSET);dot(x+30,861,8,i==3?VIOLET:MINT);text(x+52,870,7,title[i],INK);text(x+24,920,0,note[i],MUTED);if(i<3){thick(x+354,893,x+383,893,CYAN);thick(x+373,883,x+383,893,CYAN);thick(x+383,893,x+373,903,CYAN);}}}
static void system_card(int x,int y,int w,int h,const char*heading,const char* const*keys,const char* const*vals,const unsigned*good,unsigned n){panel(x,y,w,h);text(x+24,y+45,2,heading,INK);for(unsigned i=0;i<n;i++){int yy=y+96+(int)i*62;if(i)fill(x+24,yy-35,w-48,1,LINE);text(x+24,yy,0,keys[i],MUTED);right(x+w-24,yy,7,vals[i],good[i]?MINT:GOLD);}}
static void system_view(const DesktopState*d){char width[32],height[32],faults[32],seq[32];const char*k1[]={"Privilege boundary","Address spaces","NX data execution","Fault probes blocked","Timer"};const char*v1[]={"Ring 3","Separate CR3",d->nx_enabled?"Enabled":"Unsupported",number(d->faults,faults),"PIT 100 Hz"};unsigned g1[]={1,1,d->nx_enabled,d->faults==2,1};const char*k2[]={"Kernel runtime","Rust sparse pilot","Sparse intermediate support","Physical GPU / QPU","Native CPython"};const char*v2[]={"Native x86-64",d->sparse_verified?"64-wire probe passed":"Not verified","Up to 32 amplitudes","Not attached","Not ported"};unsigned g2[]={1,d->sparse_verified,1,0,0};const char*k3[]={"Framebuffer width","Framebuffer height","Input","Storage","Journal sequence"};const char*v3[]={number(screen.width,width),number(screen.height,height),d->mouse_present?"Keyboard + mouse":"Keyboard",d->storage_ok?"Dedicated ATA journal":"Unavailable",number(d->checkpoint_seq,seq)};unsigned g3[]={1,1,d->mouse_present,d->storage_ok,d->storage_ok};const char*k4[]={"Simulation semantics","Concurrent coherent width","Independent stream","Scientific acceleration","Hardware fault tolerance"};const char*v4[]={"Ideal terminal model","40-wire template","250,000 x 40 slots","Exact native factor + host tools","Not demonstrated"};unsigned g4[]={1,1,1,0,0};system_card(MAIN,188,770,386,"Isolation & kernel",k1,v1,g1,5);system_card(MAIN+790,188,772,386,"Execution capabilities",k2,v2,g2,5);system_card(MAIN,594,770,405,"Display & persistence",k3,v3,g3,5);system_card(MAIN+790,594,772,405,"Model boundaries",k4,v4,g4,5);text(MAIN+814,978,6,"250,000 independent preparations, not a 10M-wire quantum state.",DIM);}
static void console_view(const DesktopState*d,int x,int y,int w,int h,int window){panel(x,y,w,h);rounded(x+1,y+1,w-2,58,17,0x22334b);dot(x+25,y+29,6,MINT);text(x+45,y+38,7,"Native status console",INK);if(window)button(x+w-74,y+5,57,"X",0);int yy=y+104;const char* logs[]={"[kernel] UEFI boot services exited; native address space active", "[security] Ring-3 isolated processes and fault-return probes", d->sparse_verified?"[runtime] Rust sparse ring-3 oracle probe: PASS":"[runtime] Rust sparse probe not verified",d->storage_ok?"[storage] dedicated dual-slot ATA journal available":"[storage] no validated dedicated disk","[device] physical GPU and QPU not attached"};for(unsigned i=0;i<5;i++)text(x+26,yy+(int)i*38,4,logs[i],i<3?MINT:MUTED);char b[32];text(x+26,yy+213,0,"Timer ticks",DIM);text(x+170,yy+213,7,number(d->ticks,b),INK);text(x+26,yy+253,0,"Context switches",DIM);text(x+207,yy+253,7,number(d->switches,b),INK);text(x+26,yy+308,0,"1-6 workspace  |  P pause  |  R rerun  |  S save  |  L recover  |  T console",MUTED);if(h>550){
        rounded(x+24,y+457,w-48,86,12,INSET);text(x+42,y+483,6,d->edit_mode?"EDIT FILE  /  ENTER SAVES  /  ESC CANCELS  /  ARROWS MOVE":d->command_mode?"COMMAND INPUT  /  ENTER EXECUTES  /  ESC CANCELS":"PRESS ENTER FOR COMMAND INPUT",CYAN);
        const char*input=d->term_input;unsigned len=0;while(input[len])len++;unsigned start=d->edit_mode?(d->edit_cursor>76?d->edit_cursor-76:0):(len>92?len-92:0);char visible[93];unsigned vn=0;for(;vn<92&&start+vn<len;vn++)visible[vn]=input[start+vn];visible[vn]=0;text(x+42,y+518,4,">",MINT);text(x+64,y+518,4,visible,INK);if(d->edit_mode&&d->edit_cursor>=start&&d->edit_cursor-start<=vn){char prefix[93];unsigned k=d->edit_cursor-start;for(unsigned j=0;j<k;j++)prefix[j]=visible[j];prefix[k]=0;fill(x+64+textwidth(4,prefix),y+495,2,28,MINT);}
        text(x+26,y+580,0,d->term_reply,MUTED);fill(x+24,y+604,w-48,1,LINE);
        text(x+26,y+642,7,"Last native file program",INK);text(x+26,y+682,0,d->app_state==2?"Complete":d->app_state==3?"Refused":d->app_state==1?"Running":"No program loaded",d->app_state==2?MINT:VIOLET);
        text(x+250,y+682,0,"Gates",DIM);text(x+312,y+682,7,number(d->app_original_gates,b),INK);text(x+380,y+682,0,"->",CYAN);text(x+412,y+682,7,number(d->app_gates,b),MINT);text(x+516,y+682,0,"Shots",DIM);text(x+578,y+682,7,number(d->app_shots,b),INK);
        text(x+26,y+727,0,"Optimization comparison runs",DIM);text(x+303,y+727,7,number(d->opt_trials,b),INK);text(x+420,y+727,0,"Checkpoint reuses",DIM);text(x+610,y+727,7,number(d->opt_reused,b),MINT);
        if(d->structured_state){text(x+26,y+767,6,d->structured_state==2?"Exact structured event (independent)":"Structured simulation refused",d->structured_state==2?MINT:GOLD);text(x+338,y+767,4,d->structured_preview,INK);}else if(d->classical_state){text(x+26,y+767,6,d->classical_state==2?"Exact kernel classical result":"Classical source refused",d->classical_state==2?MINT:GOLD);char cp[88];unsigned n=0;while(n<84&&d->classical_preview[n]){cp[n]=d->classical_preview[n];n++;}if(d->classical_preview[n]){cp[n++]='.';cp[n++]='.';cp[n++]='.';}cp[n]=0;text(x+300,y+767,4,cp,INK);}else text(x+26,y+775,6,"Commands are a bounded service interface, not a POSIX shell or arbitrary executable loader.",GOLD);
    }}
static void files_view(const DesktopState*d){
    panel(MAIN,188,590,811);text(MAIN+24,233,2,"Persistent files",INK);text(MAIN+24,265,0,d->fs_ready?"Rust dual-bank flat filesystem":"Filesystem unavailable",d->fs_ready?MINT:GOLD);
    for(unsigned n=0;n<d->file_count&&n<8;n++){int y=298+(int)n*66;if(n==d->file_selected)rounded(MAIN+20,y,550,55,10,0x20384a);icon(MAIN+36,y+14,5,n==d->file_selected?MINT:DIM);text(MAIN+77,y+35,1,d->file_names[n],INK);}
    if(!d->file_count)text(MAIN+24,345,0,"No user files yet. Open Terminal to create one.",MUTED);
    text(MAIN+24,930,6,"31-byte name / 960-byte payload limit",DIM);text(MAIN+24,961,6,"7 user files + reserved optimizer checkpoint",DIM);
    int x=MAIN+610;panel(x,188,952,423);text(x+24,233,2,"Selected file",INK);text(x+24,273,1,d->file_count?d->file_names[d->file_selected]:"No selection",CYAN);char b[32];text(x+24,308,0,"Bytes",DIM);text(x+92,308,7,number(d->file_len,b),INK);rounded(x+24,332,904,185,12,INSET);
    // Fixed-width safe excerpt from actual content; nonprintable bytes sanitized.
    unsigned preview_len=0;while(d->file_preview[preview_len]&&preview_len<127)preview_len++;for(unsigned i=0;i<2;i++){char fragment[65];unsigned j=0;for(;j<64&&i*64+j<preview_len;j++)fragment[j]=d->file_preview[i*64+j];fragment[j]=0;if(i==0||j)text(x+43,370+(int)i*40,4,fragment,INK);}
    text(x+24,554,0,"Selected file actions",MUTED);if(d->file_count){button(1490,527,160,"Edit text",0);button(1670,527,180,"Run program",1);}text(x+24,586,6,"Printable single-line editor and native file execution; all changes persist.",DIM);
    panel(x,631,952,368);text(x+24,676,2,"Verified service results",INK);text(x+24,719,0,"Last file program",MUTED);right(x+928,719,7,d->app_state==2?"Ring 3 complete":d->app_state==3?"Refused":"Not executed",d->app_state==2?MINT:GOLD);text(x+24,760,0,"Original / selected gate count",MUTED);text(x+405,760,7,number(d->app_original_gates,b),INK);text(x+470,760,0,"->",CYAN);text(x+515,760,7,number(d->app_gates,b),MINT);text(x+24,800,0,"Exact comparison runs / checkpoint reuses",MUTED);text(x+550,800,7,number(d->opt_trials,b),INK);text(x+608,800,7,number(d->opt_reused,b),MINT);fill(x+24,824,904,1,LINE);text(x+24,866,7,"Rust QEC terminal-memory probe",INK);text(x+24,906,0,"Exact failure numerator / denominator",MUTED);text(x+500,906,7,number(d->qec_failure,b),MINT);text(x+665,906,0,"/",DIM);text(x+695,906,7,number(d->qec_denominator,b),MINT);text(x+24,949,0,"Dense / span candidate state visits",MUTED);text(x+500,949,7,number(d->qec_dense_visits,b),INK);text(x+665,949,0,"->",DIM);text(x+695,949,7,number(d->qec_fast_visits,b),MINT);text(x+24,978,6,"Dense default retained; span work comparison only. No hardware claim.",GOLD);
}
static void nx_viewport(unsigned sw,unsigned sh,unsigned *x,unsigned *y,unsigned *w,unsigned *h){if(!sw||!sh){*x=*y=*w=*h=0;return;}if((uint64_t)sw*CH<=(uint64_t)sh*CW){*w=sw;*h=(unsigned)((uint64_t)sw*CH/CW);}else{*h=sh;*w=(unsigned)((uint64_t)sh*CW/CH);}*x=(sw-*w)/2;*y=(sh-*h)/2;}
static int nx_pointer(unsigned sx,unsigned sy,unsigned *x,unsigned *y){unsigned vx,vy,vw,vh;nx_viewport(screen.width,screen.height,&vx,&vy,&vw,&vh);if(!vw||!vh||sx<vx||sy<vy||sx-vx>=vw||sy-vy>=vh)return 0;*x=(unsigned)((uint64_t)(sx-vx)*CW/vw);*y=(unsigned)((uint64_t)(sy-vy)*CH/vh);return 1;}
static uint32_t mixrgb(uint32_t a,uint32_t b,unsigned f){unsigned r=(((a>>16)&255)*(256-f)+((b>>16)&255)*f+128)>>8,g=(((a>>8)&255)*(256-f)+((b>>8)&255)*f+128)>>8,bl=((a&255)*(256-f)+(b&255)*f+128)>>8;return(r<<16)|(g<<8)|bl;}
static uint32_t sample_canvas(uint64_t fx,uint64_t fy){unsigned x=(unsigned)(fx>>16),y=(unsigned)(fy>>16),dx=(unsigned)(fx>>8)&255,dy=(unsigned)(fy>>8)&255;unsigned x1=x+1<CW?x+1:x,y1=y+1<CH?y+1:y;return mixrgb(mixrgb(canvas[y*CW+x],canvas[y*CW+x1],dx),mixrgb(canvas[y1*CW+x],canvas[y1*CW+x1],dx),dy);}
#include "desktop_scientific.c"
static void render_workspace(const DesktopState*d){for(unsigned y=0;y<CH;y++)fill(0,(int)y,CW,1,BG+((y/400)<<16)+((y/280)<<8)+(y/220));nav(d);top(d);if(d->view==0)overview(d);else if(d->view==1)lab(d);else if(d->view==2)scheduler(d);else if(d->view==3)system_view(d);else if(d->view==5)files_view(d);else if(d->view==6)scientific_draw(d,sci_workspace());else console_view(d,MAIN,188,1562,811,0);
    fill(SX,1018,CW-SX,62,0x111d2e);fill(SX,1018,CW-SX,1,LINE);dot(MAIN+6,1049,5,d->paused?GOLD:MINT);text(MAIN+20,1055,0,d->paused?"Paused":"Runtime online",d->paused?GOLD:MINT);text(MAIN+245,1055,6,"Ideal model  |  1-7 workspace  |  A-C circuit",MUTED);button(1400,1025,145,"Checkpoint",0);button(1558,1025,145,"Recover",0);button(1716,1025,164,"Console",0);
    if(d->overlay){for(unsigned yy=0;yy<CH;yy++)for(unsigned xx=0;xx<CW;xx++)blend((int)xx,(int)yy,0x050a11,105);console_view(d,490,250,1040,480,1);}
}
#include "desktop_shell.c"
static void nx_draw(const DesktopState*d){canvas=desktop_pixels;if(d->shell_enabled)render_shell(d);else render_workspace(d);
    unsigned mx,my;if(d->mouse_present&&nx_pointer(d->mouse_x,d->mouse_y,&mx,&my)){int x=(int)mx,y=(int)my;for(int i=0;i<21;i++)for(int k=0;k<=i/2;k++)pixel(x+k,y+i,k==0||k==i/2||i==20?0x08101b:0xf3f7ff);}
    if(!screen.base)return;volatile uint32_t*targetp=(volatile uint32_t*)(uintptr_t)screen.base;unsigned vx,vy,vw,vh;nx_viewport(screen.width,screen.height,&vx,&vy,&vw,&vh);if(!vw||!vh)return;
    if(screen.width==CW&&screen.height==CH&&screen.format==1){for(unsigned y=0;y<CH;y++)for(unsigned x=0;x<CW;x++)targetp[(uint64_t)y*screen.stride+x]=canvas[y*CW+x];}
    else{uint64_t sx=((uint64_t)CW<<16)/vw,sy=((uint64_t)CH<<16)/vh;for(unsigned y=0;y<screen.height;y++)for(unsigned x=0;x<screen.width;x++){uint32_t v=BG;if(x>=vx&&x-vx<vw&&y>=vy&&y-vy<vh)v=sample_canvas((x-vx)*sx,(y-vy)*sy);targetp[(uint64_t)y*screen.stride+x]=color(v);}}
}
