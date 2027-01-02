/* Native v0.2 boot and real user-space application dispatch. Retains the
 * verified v0.1 firmware handshake unmodified in its own source path. */
#define efi_main nx_v01_legacy_entry
#include "../../kernel/boot.c"
#undef efi_main
#include "platform.h"
#include "desktop.h"
#include "journal.h"
#include "services.h"
#include "hardware.h"
#include "host_bridge.h"
#include "generated_programs.h"
#include "services_identity.h"
#include "memory.c"
#include "storage.c"
#include "input.c"
#include "desktop_fhd.c"

static DesktopState state;
static NxProcess processes[NX_JOBS];
static unsigned ready_marker,dirty,checkpoint_final;
static uint64_t last_draw;
static NxJob *job(unsigned i){return (NxJob*)(uintptr_t)processes[i].data;}
static void serial_num(uint64_t v){char b[32];unsigned n=0;do{b[n++]=(char)('0'+v%10);v/=10;}while(v);char c[2]={0,0};while(n){c[0]=b[--n];serial(c);}}
#include "network_ui_runtime.c"
static void reply(const char*s);
#include "display_live.c"
static void report_job(unsigned i){NxJob *j=job(i);serial("NX02:JOB_DONE:");serial_num(i);serial(":");serial_num(j->done);serial(":");serial_num(j->counts[0]);serial(":");serial_num(j->counts[1]);serial(":");serial_num(j->hash);serial(":");serial_num(j->exp);serial("\r\n");serial("NX02:COUNTS:");serial_num(i);serial(":");serial_num(j->outcomes);for(unsigned n=0;n<j->outcomes;n++){serial(":");serial_num(j->counts[n]);}serial("\r\n");}
static void preset(unsigned i){const NxJob *p=i==0?&preset_stream_10m:i==1?&preset_entangle:&preset_phase;copy_bytes(job(i),p,sizeof(*p));job(i)->cookie=processes[i].canary;}
static void reset_jobs(void){for(unsigned i=0;i<NX_JOBS;i++)preset(i);state.completed=0;state.paused=0;state.restored=0;state.active=0;checkpoint_final=0;dirty=1;serial("NX02:RERUN\r\n");}
static int checkpoint(void){if(!state.storage_ok)return 0;if(save_job(job(0),&state.checkpoint_seq)){serial("NX02:CHECKPOINT_SAVED:");serial_num(state.checkpoint_seq);serial(":");serial_num(job(0)->done);serial("\r\n");dirty=1;return 1;}state.storage_ok=0;dirty=1;serial("NX02:CHECKPOINT_FAILED\r\n");return 0;}
static void recover(void){if(!state.storage_ok)return;uint64_t seq=recover_job(job(0));if(seq){state.checkpoint_seq=seq;state.restored=1;state.paused=0;checkpoint_final=0;dirty=1;serial("NX02:RECOVERED:");serial_num(seq);serial(":");serial_num(job(0)->done);serial("\r\n");}}
static void reply(const char*s);static int service_keyboard(unsigned sc);static void file_select(unsigned i);static void editor_open_selected(void);static void run_selected(void);static void science_action(unsigned action);static void explorer_action(unsigned action);static int explorer_keyboard(unsigned sc);static void task_action(unsigned action);static int task_keyboard(unsigned sc);static void task_refresh(void);
static unsigned shell_drag_type,shell_drag_app;static int drag_dx,drag_dy;
static void shell_event(const char*name,unsigned app){serial("NX02:SHELL_");serial(name);serial(":");serial_num(app);serial("\r\n");dirty=1;}
static void shell_next(void){unsigned i,best=0,z=0;for(i=0;i<NX_DESKTOP_APPS;i++)if(state.windows[i].opened&&!state.windows[i].minimized&&state.windows[i].z>=z){z=state.windows[i].z;best=i+1;}state.shell_focus=best;if(best)state.view=best-1;}
static void shell_raise(unsigned app){if(app>=NX_DESKTOP_APPS)return;NxWindow*w=&state.windows[app];if(!w->opened){static const int sx[]={176,245,280,320,570,230,200},sy[]={74,83,102,115,138,75,64},sw[]={1580,1500,1440,1420,1290,1320,1520},sh[]={880,870,840,830,810,865,900};*w=(NxWindow){.x=sx[app],.y=sy[app],.w=sw[app],.h=sh[app],.opened=1};}if(state.shell_serial==UINT32_MAX){unsigned done=0,next=0;for(unsigned p=0;p<NX_DESKTOP_APPS;p++){unsigned q=NX_DESKTOP_APPS,z=UINT32_MAX;for(unsigned i=0;i<NX_DESKTOP_APPS;i++)if(!(done&(1u<<i))&&state.windows[i].opened&&state.windows[i].z<=z){q=i;z=state.windows[i].z;}if(q==NX_DESKTOP_APPS)break;done|=1u<<q;state.windows[q].z=++next;}state.shell_serial=next;}w->minimized=0;w->z=++state.shell_serial;state.shell_focus=app+1;state.view=app;state.overlay=0;state.shell_launcher=0;shell_event("OPEN",app);}
static void shell_minimize(unsigned app){if(shell_drag_app==app)shell_drag_type=0;state.windows[app].minimized=1;shell_next();shell_event("MINIMIZED",app);}
static void shell_close(unsigned app){if(shell_drag_app==app)shell_drag_type=0;if(app==4&&state.edit_mode){reply("Save or cancel the unsaved file before closing.");shell_event("CLOSE_REFUSED",app);return;}state.windows[app].opened=0;state.windows[app].minimized=0;state.windows[app].maximized=0;if(app==4){state.command_mode=0;state.edit_mode=0;state.edit_cursor=0;state.term_input[0]=0;}shell_next();shell_event("CLOSED",app);}
static void shell_maximize(unsigned app){if(shell_drag_app==app)shell_drag_type=0;NxWindow*w=&state.windows[app];if(w->maximized){w->x=w->restore_x;w->y=w->restore_y;w->w=w->restore_w;w->h=w->restore_h;w->maximized=0;shell_event("RESTORED",app);}else{w->restore_x=w->x;w->restore_y=w->y;w->restore_w=w->w;w->restore_h=w->h;w->x=8;w->y=54;w->w=1904;w->h=928;w->maximized=1;shell_event("MAXIMIZED",app);}}
static void shell_toggle_launcher(void){state.shell_launcher=!state.shell_launcher;serial(state.shell_launcher?"NX02:SHELL_LAUNCHER_OPEN\r\n":"NX02:SHELL_LAUNCHER_CLOSED\r\n");dirty=1;}
static void workspace_command(unsigned sc);
static void keyboard(unsigned sc){
    if(sc==0x58){
        shell_drag_type=0;
        nx_fill_screen=!nx_fill_screen;
        serial(nx_fill_screen?"NX21:DISPLAY_FILL\r\n":"NX21:DISPLAY_FIT\r\n");
        dirty=1;
        return;
    }
    if(sc==0x57){shell_drag_type=0;state.shell_enabled=!state.shell_enabled;state.shell_launcher=0;state.overlay=0;if(state.shell_enabled&&state.shell_focus)state.view=state.shell_focus-1;serial(state.shell_enabled?"NX02:SHELL_DESKTOP\r\n":"NX02:SHELL_FULLSCREEN\r\n");dirty=1;return;}
    if(state.shell_enabled&&sc==0x44){shell_toggle_launcher();return;}
    if(state.shell_enabled&&state.shell_launcher){if(sc==1){shell_toggle_launcher();return;}if(sc>=2&&sc<=8){shell_raise(sc-2);return;}return;}
    if(explorer_keyboard(sc))return;
    if(task_keyboard(sc))return;
    if((!state.shell_enabled||state.shell_focus==5||sc==0x2a||sc==0x36||sc==0xaa||sc==0xb6)&&service_keyboard(sc))return;
    if(state.view==6&&(!state.shell_enabled||state.shell_focus==7)){if(sc==0x1c){science_action(NX_SCI_RUN);return;}if(sc==0x1a||sc==0x1b){science_action(1+(state.scientific_selection+(sc==0x1a?5:1))%6);return;}if(sc==0x3b){science_action(NX_SCI_HELP);return;}if(sc==1){science_action(NX_SCI_BACK);return;}}
    workspace_command(sc);
}
/* Pointer commands bypass text input, including a focused terminal. */
static void workspace_command(unsigned sc){
    if(sc>=2&&sc<=8){if(state.shell_enabled)shell_raise(sc-2);else{state.view=sc-2;state.overlay=0;}serial("NX02:VIEW:");serial_num(state.view);serial("\r\n");}
    else if(sc==0x1e||sc==0x30||sc==0x2e){state.selected_job=sc==0x1e?0:sc==0x30?1:2;if(state.shell_enabled)shell_raise(1);state.view=1;state.overlay=0;serial("NX02:JOB_VIEW:");serial_num(state.selected_job);serial("\r\n");}
    else if(state.shell_enabled&&sc==0x0f){unsigned start=state.shell_focus?state.shell_focus-1:NX_DESKTOP_APPS-1;for(unsigned i=1;i<=NX_DESKTOP_APPS;i++){unsigned n=(start+i)%NX_DESKTOP_APPS;if(state.windows[n].opened){shell_raise(n);break;}}}
    else if(sc==0x13)reset_jobs();else if(sc==0x19){state.paused=!state.paused;serial(state.paused?"NX02:PAUSED\r\n":"NX02:RESUMED\r\n");}else if(sc==0x1f)checkpoint();else if(sc==0x26)recover();else if(sc==0x14){if(state.shell_enabled)shell_raise(4);else{state.overlay=!state.overlay;serial(state.overlay?"NX02:WINDOW_OPEN\r\n":"NX02:WINDOW_CLOSED\r\n");}}else if(sc==1){state.overlay=0;serial("NX02:WINDOW_CLOSED\r\n");}else return;
    dirty=1;
}
static void workspace_click(unsigned x,unsigned y){
    if(state.overlay){if(x>=1456&&x<=1513&&y>=255&&y<=303)workspace_command(1);return;}
    if(x>=14&&x<266&&y>=NAV_Y&&y<NAV_Y+NX_DESKTOP_APPS*NAV_STEP){unsigned i=(y-NAV_Y)/NAV_STEP;if(i<NX_DESKTOP_APPS&&(y-NAV_Y)%NAV_STEP<55)workspace_command(i+2);}
    else if(y>=88&&y<=136&&x>=1578&&x<1720)workspace_command(0x19);else if(y>=88&&y<=136&&x>=1734&&x<1880)workspace_command(0x13);
    else if(y>=1025&&y<=1073&&x>=1400&&x<=1545)workspace_command(0x1f);else if(y>=1025&&y<=1073&&x>=1558&&x<=1703)workspace_command(0x26);else if(y>=1025&&y<=1073&&x>=1716&&x<=1880)workspace_command(0x14);
    else if(state.view==6){unsigned action=scientific_workspace_action(&state,x,y);if(action)science_action(action);}
    else if(state.view==2){unsigned action=tasks_workspace_action(&state,x,y);if(action)task_action(action);}
    else if(state.view==5){unsigned action=files_workspace_action(&state,x,y);if(action)explorer_action(action);}
    else if(state.view==1&&y>=190&&y<242&&x>=MAIN&&x<MAIN+930){unsigned i=(x-MAIN)/310;if(i<3&&(x-MAIN)%310<294)workspace_command(i==0?0x1e:i==1?0x30:0x2e);}
}
static int clampi(int v,int lo,int hi){return v<lo?lo:v>hi?hi:v;}
static void welcome_dispatch(unsigned);
static void shell_pointer(unsigned sx,unsigned sy,unsigned button_down,unsigned was_down){unsigned x,y;if(!nx_pointer(sx,sy,&x,&y)){if(!button_down)shell_drag_type=0;return;}if(!state.shell_enabled){if(button_down&&!was_down){serial("NX02:MOUSE_CLICK\r\n");workspace_click(x,y);}return;}
    if(shell_drag_type&&(!state.windows[shell_drag_app].opened||state.windows[shell_drag_app].minimized||state.windows[shell_drag_app].maximized))shell_drag_type=0;
    if(shell_drag_type&&button_down&&was_down){NxWindow*w=&state.windows[shell_drag_app];if(shell_drag_type==1){w->x=clampi((int)x-drag_dx,0,1920-w->w);w->y=clampi((int)y-drag_dy,SHELL_TOP,SHELL_BOTTOM-w->h);}else{w->w=clampi((int)x-w->x+drag_dx,860,1920-w->x);w->h=clampi((int)y-w->y+drag_dy,620,SHELL_BOTTOM-w->y);}dirty=1;return;}
    if(shell_drag_type&&!button_down){NxWindow*w=&state.windows[shell_drag_app];serial(shell_drag_type==1?"NX02:SHELL_MOVED:":"NX02:SHELL_RESIZED:");serial_num(shell_drag_app);serial(":");serial_num(shell_drag_type==1?(unsigned)w->x:(unsigned)w->w);serial(":");serial_num(shell_drag_type==1?(unsigned)w->y:(unsigned)w->h);serial("\r\n");shell_drag_type=0;dirty=1;return;}
    if(!button_down||was_down)return;serial("NX02:MOUSE_CLICK\r\n");
    if(y>=SHELL_DOCK_Y&&y<SHELL_DOCK_Y+SHELL_DOCK_H&&x>=SHELL_DOCK_X&&x<SHELL_DOCK_X+SHELL_DOCK_W){if(x<SHELL_DOCK_X+69){shell_toggle_launcher();return;}if(x>=SHELL_DOCK_X+75){unsigned app=(x-SHELL_DOCK_X-75)/71;if(app<NX_DESKTOP_APPS){if(state.shell_focus==app+1&&state.windows[app].opened&&!state.windows[app].minimized)shell_minimize(app);else shell_raise(app);return;}}}
    if(y<SHELL_TOP&&x<145){shell_toggle_launcher();return;}
    if(network_badge_hit(x,y)){network_inventory_refresh(1);shell_raise(3);serial("NX15:NETWORK_PANEL_OPEN\r\n");return;}
    if(state.shell_launcher){unsigned app=shell_launcher_app_at(x,y);if(app<NX_DESKTOP_APPS){shell_raise(app);return;}shell_toggle_launcher();return;}
    unsigned top=NX_DESKTOP_APPS,z=0;for(unsigned i=0;i<NX_DESKTOP_APPS;i++){NxWindow*w=&state.windows[i];if(w->opened&&!w->minimized&&w->z>=z&&between((int)x,w->x,w->x+w->w)&&between((int)y,w->y,w->y+w->h)){top=i;z=w->z;}}
    if(top<NX_DESKTOP_APPS){NxWindow*w=&state.windows[top];if(state.shell_focus!=top+1)shell_raise(top);int xx=(int)x-w->x,yy=(int)y-w->y;if(yy<53){int bx=w->w-153;if(yy>=9&&yy<42&&xx>=bx&&xx<bx+141&&(xx-bx)%47<43){unsigned action=(unsigned)(xx-bx)/47;if(action==0)shell_minimize(top);else if(action==1)shell_maximize(top);else shell_close(top);return;}if(!w->maximized){shell_drag_type=1;shell_drag_app=top;drag_dx=xx;drag_dy=yy;}return;}
        if(!w->maximized&&xx>=w->w-24&&yy>=w->h-24){shell_drag_type=2;shell_drag_app=top;drag_dx=w->w-xx;drag_dy=w->h-yy;return;}if(top==6){unsigned action=scientific_client_action(&state,w,x,y);if(action)science_action(action);}else if(top==2){unsigned action=tasks_client_action(&state,w,x,y);if(action)task_action(action);}else if(top==5){unsigned action=files_client_action(&state,w,x,y);if(action)explorer_action(action);}else{unsigned ox,oy;if(shell_to_workspace(w,x,y,&ox,&oy))workspace_click(ox,oy);}return;}
    unsigned welcome=welcome_action_at(&state,x,y);if(welcome){welcome_dispatch(welcome);return;}
    unsigned app=shell_shortcut_app_at(x,y);if(app<NX_DESKTOP_APPS){shell_raise(app);return;}
    state.shell_focus=0;dirty=1;
}
/* Actual dedicated process data mapping. Rust checks the capability window
 * before any physical copy. This never grants access to code/kernel/stack. */
