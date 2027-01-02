/* Included after existing service helpers and before execute_command().
 * Trusted compiler output only; no arbitrary host/user binary loader. */
#include "job_queue.h"
static DynQueue nx_dynamic;
static NxProcess nx_dynamic_proc[NX_DYN_SLOTS];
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
    }
    return 1;
}
static int nx_dynamic_install(unsigned k,const NxJob*initial,void*unused){
    (void)unused;NxJob j=*initial;j.cookie=nx_dynamic_proc[k].canary;
    return user_copy(&nx_dynamic_proc[k],NX_USER_DATA,&j,sizeof(j),1);
}
static int nx_dynamic_batch(unsigned k,NxJob*out,void*unused){
    (void)unused;state.switches++;
    return checked_invoke(&nx_dynamic_proc[k])&&user_copy(&nx_dynamic_proc[k],NX_USER_DATA,out,sizeof(*out),0);
}
static void nx_dynamic_boot(void){
    for(unsigned k=0;k<NX_DYN_SLOTS;k++){
        nx_dynamic_proc[k]=make_process();NxProcess*p=&nx_dynamic_proc[k];
        for(unsigned j=0;j<NX_JOBS;j++)if(p->root==processes[j].root||p->data==processes[j].data)nx_panic("queue preset isolation");
        if(p->root==app_process.root||p->data==app_process.data)nx_panic("queue app isolation");
        if(k&&(p->root==nx_dynamic_proc[0].root||p->data==nx_dynamic_proc[0].data))nx_panic("queue slot isolation");
        if(!nx_dynamic_scrub(k,0))nx_panic("queue init scrub");
    }
    serial("NX02:DYNAMIC_QUEUE_READY:2\r\n");
}
static int nx_dynamic_tick(void){
    if(state.paused)return 0;
    if(!dyn_step(&nx_dynamic,nx_dynamic_batch,nx_dynamic_scrub,0))return 0;
    unsigned k=(nx_dynamic.cursor+NX_DYN_SLOTS-1)%NX_DYN_SLOTS;DynSlot*s=&nx_dynamic.slots[k];
    serial("NX02:DYNAMIC_BATCH:");serial_num(s->id);serial(":");serial_num(s->done);serial(":");serial_num(s->target);serial(":");serial_num(s->state);serial("\r\n");
    if(s->state==DYN_DONE){serial("NX02:DYNAMIC_DONE:");serial_num(s->id);serial(":");serial_num(s->result.hash);serial("\r\n");}
    dirty=1;return 1;
}
static int nx_dynamic_id(const char*s,uint64_t*out){
    uint64_t n=0;if(!*s)return 0;for(;*s;s++){if(*s<'0'||*s>'9'||n>(UINT64_MAX-(unsigned)(*s-'0'))/10)return 0;n=10*n+(unsigned)(*s-'0');}
    if(!n)return 0;*out=n;return 1;
}
static const char*nx_dynamic_status(DynState s){
    switch(s){case DYN_READY:return "ready";case DYN_DONE:return "done";case DYN_CANCELLED:return "cancelled";case DYN_FAILED:return "failed";default:return "empty";}
}
static void nx_dynamic_submit_file(const char*path,unsigned volume){
    if(!(volume?state.fs2_ready:state.fs_ready)||reserved(path)){reply("Queue source unavailable or reserved.");return;}
    if(dyn_available(&nx_dynamic)<0){reply("Queue full: cancel a job or wait for completion.");serial("NX02:DYNAMIC_FULL\r\n");return;}
    int n=volume_read(volume,path,file_buffer,NX_FILE_CAP);NxCompiled c;uint64_t shots,id;
    if(n<=0||nx_compile_nq(file_buffer,(uint32_t)n,&c,0)||!validate_compiled(&c,&shots)){
        reply("Queue source refused: bounded NQL circuit required.");serial("NX02:DYNAMIC_SOURCE_REFUSED\r\n");return;}
    NxJob j={.abi=NX_ABI,.kind=c.width<=5?0:NX_KIND_SPARSE,.width=c.width,.ngates=c.ngates,.target=shots,.seed=42,.rng=42,.hash=UINT64_C(14695981039346656037)};
    copy_bytes(j.gates,c.gates,sizeof(j.gates));uint64_t hash=nx_source_hash(file_buffer,(uint32_t)n);
    if(!dyn_submit(&nx_dynamic,&j,hash,nx_dynamic_scrub,nx_dynamic_install,0,&id)){reply("Queue submission refused.");return;}
    char b[80];strcopy(b,"Submitted job ",sizeof(b));append_uint(b,strn(b),sizeof(b),id);reply(b);
    serial("NX02:DYNAMIC_SUBMITTED:");serial_num(id);serial(":");serial_num(hash);serial(":");serial_num(shots);serial("\r\n");
}
static int nx_dynamic_command(const char*cmd,const char*path,const char*rest){
    int submit=same(cmd,"submit")||same(cmd,"v2submit"),jobs=same(cmd,"jobs"),cancel=same(cmd,"cancel"),result=same(cmd,"result");
    if(!submit&&!jobs&&!cancel&&!result)return 0;
    if((jobs&&(*path||*rest))||(!jobs&&(!*path||*rest))){reply("Queue usage: submit FILE; jobs; cancel ID; result ID.");return 1;}
    if(submit){nx_dynamic_submit_file(path,same(cmd,"v2submit"));return 1;}
    if(jobs){
        char b[150];strcopy(b,"Jobs: ",sizeof(b));unsigned at=strn(b);
        for(unsigned i=0;i<NX_DYN_SLOTS;i++){DynSlot*s=&nx_dynamic.slots[i];if(!s->id)continue;
            at=append_uint(b,at,sizeof(b),s->id);strcopy(b+at," ",sizeof(b)-at);at=strn(b);strcopy(b+at,nx_dynamic_status(s->state),sizeof(b)-at);at=strn(b);strcopy(b+at,"; ",sizeof(b)-at);at=strn(b);
            serial("NX02:DYNAMIC_JOB:");serial_num(s->id);serial(":");serial_num(s->state);serial(":");serial_num(s->done);serial(":");serial_num(s->target);serial("\r\n");
        }reply(b);return 1;
    }
    uint64_t id;if(!nx_dynamic_id(path,&id)){reply("Invalid job ID.");return 1;}
    if(cancel){if(dyn_cancel(&nx_dynamic,id,nx_dynamic_scrub,0)){reply("Job cancelled and user pages cleared.");serial("NX02:DYNAMIC_CANCELLED:");serial_num(id);serial("\r\n");}else reply("Job ID absent or already terminal.");return 1;}
    int k=dyn_find(&nx_dynamic,id);if(k<0||nx_dynamic.slots[k].state!=DYN_DONE){reply("No retained completed result for this job ID.");serial("NX02:DYNAMIC_RESULT_REFUSED\r\n");return 1;}
    DynSlot*s=&nx_dynamic.slots[k];char b[100];strcopy(b,"Done / shots: ",sizeof(b));unsigned at=append_uint(b,strn(b),sizeof(b),s->done);strcopy(b+at," hash: ",sizeof(b)-at);append_uint(b,strn(b),sizeof(b),s->result.hash);reply(b);
    serial("NX02:DYNAMIC_RESULT:");serial_num(id);serial(":");serial_num(s->source_hash);serial(":");serial_num(s->result.width);serial(":");serial_num(s->result.done);serial(":");serial_num(s->result.hash);serial(":");serial_num(s->result.outcomes);
    for(unsigned i=0;i<s->result.outcomes;i++){serial(":");serial_num(s->result.counts[i]);}serial("\r\n");return 1;
}
