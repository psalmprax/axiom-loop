/* Replace only R10 job_queue_runtime.c include with this file. Keep original
 * R10 header/host tests. Dedicated persisted queue service, trusted kernel. */
#include "job_persist.h"
static NxJpStore nx_dynamic;
static NxProcess nx_dynamic_proc[NXJP_SLOTS];
static int nx_jobs_read_sector(uint32_t,uint8_t*);
static int nx_jobs_write_sector(uint32_t,const uint8_t*);
static int nx_jobs_flush(void);
static int jp_disk_read(uint32_t l,uint8_t*b,void*c){(void)c;return nx_jobs_read_sector(l,b);}
static int jp_disk_write(uint32_t l,const uint8_t*b,void*c){(void)c;return nx_jobs_write_sector(l,b);}
static int jp_disk_flush(void*c){(void)c;return nx_jobs_flush();}
static const NxJpIO nx_jobs_disk={jp_disk_read,jp_disk_write,jp_disk_flush,0};
static unsigned nx_replayed_batches;
static int nx_dynamic_scrub(unsigned k,void*unused){
    (void)unused;NxProcess*p=&nx_dynamic_proc[k];if(!p->root||!p->data)return 0;
    uint64_t *pdpt=pdpt_for(p->root);
    uint64_t *pd=(uint64_t*)(uintptr_t)(pdpt[(NX_USER_BASE>>30)&511]&UINT64_C(0x000ffffffffff000));
    uint64_t *pt=(uint64_t*)(uintptr_t)(pd[(NX_USER_BASE>>21)&511]&UINT64_C(0x000ffffffffff000));
    zero_bytes((void*)(uintptr_t)p->data,PAGE);
    for(unsigned i=1;i<=4;i++){
        uint64_t pte=pt[(NX_USER_STACK-NX_USER_BASE)/PAGE-i];
        if((pte&(PTE_P|PTE_W|PTE_U))!=(PTE_P|PTE_W|PTE_U))nx_panic("queue stack mapping");
        zero_bytes((void*)(uintptr_t)(pte&UINT64_C(0x000ffffffffff000)),PAGE);
    }return 1;
}
static void nx_dynamic_offline(void){nx_dynamic.mounted=0;for(unsigned i=0;i<NXJP_SLOTS;i++)nx_dynamic_scrub(i,0);dirty=1;}
static int nx_dynamic_install(unsigned k,const NxJob*initial){
    NxJob j=*initial;j.cookie=nx_dynamic_proc[k].canary;
    return nx_dynamic_scrub(k,0)&&user_copy(&nx_dynamic_proc[k],NX_USER_DATA,&j,sizeof(j),1);
}
static int nx_dynamic_batch(unsigned k,NxJob*out){
    state.switches++;if(!checked_invoke(&nx_dynamic_proc[k])||!user_copy(&nx_dynamic_proc[k],NX_USER_DATA,out,sizeof(*out),0))return 0;
    out->cookie=0;return 1;
}
static int nx_dynamic_compile(const uint8_t*src,unsigned len,NxJob*out){
    NxCompiled c;uint64_t shots;
    if(!len||len>NXJP_SOURCE||nx_compile_nq(src,len,&c,0)||!validate_compiled(&c,&shots))return 0;
    NxJob j={.abi=NX_ABI,.kind=c.width<=5?0:NX_KIND_SPARSE,.width=c.width,.ngates=c.ngates,.target=shots,.seed=42,.rng=42,.hash=UINT64_C(14695981039346656037)};
    copy_bytes(j.gates,c.gates,sizeof(j.gates));*out=j;return jp_initial(out);
}
static int nx_dynamic_replay(unsigned k,const NxJpSlot*s,void*unused){
    (void)unused;NxJob initial,progress;
    if(!nx_dynamic_compile(s->source,s->source_len,&initial)||!jp_eq(&initial,&s->initial,sizeof(initial))||!nx_dynamic_install(k,&initial))return 0;
    progress=initial;
    while(progress.done<s->progress.done){
        uint64_t old=progress.done;
        if(!nx_dynamic_batch(k,&progress)||progress.done<=old||progress.done>s->progress.done||!jp_progress(&initial,&progress))return 0;
        nx_replayed_batches++;
    }
    if(!jp_eq(&progress,&s->progress,sizeof(progress)))return 0;
    return s->state==NXJP_READY||nx_dynamic_scrub(k,0);
}
static int nx_dynamic_mount(unsigned virgin_format){
    nx_dynamic_offline();nx_replayed_batches=0;
    int r=jp_mount(&nx_dynamic,&nx_jobs_disk,nx_opt_identity,nx_dynamic_replay,0);
    if(r==NXJP_VIRGIN&&virgin_format)r=jp_format(&nx_dynamic,&nx_jobs_disk,nx_opt_identity,nx_dynamic_replay,0);
    if(r!=NXJP_OK){nx_dynamic_offline();serial("NX11:DYNAMIC_PERSIST_REFUSED:");signed_serial(r);serial("\r\n");return 0;}
    serial("NX11:DYNAMIC_PERSIST_MOUNT:");serial_num(nx_dynamic.seq);serial(":");serial_num(nx_dynamic.active.last_id);serial(":");serial_num(nx_replayed_batches);serial("\r\n");dirty=1;return 1;
}
static void nx_dynamic_boot(void){
    for(unsigned k=0;k<NXJP_SLOTS;k++){
        nx_dynamic_proc[k]=make_process();NxProcess*p=&nx_dynamic_proc[k];
        for(unsigned j=0;j<NX_JOBS;j++)if(p->root==processes[j].root||p->data==processes[j].data)nx_panic("queue preset isolation");
        if(p->root==app_process.root||p->data==app_process.data)nx_panic("queue app isolation");
        if(k&&(p->root==nx_dynamic_proc[0].root||p->data==nx_dynamic_proc[0].data))nx_panic("queue slot isolation");
        if(!nx_dynamic_scrub(k,0))nx_panic("queue init scrub");
    }
    if(nx_dynamic_mount(1))serial("NX02:DYNAMIC_QUEUE_READY:2\r\n");
}
static int dyn_active(const NxJpStore*q){
    if(q->mounted)for(unsigned i=0;i<NXJP_SLOTS;i++)if(q->active.slots[i].state==NXJP_READY)return 1;return 0;
}
static int nx_dynamic_commit(void){
    if(jp_commit(&nx_dynamic,&nx_jobs_disk)==NXJP_OK){dirty=1;return 1;}
    /* A failed write may have published a complete bank; never claim an
     * uncommitted outcome. Remount and full replay resolve old/new state. */
    nx_dynamic_offline();serial("NX11:DYNAMIC_CHECKPOINT_UNCERTAIN\r\n");reply("Job persistence unavailable; use jobs-mount to recover and verify.");return 0;
}
static int nx_dynamic_tick_once(void){
    if(!nx_dynamic.mounted)return 0;
    for(unsigned i=0;i<NXJP_SLOTS;i++){
        unsigned k=(nx_dynamic.active.cursor+i)%NXJP_SLOTS;const NxJpSlot*s=&nx_dynamic.active.slots[k];
        if(s->state!=NXJP_READY)continue;
        NxJob next;zero_bytes(&next,sizeof(next));int valid=nx_dynamic_batch(k,&next);
        if(!jp_prepare_step(&nx_dynamic,k,&next,valid)){nx_dynamic_offline();return 0;}
        unsigned terminal=nx_dynamic.work.slots[k].state!=NXJP_READY;
        if(terminal&&!nx_dynamic_scrub(k,0)){nx_dynamic_offline();return 0;}
        if(!nx_dynamic_commit())return 0;
        s=&nx_dynamic.active.slots[k];
        serial("NX02:DYNAMIC_BATCH:");serial_num(s->id);serial(":");serial_num(s->progress.done);serial(":");serial_num(s->initial.target);serial(":");serial_num(s->state);serial("\r\n");
        if(s->state==NXJP_DONE){serial("NX02:DYNAMIC_DONE:");serial_num(s->id);serial(":");serial_num(s->progress.hash);serial("\r\n");}
        return 1;
    }return 0;
}
static int nx_dynamic_tick(void){return state.paused?0:nx_dynamic_tick_once();}
static int nx_dynamic_id(const char*s,uint64_t*out){
    uint64_t n=0;if(!*s)return 0;for(;*s;s++){if(*s<'0'||*s>'9'||n>(UINT64_MAX-(unsigned)(*s-'0'))/10)return 0;n=10*n+(unsigned)(*s-'0');}
    if(!n)return 0;*out=n;return 1;
}
static const char*nx_dynamic_status(unsigned s){
    switch(s){case NXJP_READY:return "ready";case NXJP_DONE:return "done";case NXJP_CANCELLED:return "cancelled";case NXJP_FAILED:return "failed";default:return "empty";}
}
static void nx_dynamic_submit_file(const char*path,unsigned volume){
    if(!nx_dynamic.mounted||!volume_ready(volume)||reserved(path)){reply("Queue source or persistent volume unavailable.");return;}
    int k=jp_available(&nx_dynamic);if(k<0){reply("Queue full: cancel a job or wait for completion.");serial("NX02:DYNAMIC_FULL\r\n");return;}
    int n=volume_read(volume,path,file_buffer,NX_FILE_CAP);NxJob initial;
    if(n<=0||!nx_dynamic_compile(file_buffer,(unsigned)n,&initial)||!jp_prepare_submit(&nx_dynamic,(unsigned)k,volume,(const uint8_t*)path,strn(path),file_buffer,(unsigned)n,&initial)){
        reply("Queue source refused: bounded NQL circuit required.");serial("NX02:DYNAMIC_SOURCE_REFUSED\r\n");return;}
    if(!nx_dynamic_install((unsigned)k,&initial)){nx_dynamic_scrub((unsigned)k,0);reply("Queue submission refused.");return;}
    if(!nx_dynamic_commit())return;
    const NxJpSlot*s=&nx_dynamic.active.slots[k];char b[80];strcopy(b,"Submitted durable job ",sizeof(b));append_uint(b,strn(b),sizeof(b),s->id);reply(b);
    serial("NX02:DYNAMIC_SUBMITTED:");serial_num(s->id);serial(":");serial_num(s->source_hash);serial(":");serial_num(s->initial.target);serial("\r\n");
}
static int nx_dynamic_command(const char*cmd,const char*path,const char*rest){
    int submit=same(cmd,"submit")||same(cmd,"v2submit")||same(cmd,"v3submit"),jobs=same(cmd,"jobs"),mount=same(cmd,"jobs-mount"),single=same(cmd,"jobs-step"),cancel=same(cmd,"cancel"),result=same(cmd,"result");
    if(!submit&&!jobs&&!mount&&!single&&!cancel&&!result)return 0;
    if(((jobs||mount||single)&&(*path||*rest))||(!(jobs||mount||single)&&(!*path||*rest))){reply("Queue usage: submit FILE; jobs; jobs-mount; cancel ID; result ID.");return 1;}
    if(mount){int ok=nx_dynamic_mount(1);reply(ok?"Durable queue mounted and exact prefixes replayed.":"Persistent queue refused; no destructive reset.");return 1;}
    if(!nx_dynamic.mounted){reply("Persistent queue offline; jobs-mount verifies recovery.");serial("NX11:DYNAMIC_OFFLINE\r\n");return 1;}
    if(single){if(!state.paused){reply("Pause scheduler before one durable batch.");serial("NX11:DYNAMIC_STEP_REFUSED\r\n");}else if(nx_dynamic_tick_once())reply("One durable quantum batch completed.");else reply("No ready durable job or persistence refused.");return 1;}
    if(submit){nx_dynamic_submit_file(path,same(cmd,"v3submit")?2u:same(cmd,"v2submit")?1u:0u);return 1;}
    if(jobs){
        char b[150];strcopy(b,"Jobs: ",sizeof(b));unsigned at=strn(b);
        for(unsigned i=0;i<NXJP_SLOTS;i++){const NxJpSlot*s=&nx_dynamic.active.slots[i];if(!s->id)continue;
            at=append_uint(b,at,sizeof(b),s->id);strcopy(b+at," ",sizeof(b)-at);at=strn(b);strcopy(b+at,nx_dynamic_status(s->state),sizeof(b)-at);at=strn(b);strcopy(b+at,"; ",sizeof(b)-at);at=strn(b);
            serial("NX02:DYNAMIC_JOB:");serial_num(s->id);serial(":");serial_num(s->state);serial(":");serial_num(s->progress.done);serial(":");serial_num(s->initial.target);serial("\r\n");
        }reply(b);return 1;
    }
    uint64_t id;if(!nx_dynamic_id(path,&id)){reply("Invalid job ID.");return 1;}int k=jp_find(&nx_dynamic,id);
    if(cancel){if(k>=0&&jp_prepare_cancel(&nx_dynamic,(unsigned)k)&&nx_dynamic_scrub((unsigned)k,0)&&nx_dynamic_commit()){
        reply("Durable cancellation committed; user pages cleared.");serial("NX02:DYNAMIC_CANCELLED:");serial_num(id);serial("\r\n");
    }else if(nx_dynamic.mounted)reply("Job ID absent or already terminal.");return 1;}
    if(k<0||nx_dynamic.active.slots[k].state!=NXJP_DONE){reply("No retained completed result for this job ID.");serial("NX02:DYNAMIC_RESULT_REFUSED\r\n");return 1;}
    const NxJpSlot*s=&nx_dynamic.active.slots[k];char b[100];strcopy(b,"Done / shots: ",sizeof(b));unsigned at=append_uint(b,strn(b),sizeof(b),s->progress.done);strcopy(b+at," hash: ",sizeof(b)-at);append_uint(b,strn(b),sizeof(b),s->progress.hash);reply(b);
    serial("NX02:DYNAMIC_RESULT:");serial_num(id);serial(":");serial_num(s->source_hash);serial(":");serial_num(s->progress.width);serial(":");serial_num(s->progress.done);serial(":");serial_num(s->progress.hash);serial(":");serial_num(s->progress.outcomes);
    for(unsigned i=0;i<s->progress.outcomes;i++){serial(":");serial_num(s->progress.counts[i]);}serial("\r\n");return 1;
}