static int user_copy(NxProcess*p,uint64_t address,void*buf,uint32_t len,int into){int off=nx_user_offset(address,len);if(off<0||!p||!p->data||!buf)return 0;uint8_t*q=(uint8_t*)(uintptr_t)p->data+off;if(into)copy_bytes(q,buf,len);else copy_bytes(buf,q,len);return 1;}
static int checked_invoke(NxProcess*p){NxJob before,after;if(!user_copy(p,NX_USER_DATA,&before,sizeof(before),0))return 0;int r=invoke(p);if(!user_copy(p,NX_USER_DATA,&after,sizeof(after),0)||!nx_job_transition(&before,&after,r,p->canary)){before.status=3;user_copy(p,NX_USER_DATA,&before,sizeof(before),1);return 0;}return 1;}
static void kernel_policy_probe(void){NxProcess*p=&processes[0];uint8_t b=0;if(!user_copy(p,NX_USER_DATA,&b,1,0)||user_copy(p,NX_USER_BASE,&b,1,0)||user_copy(p,NX_USER_DATA+4095,&b,2,0)||user_copy(p,NX_USER_STACK-8,&b,1,0)||user_copy(p,UINT64_MAX,&b,2,0)||user_copy(p,NX_USER_DATA,&b,0,0))nx_panic("user copy capability");NxJob a=*job(0),f=a;f.width=1;if(nx_job_transition(&a,&f,1,p->canary)||nx_job_transition(&a,&a,-14,p->canary))nx_panic("immutable job policy");serial("NX02:RUST_KERNEL_POLICY_PASS\r\n");}
#include "services_runtime.c"
static void welcome_dispatch(unsigned action){
    serial("NX15:WELCOME_ACTION:");serial_num(action);serial("\r\n");
    if(action==NX_WELCOME_SCIENCE){shell_raise(6);science_action(NX_SCI_SELECT_0+4);}
    else if(action==NX_WELCOME_QUANTUM){
        static const char program[]="algorithm opt-grover 2 1 1 3";
        shell_raise(4);
        if(state.edit_mode||state.command_mode){reply("Finish or cancel the pending Terminal input before running a new demo.");serial("NX15:WELCOME_DEMO_DEFERRED\r\n");}
        else {algorithm_run((const uint8_t*)program,(unsigned)(sizeof program-1));if(last_algorithm_valid)algorithm_page(3);}
    }else if(action==NX_WELCOME_FILES){shell_raise(5);}
    else if(action==NX_WELCOME_NETWORK){network_inventory_refresh(1);shell_raise(3);}
    dirty=1;
}

