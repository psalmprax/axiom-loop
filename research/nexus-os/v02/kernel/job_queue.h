#ifndef NX_JOB_QUEUE_H
#define NX_JOB_QUEUE_H
#include "abi.h"
#define NX_DYN_SLOTS 2u
typedef enum{DYN_EMPTY=0,DYN_READY=1,DYN_DONE=2,DYN_CANCELLED=3,DYN_FAILED=4} DynState;
typedef struct {uint64_t id,source_hash,target,done;DynState state;NxJob result;} DynSlot;
typedef struct {uint64_t last_id;unsigned cursor;DynSlot slots[NX_DYN_SLOTS];} DynQueue;
typedef int (*DynReset)(unsigned slot,void *context);
typedef int (*DynInstall)(unsigned slot,const NxJob *initial,void *context);
typedef int (*DynBatch)(unsigned slot,NxJob *out,void *context);
static void dyn_clear(void*p,size_t n){uint8_t*q=p;for(size_t i=0;i<n;i++)q[i]=0;}
static int dyn_find(const DynQueue*q,uint64_t id){if(id)for(unsigned i=0;i<NX_DYN_SLOTS;i++)if(q->slots[i].id==id)return (int)i;return -1;}
static int dyn_available(const DynQueue*q){
    for(unsigned i=0;i<NX_DYN_SLOTS;i++)if(q->slots[i].state==DYN_EMPTY)return (int)i;
    int k=-1;for(unsigned i=0;i<NX_DYN_SLOTS;i++)if(q->slots[i].state!=DYN_READY&&(k<0||q->slots[i].id<q->slots[k].id))k=(int)i;
    return k;
}
/* Install only a trusted compiler-validated initial job. Reset callback must
 * scrub all writable user pages. Terminal slot eviction is oldest ID first. */
static int dyn_submit(DynQueue*q,const NxJob*j,uint64_t hash,DynReset reset,DynInstall install,void*context,uint64_t*out_id){
    if(q->last_id==UINT64_MAX||!j||!j->target||j->done||j->status!=0||!out_id)return 0;
    int k=dyn_available(q);if(k<0)return 0;
    if(!reset((unsigned)k,context))return 0;
    if(!install((unsigned)k,j,context)){reset((unsigned)k,context);return 0;}
    DynSlot*s=&q->slots[k];dyn_clear(s,sizeof(*s));
    s->id=++q->last_id;s->source_hash=hash;s->target=j->target;s->state=DYN_READY;*out_id=s->id;return 1;
}
static int dyn_cancel(DynQueue*q,uint64_t id,DynReset reset,void*context){
    int k=dyn_find(q,id);if(k<0||q->slots[k].state!=DYN_READY)return 0;
    if(!reset((unsigned)k,context))return 0;
    DynSlot*s=&q->slots[k];dyn_clear(&s->result,sizeof(s->result));s->state=DYN_CANCELLED;return 1;
}
/* Exactly one selected ready slot advances per dispatcher call. The actual
 * callback must independently enforce immutable job fields and guest bounds. */
static int dyn_step(DynQueue*q,DynBatch batch,DynReset reset,void*context){
    for(unsigned n=0;n<NX_DYN_SLOTS;n++){
        unsigned k=(q->cursor+n)%NX_DYN_SLOTS;DynSlot*s=&q->slots[k];
        if(s->state!=DYN_READY)continue;
        q->cursor=(k+1)%NX_DYN_SLOTS;NxJob r;dyn_clear(&r,sizeof(r));
        uint64_t expected=s->target-s->done>NX_BATCH?s->done+NX_BATCH:s->target;
        if(!batch(k,&r,context)||r.target!=s->target||r.done!=expected||r.status!=(expected==s->target?2u:1u)){
            reset(k,context);dyn_clear(&s->result,sizeof(s->result));s->state=DYN_FAILED;return 1;
        }
        s->done=r.done;
        if(r.status==2){if(reset(k,context)){s->state=DYN_DONE;s->result=r;}else{s->state=DYN_FAILED;dyn_clear(&s->result,sizeof(s->result));}}
        return 1;
    }
    return 0;
}
static int dyn_active(const DynQueue*q){for(unsigned i=0;i<NX_DYN_SLOTS;i++)if(q->slots[i].state==DYN_READY)return 1;return 0;}
#endif
