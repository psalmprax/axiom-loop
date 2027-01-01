#ifndef NX_JOB_PERSIST_H
#define NX_JOB_PERSIST_H
#include "abi.h"
/* Dedicated two-bank dynamic job volume, independent of all filesystem and
 * preset journals. Canonical fixed little-endian x86-64 ABI, no pointers.
 * Caller must serialize service requests. Full replay is required at mount. */
#define NXJP_FIRST 167u
#define NXJP_LAST 200u
#define NXJP_SECTORS 16u
#define NXJP_PAYLOAD (NXJP_SECTORS*512u)
#define NXJP_SLOTS 2u
#define NXJP_SOURCE 960u
#define NXJP_PATH 80u
#define NXJP_MAGIC UINT64_C(0x31424f4a50584e) /* NX PJOB1 */
#define NXJP_OK 1
#define NXJP_IO (-4)
#define NXJP_VIRGIN (-2)
#define NXJP_CORRUPT (-3)
#define NXJP_INVALID (-1)
#define NXJP_STALE (-12)
#define NXJP_EMPTY 0u
#define NXJP_READY 1u
#define NXJP_DONE 2u
#define NXJP_CANCELLED 3u
#define NXJP_FAILED 4u
typedef struct {
    uint64_t id,source_hash;
    uint32_t state,volume,source_len,path_len;
    uint8_t path[88],source[NXJP_SOURCE];
    NxJob initial,progress;
} NxJpSlot;
typedef struct {
    uint64_t last_id;
    uint32_t cursor,reserved;
    uint8_t identity[32];
    NxJpSlot slots[NXJP_SLOTS];
    uint8_t zero[NXJP_PAYLOAD-48-sizeof(NxJpSlot)*NXJP_SLOTS];
} NxJpPayload;
_Static_assert(sizeof(NxJob)==1104,"persisted job ABI");
_Static_assert(sizeof(NxJpSlot)==3288,"persisted slot ABI");
_Static_assert(sizeof(NxJpPayload)==NXJP_PAYLOAD,"persisted payload ABI");
typedef struct {
    uint64_t magic,seq;
    uint32_t version,bank,length,payload_crc,header_crc,reserved;
    uint8_t identity[32],zero[440];
} NxJpHeader;
_Static_assert(sizeof(NxJpHeader)==512,"persisted job header sector");
typedef struct {
    NxJpPayload active,work;
    uint64_t seq;
    uint32_t bank,mounted;
} NxJpStore;
typedef int (*NxJpRead)(uint32_t,uint8_t*,void*);
typedef int (*NxJpWrite)(uint32_t,const uint8_t*,void*);
typedef int (*NxJpFlush)(void*);
typedef int (*NxJpReplay)(unsigned,const NxJpSlot*,void*);
typedef struct {NxJpRead read;NxJpWrite write;NxJpFlush flush;void*context;} NxJpIO;
static void jp_zero(void*p,size_t n){uint8_t*q=p;while(n--)*q++=0;}
static void jp_copy(void*d,const void*s,size_t n){uint8_t*x=d;const uint8_t*y=s;while(n--)*x++=*y++;}
static int jp_eq(const void*a,const void*b,size_t n){const uint8_t*x=a,*y=b;while(n--)if(*x++!=*y++)return 0;return 1;}
static int jp_zeros(const void*p,size_t n){const uint8_t*q=p;while(n--)if(*q++)return 0;return 1;}
static uint32_t jp_crc(const void*p,size_t n){const uint8_t*q=p;uint32_t c=UINT32_MAX;while(n--){c^=*q++;for(unsigned i=0;i<8;i++)c=(c>>1)^((0u-(c&1u))&0xedb88320u);}return ~c;}
static uint64_t jp_hash(const uint8_t*p,size_t n){uint64_t h=UINT64_C(14695981039346656037);while(n--)h=(h^*p++)*UINT64_C(1099511628211);return h;}
static int jp_path(const uint8_t*p,uint32_t n,unsigned volume){
    if(n<2||n>NXJP_PATH||p[0]!='/'||p[n-1]=='/'||(!volume&&n>32)||(volume==1&&n>59))return 0;
    unsigned start=1;
    for(unsigned i=1;i<=n;i++){
        uint8_t c=i<n?p[i]:'/';
        if(c=='/'){
            if(i==start||(!volume&&i<n)||(i-start==1&&p[start]=='.')||(i-start==2&&p[start]=='.'&&p[start+1]=='.')||(i-start==10&&jp_eq(p+start,".nexus-opt",10)))return 0;
            start=i+1;
        }else if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return 0;
    }return 1;
}
static int jp_initial(const NxJob*j){
    if(j->abi!=NX_ABI||j->width<1||j->width>64||j->kind!=(j->width<=5?0u:NX_KIND_SPARSE)||j->ngates>NX_MAX_GATES||
       !j->target||j->target>250000||j->status||j->done||j->exp||j->outcomes||j->pad||j->cookie||j->seed!=42||j->rng!=42||
       j->hash!=UINT64_C(14695981039346656037)||!jp_zeros(j->probs,sizeof(j->probs))||!jp_zeros(j->counts,sizeof(j->counts)))return 0;
    unsigned exp=0;
    for(unsigned i=0;i<j->ngates;i++){NxGate g=j->gates[i];
        if(g.op<NX_H||g.op>NX_CCZ||g.a>=j->width||(g.op>=NX_CX&&(g.b>=j->width||g.b==g.a))||
           (g.op>=NX_CCX&&(g.c>=j->width||g.c==g.a||g.c==g.b)))return 0;
        if(g.op==NX_H||g.op==NX_T||g.op==NX_TDG)exp++;
    }
    return exp<=20&&jp_zeros(j->gates+j->ngates,(NX_MAX_GATES-j->ngates)*sizeof(NxGate));
}
static int jp_immutable(const NxJob*a,const NxJob*b){return a->abi==b->abi&&a->kind==b->kind&&a->width==b->width&&a->ngates==b->ngates&&a->target==b->target&&a->seed==b->seed&&a->pad==b->pad&&!b->cookie&&jp_eq(a->gates,b->gates,sizeof(a->gates));}
static int jp_progress(const NxJob*a,const NxJob*b){
    if(!jp_immutable(a,b)||b->done>b->target)return 0;
    if(!b->done)return jp_eq(a,b,sizeof(*a));
    if((b->done!=b->target&&b->done%NX_BATCH)||b->status!=(b->done==b->target?2u:1u)||!b->outcomes||b->outcomes>NX_OUTCOMES||b->exp>20||!b->rng||(b->kind==0&&b->outcomes!=(1u<<b->width)))return 0;
    uint64_t sum=0;for(unsigned i=0;i<NX_OUTCOMES;i++){if(b->counts[i]>b->done-sum||(i>=b->outcomes&&b->counts[i]))return 0;sum+=b->counts[i];}
    return sum==b->done;
}
static int jp_payload_valid(const NxJpPayload*p,const uint8_t*identity){
    if(p->cursor>=NXJP_SLOTS||p->reserved||!jp_eq(p->identity,identity,32)||!jp_zeros(p->zero,sizeof(p->zero)))return 0;
    uint64_t last=0;
    for(unsigned i=0;i<NXJP_SLOTS;i++){
        const NxJpSlot*s=&p->slots[i];if(!s->state){if(!jp_zeros(s,sizeof(*s)))return 0;continue;}
        if(!s->id||s->id>p->last_id||s->state>NXJP_FAILED||s->volume>2||!s->source_len||s->source_len>NXJP_SOURCE||
           !jp_path(s->path,s->path_len,s->volume)||!jp_zeros(s->path+s->path_len,sizeof(s->path)-s->path_len)||
           !jp_zeros(s->source+s->source_len,NXJP_SOURCE-s->source_len)||s->source_hash!=jp_hash(s->source,s->source_len)||
           !jp_initial(&s->initial)||!jp_progress(&s->initial,&s->progress)||
           (s->state!=NXJP_DONE&&s->progress.done>=s->initial.target)||(s->state==NXJP_DONE&&s->progress.done!=s->initial.target))return 0;
        if(i&&s->id==p->slots[0].id)return 0;
        if(s->id>last)last=s->id;
    }return last==p->last_id;
}
/* Returns 2 CRC-valid bank, 1 fully virgin, 0 damaged/torn, -4 I/O.
 * CRC-valid wrong identity/semantic payload remains visible for explicit
 * rejection after choosing the highest intact generation. */