static void scheduler_step(void){
    if(state.paused)return;
    for(unsigned n=0;n<NX_JOBS;n++){
        unsigned i=(state.active+n)%NX_JOBS;NxJob *j=job(i);
        if(j->status==2||j->status==3)continue;
        int valid=checked_invoke(&processes[i]);state.switches++;state.active=(i+1)%NX_JOBS;
        if(!valid){serial("NX02:JOB_REJECTED\r\n");dirty=1;}else if(j->status==2){report_job(i);dirty=1;}
        break;
    }
    state.completed=0;for(unsigned i=0;i<NX_JOBS;i++)if(job(i)->status==2)state.completed++;
    if(job(0)->status==2&&!checkpoint_final){checkpoint_final=1;checkpoint();}
    if(state.completed==NX_JOBS&&!ready_marker){ready_marker=1;dirty=1;serial("NX02:ALL_JOBS_DONE\r\n");}
}
static int pool_in_map(uint64_t size,uint64_t stride,uint32_t version){
    if(!map_owns_arena(size,stride,version))return 0;
    for(uint64_t off=0;off<size;off+=stride){const MemoryDescriptor *d=(const MemoryDescriptor*)(const void*)(memory_map+off);if(d->type!=2||d->physical>nx_pool||d->pages>UINT64_MAX/PAGE)continue;uint64_t delta=nx_pool-d->physical,len=d->pages*PAGE;if(delta<=len&&len-delta>=NX_POOL_PAGES*PAGE)return 1;}return 0;
}
/* Exercise the actual no_std Rust executor in an isolated ring-3 task.
 * Independent closed-form oracle: H T H at q63, open-coded phase transfer
 * to q11, a remote CX into q0 and X offset q5. Sorted labels are 32 and
 * 0x8000000000000821, probabilities (2 +/- sqrt2)/4. Fixed finite-grid
 * xorshift/FNV sample receipt is independently reproduced by sparse_reference.py. */
