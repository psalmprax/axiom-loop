#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "job_queue.h"
typedef struct {NxJob page[2];uint8_t stack[2][4*4096];unsigned calls[2],resets[2],bad,fail_reset,fail_install;} Sim;
static int reset(unsigned k,void*context){Sim*s=context;if(s->fail_reset)return 0;memset(&s->page[k],0,sizeof(NxJob));memset(s->stack[k],0,sizeof s->stack[k]);++s->resets[k];return 1;}
static int install(unsigned k,const NxJob*j,void*context){Sim*s=context;s->page[k]=*j;return !s->fail_install;}
static int batch(unsigned k,NxJob*out,void*context){Sim*s=context;++s->calls[k];s->stack[k][0]=42;if(!nx_step(&s->page[k]))return 0;*out=s->page[k];if(s->bad==1)out->done--;if(s->bad==2)out->target++;if(s->bad==3)out->status=2;return 1;}
static NxJob initial(unsigned i,uint64_t total){NxJob j={.abi=NX_ABI,.width=2,.ngates=2,.target=total,.seed=42+i,.rng=42+i,.hash=UINT64_C(14695981039346656037)};j.gates[0]=(NxGate){i%2?NX_H:NX_X,0,0,0};j.gates[1]=(NxGate){NX_CX,0,1,0};return j;}
static int no_bytes(const void*p,size_t n){const uint8_t*q=p;for(size_t i=0;i<n;i++)if(q[i])return 0;return 1;}
int main(void){
 unsigned panels=0,batches=0,controls=0;
 for(unsigned seed=0;seed<256;seed++){
  DynQueue q={0};Sim s={0};uint64_t a,b,c;NxJob x=initial(seed,4097+seed*3),y=initial(seed+1,8193+seed*2),o=x,p=y;
  assert(dyn_submit(&q,&x,123,reset,install,&s,&a)&&a==1);
  assert(dyn_submit(&q,&y,456,reset,install,&s,&b)&&b==2);
  assert(!dyn_submit(&q,&x,789,reset,install,&s,&c));controls++;
  assert(dyn_step(&q,batch,reset,&s)&&s.calls[0]==1&&s.calls[1]==0);
  assert(dyn_step(&q,batch,reset,&s)&&s.calls[0]==1&&s.calls[1]==1);
  while(dyn_step(&q,batch,reset,&s)){}
  while(o.status!=2)assert(nx_step(&o));while(p.status!=2)assert(nx_step(&p));
  assert(q.slots[0].state==DYN_DONE&&q.slots[1].state==DYN_DONE);
  assert(!memcmp(&q.slots[0].result,&o,sizeof o)&&!memcmp(&q.slots[1].result,&p,sizeof p));
  assert(no_bytes(s.page,sizeof s.page)&&no_bytes(s.stack,sizeof s.stack));
  DynQueue incumbent=q;c=UINT64_MAX;s.fail_reset=1;assert(!dyn_submit(&q,&x,789,reset,install,&s,&c)&&!memcmp(&q,&incumbent,sizeof q)&&c==UINT64_MAX);controls++;s.fail_reset=0;
  s.fail_install=1;assert(!dyn_submit(&q,&x,789,reset,install,&s,&c)&&!memcmp(&q,&incumbent,sizeof q)&&c==UINT64_MAX&&no_bytes(s.page,sizeof s.page));controls++;s.fail_install=0;
  panels+=2;batches+=s.calls[0]+s.calls[1];
  assert(dyn_submit(&q,&x,789,reset,install,&s,&c)&&c==3&&dyn_find(&q,1)==-1&&dyn_find(&q,2)==1);controls++;
  assert(dyn_step(&q,batch,reset,&s));assert(dyn_cancel(&q,c,reset,&s)&&!dyn_cancel(&q,c,reset,&s));controls++;
  assert(no_bytes(&s.page[0],sizeof s.page[0])&&no_bytes(s.stack[0],sizeof s.stack[0]));assert(no_bytes(&q.slots[0].result,sizeof(NxJob)));controls++;
  assert(!dyn_active(&q)&&!dyn_step(&q,batch,reset,&s));assert(!dyn_cancel(&q,1,reset,&s));controls++;
  for(unsigned bad=1;bad<=3;bad++){s.bad=bad;assert(dyn_submit(&q,&x,789,reset,install,&s,&c));assert(dyn_step(&q,batch,reset,&s));int k=dyn_find(&q,c);assert(k>=0&&q.slots[k].state==DYN_FAILED&&no_bytes(&q.slots[k].result,sizeof(NxJob)));controls++;}
  q.last_id=UINT64_MAX;assert(!dyn_submit(&q,&x,0,reset,install,&s,&c));controls++;
 }
 printf("{\"panels\":%u,\"native_executor_batches\":%u,\"adverse_controls\":%u,\"status\":\"pass\",\"scope\":\"native C executor and simulated process callbacks, not guest ring3\"}\n",panels,batches,controls);
}
