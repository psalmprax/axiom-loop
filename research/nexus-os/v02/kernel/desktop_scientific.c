/* Native responsive Scientific Studio. The drawing and hit-test layout share
 * the same rectangles, in logical canvas coordinates. No simulated results:
 * guest actions supply status and receipts via DesktopState. */
typedef struct {int x,y,w,h;} SciRect;
typedef struct {SciRect bounds,nav[6],body,run,guide,back;int compact;} SciLayout;
static const char* sci_names[6]={"Geometry","Parameterized","Structured","QEC verifier","Discovery","Recursive search"};
static const char* sci_kind[6]={"EXACT MATRIX","EXACT INTEGER","VERIFIED STREAM","TERMINAL MEMORY","HOST REQUIRED","HOST REQUIRED"};
static const char* sci_descriptions[6]={
    "Exact integer matrix arithmetic; bounded native guest service.",
    "Bounded exact integer parameter evaluation; not arbitrary functions.",
    "Structured terminal computation within the admitted native grammar.",
    "Exact idealized terminal-memory check; no physical noise guarantee.",
    "Cross-repository scientific discovery requires the verified host adapter.",
    "Incremental scientific optimization requires the host campaign adapter."
};
static const char* sci_limits[6]={
    "Finite matrix controls | exact arithmetic","Finite integer controls | declared parameters",
    "Independent preparation model | bounded scope","Model certificate | native exact control",
    "No host transport in the guest; no result fabricated","No live external worker attached"
};
static const uint32_t sci_accent[6]={MINT,CYAN,VIOLET,MINT,GOLD,GOLD};
static int sci_inside(SciRect r,int x,int y){return r.w>0&&r.h>0&&x>=r.x&&y>=r.y&&x-r.x<r.w&&y-r.y<r.h;}
static SciRect sci_client(const NxWindow*w){return(SciRect){w->x+8,w->y+54,w->w-16,w->h-62};}
static SciRect sci_workspace(void){return(SciRect){(int)SX,166,(int)(CW-SX),852};}
static SciLayout sci_layout(SciRect b){
    SciLayout l={0};l.bounds=b;l.compact=b.w<1150||b.h<680;
    int pad=l.compact?16:24,top=b.y+(l.compact?76:94);
    int left=l.compact?244:320,footer=l.compact?60:76;
    int row=(b.h-(top-b.y)-footer-12)/6; if(row>72)row=72;if(row<44)row=44;
    for(unsigned i=0;i<6;i++)l.nav[i]=(SciRect){b.x+pad,top+(int)i*row,left,row-7};
    l.body=(SciRect){b.x+pad+left+pad,top,b.w-left-3*pad,b.y+b.h-footer-top-10};
    int by=b.y+b.h-footer+6,bh=48;
    l.run=(SciRect){l.body.x+l.body.w-166,by,166,bh};
    l.guide=(SciRect){l.body.x+l.body.w-166-114-10,by,114,bh};
    l.back=(SciRect){l.body.x,by,108,bh};
    return l;
}
static unsigned scientific_action_rect(SciRect bounds,unsigned x,unsigned y){
    SciLayout l=sci_layout(bounds);if(!sci_inside(bounds,(int)x,(int)y))return 0;
    for(unsigned i=0;i<6;i++)if(sci_inside(l.nav[i],(int)x,(int)y))return NX_SCI_SELECT_0+i;
    if(sci_inside(l.run,(int)x,(int)y))return NX_SCI_RUN;
    if(sci_inside(l.guide,(int)x,(int)y))return NX_SCI_HELP;
    if(sci_inside(l.back,(int)x,(int)y))return NX_SCI_BACK;
    return 0;
}
static unsigned scientific_client_action(const NxWindow*w,unsigned x,unsigned y){return scientific_action_rect(sci_client(w),x,y);}
static unsigned scientific_workspace_action(unsigned x,unsigned y){return scientific_action_rect(sci_workspace(),x,y);}
static void sci_fit(int x,int y,int w,unsigned font,const char* s,uint32_t color){
    /* All service text is copied at bounded length, then width-clipped with
       explicit ellipsis. Never walks untrusted data beyond the stated cap. */
    char v[161];unsigned n=0;if(w<=0)return;
    for(;n<157&&s[n];n++){unsigned c=(unsigned char)s[n];v[n]=(char)(c>=32&&c<=126?c:'?');}v[n]=0;
    if(textwidth(font,v)>w){while(n&&textwidth(font,v)+textwidth(font,"...")>w)v[--n]=0;
        if(textwidth(font,"...")<=w){v[n++]='.';v[n++]='.';v[n++]='.';v[n]=0;}}
    text(x,y,font,v,color);
}
static void sci_wrap(int x,int y,int w,unsigned f,const char*s,unsigned max_lines,int spacing,uint32_t color){
    unsigned at=0;for(unsigned line_idx=0;line_idx<max_lines&&at<157&&s[at];line_idx++){
        char part[161];unsigned n=0,last_space=0;
        while(at+n<157&&s[at+n]&&n<157){unsigned c=(unsigned char)s[at+n];part[n]=(char)(c>=32&&c<=126?c:'?');part[n+1]=0;
            if(textwidth(f,part)>w)break;
            if(part[n]==' ')last_space=n+1;n++;}
        if(!n){at++;continue;}if(at+n<157&&s[at+n]&&last_space&&line_idx+1<max_lines)n=last_space;
        part[n]=0;if(line_idx+1==max_lines&&at+n<157&&s[at+n])sci_fit(x,y,w,f,s+at,color);else text(x,y,f,part,color);
        at+=n;while(at<157&&s[at]==' ')at++;y+=spacing;
    }
}
static const char*sci_status(unsigned s){return s==1?"NATIVE PASS":s==2?"REFUSED":s==3?"HOST REQUIRED":s==4?"RUNNING":"NOT RUN";}
static uint32_t sci_status_color(unsigned s){return s==1?MINT:s==2?ERROR:s==3?GOLD:s==4?VIOLET:DIM;}
static void sci_mini_metric(SciRect r,const char*label,const char*value,uint32_t accent,int compact){
    rounded(r.x,r.y,r.w,r.h,11,0x101b2c);fill(r.x+1,r.y+10,3,r.h-20,accent);
    sci_fit(r.x+12,r.y+20,r.w-24,6,label,DIM);
    sci_fit(r.x+12,r.y+(compact?44:51),r.w-24,compact?7:2,value,INK);
}
static void scientific_draw(const DesktopState*d,SciRect bounds){
    SciLayout l=sci_layout(bounds);unsigned s=d->scientific_selection<6?d->scientific_selection:0;
    unsigned valid=d->scientific_selection<6&&d->scientific_result_selection==s&&d->scientific_status<=4;
    unsigned status=valid?d->scientific_status:0;
    int tiny=l.compact,p=tiny?16:24;uint32_t a=sci_accent[s];char num[32],count[32],title[65],detail[161];
    /* Save actual clip so the app draws inside its own content only. */
    int prev_x=clip_x,prev_y=clip_y,prev_r=clip_r,prev_b=clip_b;
    clip_x=bounds.x;clip_y=bounds.y;clip_r=bounds.x+bounds.w;clip_b=bounds.y+bounds.h;
    fill(bounds.x,bounds.y,bounds.w,bounds.h,0x101c2c);
    fill(bounds.x,bounds.y,bounds.w,tiny?62:80,0x152536);
    fill(bounds.x,bounds.y+(tiny?61:79),bounds.w,1,0x345067);
    sci_fit(bounds.x+p,bounds.y+(tiny?30:37),bounds.w-2*p-190,tiny?7:2,"Scientific Studio",INK);
    sci_fit(bounds.x+p,bounds.y+(tiny?50:62),bounds.w-2*p-180,6,"Select a backend, run a bounded operation, inspect the receipt",MUTED);
    if(bounds.w>=844){int x=bounds.x+bounds.w-(tiny?175:205);rounded(x,bounds.y+13,tiny?156:180,30,9,0x173b38);
        centered(x,bounds.y+34,tiny?156:180,6,"NATIVE / HOST",MINT);}
    for(unsigned i=0;i<6;i++){
        SciRect r=l.nav[i];int active=i==s;
        rounded(r.x,r.y,r.w,r.h,11,active?0x28455a:0x1b2b40);
        if(active)fill(r.x+1,r.y+9,4,r.h-18,sci_accent[i]);
        dot(r.x+20,r.y+r.h/2,5,sci_accent[i]);
        sci_fit(r.x+34,r.y+20,r.w-46,tiny?0:7,sci_names[i],active?INK:MUTED);
        sci_fit(r.x+34,r.y+(tiny?39:45),r.w-46,6,sci_kind[i],active?sci_accent[i]:DIM);
    }
    SciRect body=l.body;panel(body.x,body.y,body.w,body.h);
    int x=body.x+p,y=body.y+p,inner=body.w-2*p;
    sci_fit(x,y+21,inner-(tiny?0:170),tiny?7:2,sci_names[s],INK);
    if(!tiny)badge(body.x+body.w-166,y-1,145,sci_status(status),sci_status_color(status),0x1b3044);
    else sci_fit(x,y+43,inner,6,sci_status(status),sci_status_color(status));
    int desc_y=y+(tiny?65:55);
    if(d->scientific_view_mode==2){
        sci_fit(x,desc_y,inner,7,"How this workspace works",MINT);
        sci_wrap(x,desc_y+32,inner,0,"Choose a route on the left. Run check executes only an admitted guest operation. Host-required routes refuse inside the guest.",4,24,MUTED);
        sci_fit(x,desc_y+142,inner,6,"Keyboard: [ ] select route  |  Enter run  |  F1 guide  |  Esc back",DIM);
        sci_wrap(x,desc_y+171,inner,0,"Exact receipts and model scopes are distinct from physical quantum hardware or external cluster execution.",3,24,MUTED);
    }else{
        sci_wrap(x,desc_y,inner,0,sci_descriptions[s],2,24,MUTED);
        int rowy=desc_y+(tiny?60:65),mh=tiny?56:64,mw=(inner-10)/2;
        sci_mini_metric((SciRect){x,rowy,mw,mh},"Route",sci_kind[s],a,tiny);
        sci_mini_metric((SciRect){x+mw+10,rowy,inner-mw-10,mh},"Checks requested",number(d->scientific_run_count,count),CYAN,tiny);
        int ry=rowy+mh+17;
        sci_fit(x,ry+18,inner,7,"Operation receipt",INK);
        int box_y=ry+29,box_h=body.y+body.h-box_y-p;
        if(box_h>0){
            rounded(x,box_y,inner,box_h,10,INSET);
            int tx=x+13,tw=inner-26;
            if(status){
                unsigned i;for(i=0;i<64&&d->scientific_title[i];i++)title[i]=d->scientific_title[i];title[i]=0;
                for(i=0;i<160&&d->scientific_detail[i];i++)detail[i]=d->scientific_detail[i];detail[i]=0;
                sci_fit(tx,box_y+25,tw,7,title[0]?title:sci_status(status),sci_status_color(status));
                sci_wrap(tx,box_y+50,tw,6,detail,box_h>=110?3:2,20,MUTED);
                if(s==3&&status==1&&d->qec_verified&&box_h>=135){
                    sci_fit(tx,box_y+111,tw,6,"Terminal-memory failure numerator (exact)",DIM);
                    sci_fit(tx,box_y+131,tw,0,number(d->qec_failure,num),MINT);
                }
            }else{
                sci_fit(tx,box_y+25,tw,7,s>=4?"Host adapter boundary":"Awaiting explicit run",s>=4?GOLD:INK);
                sci_wrap(tx,box_y+50,tw,6,sci_limits[s],2,20,DIM);
            }
        }
    }
    button(l.back.x,l.back.y,l.back.w,"Back",0);
    button(l.guide.x,l.guide.y,l.guide.w,"Guide",0);
    button(l.run.x,l.run.y,l.run.w,s>=4?"Check route":"Run check",1);
    clip_x=prev_x;clip_y=prev_y;clip_r=prev_r;clip_b=prev_b;
}