static int jp_read_bank(const NxJpIO*io,unsigned bank,NxJpPayload*p,uint64_t*seq){
    NxJpHeader h;uint32_t base=NXJP_FIRST+bank*(NXJP_SECTORS+1u);
    if(!io->read(base,(uint8_t*)&h,io->context))return NXJP_IO;
    for(unsigned i=0;i<NXJP_SECTORS;i++)if(!io->read(base+1+i,(uint8_t*)p+i*512u,io->context))return NXJP_IO;
    if(jp_zeros(&h,sizeof(h))&&jp_zeros(p,sizeof(*p)))return 1;
    uint32_t hc=h.header_crc;h.header_crc=0;
    if(h.magic!=NXJP_MAGIC||h.version!=1||h.bank!=bank||!h.seq||((h.seq-1)&1u)!=bank||h.length!=sizeof(*p)||h.reserved||!jp_zeros(h.zero,sizeof(h.zero))||
       jp_crc(&h,sizeof(h))!=hc||jp_crc(p,sizeof(*p))!=h.payload_crc||!jp_eq(h.identity,p->identity,32))return 0;
    *seq=h.seq;return 2;
}
static int jp_mount(NxJpStore*s,const NxJpIO*io,const uint8_t*identity,NxJpReplay replay,void*ctx){
    s->mounted=0;uint64_t a=0,b=0;int x=jp_read_bank(io,0,&s->active,&a),y=jp_read_bank(io,1,&s->work,&b);
    if(x==NXJP_IO||y==NXJP_IO)return NXJP_IO;
    if(x==1&&y==1)return NXJP_VIRGIN;
    if(x!=2&&y!=2)return NXJP_CORRUPT;
    if(y==2&&(x!=2||b>a)){jp_copy(&s->active,&s->work,sizeof(s->active));s->bank=1;s->seq=b;}else{s->bank=0;s->seq=a;}
    if(!jp_payload_valid(&s->active,identity)||s->seq<=s->active.last_id)return NXJP_STALE;
    /* CRC is integrity only. Recompile full snapshotted source and independently
     * replay every committed prefix including terminal/cancelled slots. */
    for(unsigned i=0;i<NXJP_SLOTS;i++)if(s->active.slots[i].state&&!replay(i,&s->active.slots[i],ctx))return NXJP_STALE;
    s->mounted=1;return NXJP_OK;
}
static int jp_persist(const NxJpIO*io,unsigned bank,uint64_t seq,const NxJpPayload*p){
    NxJpHeader h;uint8_t check[512];jp_zero(&h,sizeof(h));h.magic=NXJP_MAGIC;h.seq=seq;h.version=1;h.bank=bank;h.length=sizeof(*p);h.payload_crc=jp_crc(p,sizeof(*p));jp_copy(h.identity,p->identity,32);h.header_crc=jp_crc(&h,sizeof(h));
    uint32_t base=NXJP_FIRST+bank*(NXJP_SECTORS+1u);
    for(unsigned i=0;i<NXJP_SECTORS;i++)if(!io->write(base+1+i,(const uint8_t*)p+i*512u,io->context))return 0;
    if(!io->flush(io->context)||!io->write(base,(const uint8_t*)&h,io->context)||!io->flush(io->context))return 0;
    if(!io->read(base,check,io->context)||!jp_eq(check,&h,512))return 0;
    for(unsigned i=0;i<NXJP_SECTORS;i++)if(!io->read(base+1+i,check,io->context)||!jp_eq(check,(const uint8_t*)p+i*512u,512))return 0;
    return 1;
}
static int jp_format(NxJpStore*s,const NxJpIO*io,const uint8_t*identity,NxJpReplay replay,void*ctx){
    int r=jp_mount(s,io,identity,replay,ctx);if(r!=NXJP_VIRGIN)return r==NXJP_IO?r:NXJP_CORRUPT;
    jp_zero(&s->work,sizeof(s->work));jp_copy(s->work.identity,identity,32);
    if(!jp_persist(io,0,1,&s->work))return NXJP_IO;
    jp_copy(&s->active,&s->work,sizeof(s->active));s->seq=1;s->bank=0;s->mounted=1;return NXJP_OK;
}
static int jp_commit(NxJpStore*s,const NxJpIO*io){
    if(!s->mounted||s->seq==UINT64_MAX||!jp_payload_valid(&s->work,s->active.identity))return NXJP_INVALID;
    if(jp_eq(&s->active,&s->work,sizeof(s->active)))return NXJP_OK;
    if(!jp_persist(io,1-s->bank,s->seq+1,&s->work)){s->mounted=0;return NXJP_IO;}
    jp_copy(&s->active,&s->work,sizeof(s->active));s->seq++;s->bank=1-s->bank;return NXJP_OK;
}
static int jp_find(const NxJpStore*s,uint64_t id){if(s->mounted&&id)for(unsigned i=0;i<NXJP_SLOTS;i++)if(s->active.slots[i].id==id)return (int)i;return -1;}
static int jp_available(const NxJpStore*s){
    if(!s->mounted)return -1;
    for(unsigned i=0;i<NXJP_SLOTS;i++)if(!s->active.slots[i].state)return (int)i;
    int k=-1;for(unsigned i=0;i<NXJP_SLOTS;i++)if(s->active.slots[i].state!=NXJP_READY&&(k<0||s->active.slots[i].id<s->active.slots[k].id))k=(int)i;
    return k;
}
static int jp_prepare_submit(NxJpStore*s,unsigned k,unsigned volume,const uint8_t*path,unsigned plen,const uint8_t*src,unsigned len,const NxJob*initial){
    if(!s->mounted||k>=NXJP_SLOTS||(int)k!=jp_available(s)||s->active.last_id==UINT64_MAX||volume>2||!jp_path(path,plen,volume)||!len||len>NXJP_SOURCE||!jp_initial(initial))return 0;
    jp_copy(&s->work,&s->active,sizeof(s->work));NxJpSlot*slot=&s->work.slots[k];jp_zero(slot,sizeof(*slot));
    slot->id=++s->work.last_id;slot->source_hash=jp_hash(src,len);slot->state=NXJP_READY;slot->volume=volume;slot->source_len=len;slot->path_len=plen;
    jp_copy(slot->path,path,plen);jp_copy(slot->source,src,len);jp_copy(&slot->initial,initial,sizeof(*initial));jp_copy(&slot->progress,initial,sizeof(*initial));return 1;
}
static int jp_prepare_step(NxJpStore*s,unsigned k,const NxJob*next,int valid){
    if(!s->mounted||k>=NXJP_SLOTS||s->active.slots[k].state!=NXJP_READY)return 0;
    jp_copy(&s->work,&s->active,sizeof(s->work));NxJpSlot*slot=&s->work.slots[k];
    uint64_t done=slot->progress.done,target=slot->initial.target,expected=target-done>NX_BATCH?done+NX_BATCH:target;
    if(!valid||!next||next->done!=expected||!jp_progress(&slot->initial,next)){slot->state=NXJP_FAILED;}
    else{jp_copy(&slot->progress,next,sizeof(*next));slot->state=next->status==2?NXJP_DONE:NXJP_READY;}
    s->work.cursor=(k+1)%NXJP_SLOTS;return 1;
}
static int jp_prepare_cancel(NxJpStore*s,unsigned k){
    if(!s->mounted||k>=NXJP_SLOTS||s->active.slots[k].state!=NXJP_READY)return 0;
    jp_copy(&s->work,&s->active,sizeof(s->work));s->work.slots[k].state=NXJP_CANCELLED;return 1;
}
#endif
