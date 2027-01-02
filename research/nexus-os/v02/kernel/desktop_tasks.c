/* Native responsive Task Manager: active queue snapshot belongs to runtime,
 * selection binds immutable job ID, not recycled slot position. */
typedef struct {SciRect bounds,preset[3],slot[2],body,pause,cancel,result,mount,files;int compact;} TaskLayout;
static TaskLayout tasks_layout(SciRect b){
    TaskLayout l={0};l.bounds=b;l.compact=b.w<1150||b.h<680;
    int pad=l.compact?14:22,x=b.x+pad,w=b.w-2*pad,top=b.y+72,footer=b.y+b.h-55;
    int pw=(w-20)/3,ph=l.compact?82:104;
    for(unsigned i=0;i<3;i++)l.preset[i]=(SciRect){x+(int)i*(pw+10),top,i==2?w-2*(pw+10):pw,ph};
    int sy=top+ph+42,left=(w*51)/100,h=footer-sy-13,row=(h-10)/2;
    for(unsigned i=0;i<2;i++)l.slot[i]=(SciRect){x,sy+(int)i*(row+10),left,row};
    l.body=(SciRect){x+left+12,sy,w-left-12,h};
    l.pause=(SciRect){x,footer,112,44};l.mount=(SciRect){x+122,footer,98,44};l.files=(SciRect){x+230,footer,116,44};
    l.cancel=(SciRect){x+w-222,footer,106,44};l.result=(SciRect){x+w-106,footer,106,44};return l;
}
static const NxTaskView* tasks_selected(const DesktopState*d){if(!d->task_ready||!d->task_selected_id)return 0;for(unsigned i=0;i<NX_TASK_SLOTS;i++)if(d->task_jobs[i].id==d->task_selected_id&&d->task_jobs[i].state>=1&&d->task_jobs[i].state<=4)return &d->task_jobs[i];return 0;}
static const char*tasks_label(unsigned s){return s==1?"Ready / running":s==2?"Complete":s==3?"Cancelled":s==4?"Failed":"Empty";}
static uint32_t tasks_color(unsigned s){return s==1?CYAN:s==2?MINT:s==3?GOLD:s==4?ERROR:DIM;}
static unsigned tasks_action_rect(const DesktopState*d,SciRect bounds,unsigned x,unsigned y){
    TaskLayout l=tasks_layout(bounds);if(!sci_inside(bounds,(int)x,(int)y))return 0;
    for(unsigned i=0;i<3;i++)if(d->jobs[i]&&sci_inside(l.preset[i],(int)x,(int)y))return NX_TASK_PRESET+i;
    if(sci_inside(l.pause,(int)x,(int)y))return NX_TASK_PAUSE;
    if(sci_inside(l.mount,(int)x,(int)y))return NX_TASK_MOUNT;
    if(sci_inside(l.files,(int)x,(int)y))return NX_TASK_FILES;
    if(!d->task_ready)return 0;
    for(unsigned i=0;i<NX_TASK_SLOTS;i++)if(d->task_jobs[i].id&&d->task_jobs[i].state>=1&&d->task_jobs[i].state<=4&&sci_inside(l.slot[i],(int)x,(int)y))return NX_TASK_SLOT+i;
    const NxTaskView*s=tasks_selected(d);
    if(s&&s->state==1&&sci_inside(l.cancel,(int)x,(int)y))return NX_TASK_CANCEL;
    if(s&&s->state==2&&sci_inside(l.result,(int)x,(int)y))return NX_TASK_RESULT;
    return 0;
}
static unsigned tasks_client_action(const DesktopState*d,const NxWindow*w,unsigned x,unsigned y){return tasks_action_rect(d,sci_client(w),x,y);}
static unsigned tasks_workspace_action(const DesktopState*d,unsigned x,unsigned y){return tasks_action_rect(d,sci_workspace(),x,y);}
static void tasks_draw(const DesktopState*d,SciRect bounds){
    TaskLayout l=tasks_layout(bounds);int tiny=l.compact,p=tiny?14:22,x=bounds.x+p,w=bounds.w-2*p;
    int prev_x=clip_x,prev_y=clip_y,prev_r=clip_r,prev_b=clip_b;clip_x=bounds.x;clip_y=bounds.y;clip_r=bounds.x+bounds.w;clip_b=bounds.y+bounds.h;
    fill(bounds.x,bounds.y,bounds.w,bounds.h,0x101c2c);fill(bounds.x,bounds.y,bounds.w,59,0x152536);fill(bounds.x,bounds.y+58,bounds.w,1,LINE);
    sci_fit(x,bounds.y+28,w-270,tiny?7:2,"Task Manager",INK);sci_fit(x,bounds.y+48,w-270,6,"Independent native jobs and durable queue",DIM);
    badge(bounds.x+bounds.w-p-208,bounds.y+12,208,d->paused?"SCHEDULER PAUSED":"SCHEDULER ACTIVE",d->paused?GOLD:MINT,d->paused?0x423629:0x173b38);
    char a[32],b[32];
    for(unsigned i=0;i<3;i++){SciRect r=l.preset[i];const NxJob*j=d->jobs[i];panel(r.x,r.y,r.w,r.h);sci_fit(r.x+12,r.y+23,r.w-24,tiny?6:7,names[i],INK);
        if(j){sci_fit(r.x+12,r.y+44,r.w-24,6,status(j),statuscolor(j));bar(r.x+12,r.y+r.h-19,r.w-24,7,j->done,j->target,statuscolor(j));}
        else sci_fit(r.x+12,r.y+44,r.w-24,6,"Unavailable",GOLD);}
    int sy=l.slot[0].y;sci_fit(x,sy-13,w-280,7,"Persistent submitted jobs",INK);right(bounds.x+bounds.w-p,sy-13,6,d->task_ready?(d->task_recovered?"RECOVERED / READY":"QUEUE MOUNTED"):"QUEUE OFFLINE",d->task_ready?MINT:GOLD);
    for(unsigned i=0;i<NX_TASK_SLOTS;i++){SciRect r=l.slot[i];const NxTaskView*s=&d->task_jobs[i];int valid=d->task_ready&&s->id&&s->state>=1&&s->state<=4,selected=valid&&d->task_selected_id==s->id;
        rounded(r.x,r.y,r.w,r.h,11,selected?0x365568:LINE);rounded(r.x+1,r.y+1,r.w-2,r.h-2,10,selected?0x233d50:PANEL);
        if(valid){dot(r.x+19,r.y+22,5,tasks_color(s->state));char path[NX_FILE_PATH];files_copy(path,sizeof path,s->path);
            sci_fit(r.x+34,r.y+27,r.w-160,7,path[0]?files_basename(path):"Submitted job",INK);right(r.x+r.w-12,r.y+27,6,tasks_label(s->state),tasks_color(s->state));
            sci_fit(r.x+14,r.y+54,r.w-40,6,"Job ID",DIM);sci_fit(r.x+77,r.y+54,r.w-92,6,number(s->id,a),INK);
            bar(r.x+14,r.y+r.h-33,r.w-28,8,s->done,s->target,tasks_color(s->state));
            sci_fit(r.x+14,r.y+r.h-12,r.w-28,6,number(s->done,a),INK);right(r.x+r.w-14,r.y+r.h-12,6,number(s->target,b),MUTED);
        }else{sci_fit(r.x+15,r.y+30,r.w-30,7,d->task_ready?"Available slot":"Queue not mounted",DIM);sci_fit(r.x+15,r.y+57,r.w-30,6,d->task_ready?"Submit a bounded circuit from Files":"Remount without formatting",MUTED);}}
    SciRect r=l.body;panel(r.x,r.y,r.w,r.h);int bx=r.x+15,by=r.y+23,bw=r.w-30;
    const NxTaskView*s=tasks_selected(d);sci_fit(bx,by,bw,6,"JOB INSPECTOR",DIM);
    if(s){char path[NX_FILE_PATH];files_copy(path,sizeof path,s->path);sci_fit(bx,by+29,bw,7,tasks_label(s->state),tasks_color(s->state));sci_wrap(bx,by+55,bw,6,path[0]?path:"Source path not retained",2,20,MUTED);
        int y=by+102;sci_fit(bx,y,bw,6,"Completed / target preparations",DIM);sci_fit(bx,y+24,bw/2,7,number(s->done,a),INK);sci_fit(bx+bw/2,y+24,bw/2,6,number(s->target,b),MUTED);
        sci_fit(bx,y+53,bw,6,"Source identity (64-bit)",DIM);sci_fit(bx,y+76,bw,6,number(s->source_hash,a),INK);
        if(s->state==2){sci_fit(bx,y+105,bw,6,"Retained result hash",DIM);sci_fit(bx,y+128,bw,6,number(s->result_hash,b),MINT);}
        else sci_fit(bx,y+105,bw,6,s->state==1?"Cancel stops this exact job ID":"No completed result retained",DIM);
    }else sci_wrap(bx,by+45,bw,0,"Select a slot to inspect its exact job identity, progress and terminal result. Recycled slots do not retain the old selection.",4,25,MUTED);
    if(r.h>250){char st[96];files_copy(st,sizeof st,d->task_status);sci_fit(bx,r.y+r.h-16,bw,6,st[0]?st:"Native model only / no attached QPU",DIM);}
    files_button(l.pause,d->paused?"Resume all":"Pause all",1,0);files_button(l.mount,"Remount",1,0);files_button(l.files,"Open Files",1,0);
    files_button(l.cancel,"Cancel job",s&&s->state==1,0);files_button(l.result,"Result",s&&s->state==2,1);
    clip_x=prev_x;clip_y=prev_y;clip_r=prev_r;clip_b=prev_b;
}
