/* Native v0.2 boot and real user-space application dispatch. Retains the
 * verified v0.1 firmware handshake unmodified in its own source path. */
#define efi_main nx_v01_legacy_entry
#include "../../kernel/boot.c"
#undef efi_main
#include "platform.h"
#include "desktop.h"
#include "journal.h"
#include "generated_programs.h"
#include "memory.c"
#include "storage.c"
#include "input.c"
#include "desktop.c"

static DesktopState state;
static NxProcess processes[NX_JOBS];
static unsigned ready_marker,dirty,checkpoint_final;
static uint64_t last_draw;
static NxJob *job(unsigned i){return (NxJob*)(uintptr_t)processes[i].data;}
static void serial_num(uint64_t v){char b[32];unsigned n=0;do{b[n++]=(char)('0'+v%10);v/=10;}while(v);char c[2]={0,0};while(n){c[0]=b[--n];serial(c);}}
static void report_job(unsigned i){NxJob *j=job(i);serial("NX02:JOB_DONE:");serial_num(i);serial(":");serial_num(j->done);serial(":");serial_num(j->counts[0]);serial(":");serial_num(j->counts[1]);serial(":");serial_num(j->hash);serial(":");serial_num(j->exp);serial("\r\n");}
static void preset(unsigned i){const NxJob *p=i==0?&preset_stream_10m:i==1?&preset_entangle:&preset_phase;copy_bytes(job(i),p,sizeof(*p));job(i)->cookie=processes[i].canary;}
static void reset_jobs(void){for(unsigned i=0;i<NX_JOBS;i++)preset(i);state.completed=0;state.paused=0;state.restored=0;state.active=0;checkpoint_final=0;dirty=1;serial("NX02:RERUN\r\n");}
static int checkpoint(void){if(!state.storage_ok)return 0;if(save_job(job(0),&state.checkpoint_seq)){serial("NX02:CHECKPOINT_SAVED:");serial_num(state.checkpoint_seq);serial(":");serial_num(job(0)->done);serial("\r\n");dirty=1;return 1;}state.storage_ok=0;dirty=1;serial("NX02:CHECKPOINT_FAILED\r\n");return 0;}
static void recover(void){if(!state.storage_ok)return;uint64_t seq=recover_job(job(0));if(seq){state.checkpoint_seq=seq;state.restored=1;state.paused=0;checkpoint_final=0;dirty=1;serial("NX02:RECOVERED:");serial_num(seq);serial(":");serial_num(job(0)->done);serial("\r\n");}}
static void keyboard(unsigned sc){
    if(sc>=2&&sc<=6){state.view=sc-2;state.overlay=0;serial("NX02:VIEW:");serial_num(state.view);serial("\r\n");}
    else if(sc==0x13)reset_jobs();else if(sc==0x19)state.paused=!state.paused;else if(sc==0x1f)checkpoint();else if(sc==0x26)recover();else if(sc==0x14){state.overlay=!state.overlay;serial(state.overlay?"NX02:WINDOW_OPEN\r\n":"NX02:WINDOW_CLOSED\r\n");}else if(sc==1){state.overlay=0;serial("NX02:WINDOW_CLOSED\r\n");}else return;
    dirty=1;
}
static void click_at(unsigned sx,unsigned sy){
    if(!screen.width||!screen.height)return;
    unsigned x=(unsigned)((uint64_t)sx*CW/screen.width),y=(unsigned)((uint64_t)sy*CH/screen.height);serial("NX02:MOUSE_CLICK\r\n");
    if(state.overlay){if(x>=1023&&x<=1080&&y>=183&&y<=228)keyboard(1);return;}
    if(x>=14&&x<214&&y>=126&&y<396){unsigned i=(y-126)/54;if(i<5)keyboard(i+2);}
    else if(y>=67&&y<=103&&x>=1035&&x<1138)keyboard(0x19);else if(y>=67&&y<=103&&x>=1148&&x<1247)keyboard(0x13);else if(y>=755&&y<=791&&x>=884&&x<=984)keyboard(0x1f);else if(y>=755&&y<=791&&x>=995&&x<=1097)keyboard(0x26);else if(y>=755&&y<=791&&x>=1108&&x<=1247)keyboard(0x14);
}
static void scheduler_step(void){
    if(state.paused)return;
    for(unsigned n=0;n<NX_JOBS;n++){
        unsigned i=(state.active+n)%NX_JOBS;NxJob *j=job(i);
        if(j->status==2||j->status==3)continue;
        uint64_t previous=j->done,expected_cookie=processes[i].canary;int r=invoke(&processes[i]);state.switches++;state.active=(i+1)%NX_JOBS;
        uint64_t total=0;int valid=j->outcomes&&j->outcomes<=NX_OUTCOMES;for(unsigned k=0;valid&&k<j->outcomes;k++){if(j->counts[k]>j->done-total){valid=0;break;}total+=j->counts[k];}
        if(r!=1||j->abi!=NX_ABI||j->cookie!=expected_cookie||!valid||total!=j->done||j->done<previous||j->done-previous>NX_BATCH||j->done>j->target||(j->status!=1&&j->status!=2)||(j->status==2)!=(j->done==j->target)){j->status=3;serial("NX02:JOB_REJECTED\r\n");}
        else if(j->status==2){report_job(i);dirty=1;}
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
    rust_sparse_probe();
    serial("NX02:ISOLATED_USER_JOBS\r\n");
    input_init();state.storage_ok=journal_ready();if(state.storage_ok){serial("NX02:JOURNAL_READY\r\n");recover();}else serial("NX02:JOURNAL_UNAVAILABLE\r\n");
    state.nx_enabled=nx_nx;state.mouse_present=mouse_enabled;dirty=1;
    uint64_t tick=nx_ticks;__asm__ volatile("sti":::"memory");
    for(unsigned spin=0;spin<20&&nx_ticks==tick;spin++)__asm__ volatile("hlt");
    if(nx_ticks==tick)nx_panic("timer stalled");serial("NX02:TIMER_TICK\r\n");
    serial("NX02:DESKTOP_READY\r\n");
    for(;;){unsigned ox=mouse_x,oy=mouse_y;input_events(keyboard,click_at);if(ox!=mouse_x||oy!=mouse_y)dirty=1;scheduler_step();state.ticks=nx_ticks;state.mouse_x=mouse_x;state.mouse_y=mouse_y;
        if(dirty||state.ticks-last_draw>=50){nx_draw(&state);dirty=0;last_draw=state.ticks;if(ready_marker==1){ready_marker=2;serial("NX02:FRAMEBUFFER_DONE\r\n");}}
        if(state.completed==NX_JOBS||state.paused)__asm__ volatile("hlt");
    }
}
status_t EFI efi_main(void *image,SystemTable *st){
    serial_init();serial("NEXUS:EFI_ENTRY\r\n");
    if(!st||st->hdr.signature!=UINT64_C(0x5453595320494249)||st->hdr.size<sizeof(SystemTable)||!st->boot)return EFI_INVALID_PARAMETER;
    BootServices *b=st->boot;if(b->hdr.signature!=UINT64_C(0x56524553544f4f42)||b->hdr.size<offsetof(BootServices,locate_protocol)+sizeof(void*))return EFI_INVALID_PARAMETER;
    if(EFI_ERROR(b->set_watchdog(0,0,0,0)))return EFI_INVALID_PARAMETER;
    capture_display(b);
    arena_base=UINT64_C(0xffffffff);nx_pool=UINT64_C(0xffffffff);
    if(EFI_ERROR(b->allocate_pages(1,2,ARENA_PAGES,&arena_base))||!arena_base||arena_base%PAGE)return EFI_INVALID_PARAMETER;
    if(EFI_ERROR(b->allocate_pages(1,2,NX_POOL_PAGES,&nx_pool))||!nx_pool||nx_pool%PAGE)return EFI_INVALID_PARAMETER;
    for(unsigned tries=0;tries<4;tries++){
        uint64_t size=sizeof(memory_map),key=0,descriptor=0;uint32_t version=0;status_t rc=b->get_memory_map(&size,memory_map,&key,&descriptor,&version);
        if(EFI_ERROR(rc)||!pool_in_map(size,descriptor,version)){serial("NX02:MAP_FAILED\r\n");if(!tries){b->free_pages(arena_base,ARENA_PAGES);b->free_pages(nx_pool,NX_POOL_PAGES);}else stop();return EFI_INVALID_PARAMETER;}
        rc=b->exit_boot_services(image,key);
        if(!EFI_ERROR(rc)){__asm__ volatile("cli":::"memory");serial("NEXUS:EXIT_BOOT_SERVICES_OK\r\n");run_desktop();stop();}
        if(rc!=EFI_INVALID_PARAMETER)break;
    }
    serial("NX02:EXIT_FAILED\r\n");stop();return EFI_INVALID_PARAMETER;
}