static void rust_sparse_probe(void){
    NxProcess p=make_process();NxJob *j=(NxJob*)(uintptr_t)p.data;
    j->abi=NX_ABI;j->kind=NX_KIND_SPARSE;j->width=64;j->ngates=8;
    j->target=4097;j->seed=123;j->rng=123;j->hash=UINT64_C(14695981039346656037);j->cookie=p.canary;
    j->gates[0]=(NxGate){NX_X,5,0,0};j->gates[1]=(NxGate){NX_H,63,0,0};
    j->gates[2]=(NxGate){NX_T,63,0,0};j->gates[3]=(NxGate){NX_H,63,0,0};
    j->gates[4]=(NxGate){NX_CX,63,0,0};j->gates[5]=(NxGate){NX_H,11,0,0};
    j->gates[6]=(NxGate){NX_CZ,11,63,0};j->gates[7]=(NxGate){NX_H,11,0,0};
    if(invoke(&p)!=1||j->status!=1||j->done!=NX_BATCH)nx_panic("rust sparse batch");
    if(invoke(&p)!=1||j->status!=2||j->done!=4097||j->outcomes!=2||j->exp!=5||j->cookie!=p.canary||
       j->probs[0].a!=16||j->probs[0].b!=8||j->probs[1].a!=16||j->probs[1].b!=-8||
       j->counts[0]!=3519||j->counts[1]!=578||j->rng!=UINT64_C(5493825898017273202)||
       j->hash!=UINT64_C(14042694340160001841))nx_panic("rust sparse oracle");
    serial("NX02:RUST_SPARSE_RING3_PASS\r\n");
}
static void run_desktop(void){
    if(!allocator_test())nx_panic("arena");serial("NEXUS:ALLOCATOR_PASS\r\n");
    nx_pool_next=nx_pool;nx_pool_end=nx_pool+NX_POOL_PAGES*PAGE;paging_init();arch_init();
    if(read_cpl()!=0)nx_panic("kernel cpl");
    for(unsigned i=0;i<NX_JOBS;i++){processes[i]=make_process();state.jobs[i]=job(i);preset(i);}
    if(processes[0].root==processes[1].root||processes[0].data==processes[1].data)nx_panic("process isolation");
    NxProcess probe=make_process();NxJob *p=(NxJob*)(uintptr_t)probe.data;p->kind=3;
    if(invoke(&probe)!=-14)nx_panic("kernel read not isolated");state.faults++;serial("NX02:RING3_KERNEL_READ_BLOCKED\r\n");
    if(nx_nx){p->kind=4;if(invoke(&probe)!=-14)nx_panic("NX fault not isolated");state.faults++;serial("NX02:RING3_NX_BLOCKED\r\n");}
    rust_sparse_probe();state.sparse_verified=1;kernel_policy_probe();
    serial("NX02:ISOLATED_USER_JOBS\r\n");
    nx_live_init();input_init();state.storage_ok=journal_ready();if(state.storage_ok){serial("NX02:JOURNAL_READY\r\n");recover();}else serial("NX02:JOURNAL_UNAVAILABLE\r\n");service_boot();nx_dynamic_boot();task_refresh();network_inventory_refresh(1);
    state.nx_enabled=nx_nx;state.mouse_present=mouse_enabled;state.shell_enabled=1;dirty=1;
    uint64_t tick=nx_ticks;__asm__ volatile("sti":::"memory");
    for(unsigned spin=0;spin<20&&nx_ticks==tick;spin++)__asm__ volatile("hlt");
    if(nx_ticks==tick)nx_panic("timer stalled");serial("NX02:TIMER_TICK\r\n");
    serial("NX02:DESKTOP_READY\r\n");
    for(;;){unsigned ox=mouse_x,oy=mouse_y;input_events(keyboard,shell_pointer);if(nx_live_poll())shell_drag_type=0;if(ox!=mouse_x||oy!=mouse_y)dirty=1;scheduler_step();nx_dynamic_tick();bridge_poll();net_poll();task_refresh();if(state.view==3)network_inventory_refresh(0);state.ticks=nx_ticks;state.mouse_x=mouse_x;state.mouse_y=mouse_y;
        if(dirty||state.ticks-last_draw>=50){nx_draw(&state);nx_live_flush();dirty=0;last_draw=state.ticks;if(ready_marker==1){ready_marker=2;serial("NX02:FRAMEBUFFER_DONE\r\n");}}
        if((state.completed==NX_JOBS&&!dyn_active(&nx_dynamic))||state.paused)__asm__ volatile("hlt");
    }
}
#include "display_gop.c"
status_t EFI efi_main(void *image,SystemTable *st){
    serial_init();serial("NEXUS:EFI_ENTRY\r\n");
    if(!st||st->hdr.signature!=UINT64_C(0x5453595320494249)||st->hdr.size<sizeof(SystemTable)||!st->boot)return EFI_INVALID_PARAMETER;
    BootServices *b=st->boot;if(b->hdr.signature!=UINT64_C(0x56524553544f4f42)||b->hdr.size<offsetof(BootServices,locate_protocol)+sizeof(void*))return EFI_INVALID_PARAMETER;
    if(EFI_ERROR(b->set_watchdog(0,0,0,0)))return EFI_INVALID_PARAMETER;
    select_display_v02(b);
    serial("NX02:GOP:");serial_num(screen.width);serial(":");serial_num(screen.height);serial("\r\n");
    arena_base=UINT64_C(0xffffffff);nx_pool=UINT64_C(0xffffffff);
    if(EFI_ERROR(b->allocate_pages(1,2,ARENA_PAGES,&arena_base))||!arena_base||arena_base%PAGE)return EFI_INVALID_PARAMETER;
    if(EFI_ERROR(b->allocate_pages(1,2,NX_POOL_PAGES,&nx_pool))||!nx_pool||nx_pool%PAGE)return EFI_INVALID_PARAMETER;
    for(unsigned tries=0;tries<4;tries++){
        uint64_t size=sizeof(memory_map),key=0,descriptor=0;uint32_t version=0;status_t rc=b->get_memory_map(&size,memory_map,&key,&descriptor,&version);
        if(EFI_ERROR(rc)||!pool_in_map(size,descriptor,version)){serial("NX02:MAP_FAILED\r\n");if(!tries){b->free_pages(arena_base,ARENA_PAGES);b->free_pages(nx_pool,NX_POOL_PAGES);}else stop();return EFI_INVALID_PARAMETER;}
        rc=b->exit_boot_services(image,key);
        if(!EFI_ERROR(rc)){__asm__ volatile("cli":::"memory");nx_boot_map_size=size;nx_boot_map_stride=descriptor;serial("NEXUS:EXIT_BOOT_SERVICES_OK\r\n");run_desktop();stop();}
        if(rc!=EFI_INVALID_PARAMETER)break;
    }
    serial("NX02:EXIT_FAILED\r\n");stop();return EFI_INVALID_PARAMETER;
}
