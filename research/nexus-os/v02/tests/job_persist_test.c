/* Independent compiler/user execution and cold-store/fault simulation. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "job_persist.h"
typedef struct {uint32_t width,ngates,original_ngates,rewrites;uint64_t copies;NxGate gates[NX_MAX_GATES];} Compiled;
int nx_compile_nq(const uint8_t*,uint32_t,Compiled*,uint32_t);
typedef struct {uint8_t raw[204*512];unsigned calls,fail,mode,writes,replays;} Disk;
static const uint8_t identity[32]={12,34,56};
static NxJpStore a,b;static Disk disk,baseline;
static int d_read(uint32_t l,uint8_t*p,void*v){Disk*d=v;assert(l>=NXJP_FIRST&&l<=NXJP_LAST);d->calls++;if(d->mode==1&&d->calls==d->fail)return 0;memcpy(p,d->raw+l*512,512);return !(d->mode==2&&d->calls==d->fail);}
static int d_write(uint32_t l,const uint8_t*p,void*v){Disk*d=v;assert(l>=NXJP_FIRST&&l<=NXJP_LAST);d->calls++;d->writes++;if(d->mode==1&&d->calls==d->fail)return 0;if(d->mode==3&&d->calls==d->fail){memcpy(d->raw+l*512,p,211);return 0;}memcpy(d->raw+l*512,p,512);return !(d->mode==2&&d->calls==d->fail);}
static int d_flush(void*v){Disk*d=v;d->calls++;return !((d->mode==1||d->mode==2)&&d->calls==d->fail);}
static NxJpIO io={d_read,d_write,d_flush,&disk};
static int compile(const uint8_t*s,unsigned n,NxJob*out){
 Compiled c;if(nx_compile_nq(s,n,&c,0)||c.width>5)return 0;
 NxJob j={.abi=NX_ABI,.width=c.width,.ngates=c.ngates,.target=c.copies?c.copies:4096,.seed=42,.rng=42,.hash=UINT64_C(14695981039346656037)};
 memcpy(j.gates,c.gates,sizeof(j.gates));*out=j;return jp_initial(out);
}
static int replay(unsigned k,const NxJpSlot*s,void*v){(void)k;Disk*d=v;NxJob j;if(!compile(s->source,s->source_len,&j)||memcmp(&j,&s->initial,sizeof(j)))return 0;
 while(j.done<s->progress.done){if(!nx_step(&j)||j.done>s->progress.done)return 0;d->replays++;}
 return !memcmp(&j,&s->progress,sizeof(j));
}
static int mount(NxJpStore*s){memset(s,0,sizeof(*s));disk.fail=disk.mode=disk.calls=0;return jp_mount(s,&io,identity,replay,&disk);}
static void pristine(void){memset(&disk,0,sizeof disk);memset(disk.raw,0xab,sizeof disk.raw);memset(disk.raw+NXJP_FIRST*512,0,(NXJP_LAST-NXJP_FIRST+1)*512);memset(&a,0,sizeof a);assert(jp_format(&a,&io,identity,replay,&disk)==1);}
static void outside(void){for(unsigned i=0;i<NXJP_FIRST*512;i++)assert(disk.raw[i]==0xab);for(unsigned i=(NXJP_LAST+1)*512;i<sizeof(disk.raw);i++)assert(disk.raw[i]==0xab);}
static const char src1[]="quantum fn sample()->bits[2]{ q=qubits[2](); H(q[0]); CX(q[0],q[1]); return measure(q);}";
/* DSL independent preparations syntax is optional; use real long-copy source. */
static const char src2[]="quantum fn long()->bits[2]{ q=qubits[2](); X(q[1]); CX(q[0],q[1]); return measure(q);}";
static void submit(NxJpStore*s,unsigned k,const char*src,const char*path,unsigned volume){
 NxJob j;assert(compile((const uint8_t*)src,strlen(src),&j));assert(jp_prepare_submit(s,k,volume,(const uint8_t*)path,strlen(path),(const uint8_t*)src,strlen(src),&j));assert(jp_commit(s,&io)==1);
}
static void step(NxJpStore*s,unsigned k){NxJob j=s->active.slots[k].progress;assert(nx_step(&j));assert(jp_prepare_step(s,k,&j,1)&&jp_commit(s,&io)==1);}
int main(void){
 unsigned panels=0,cuts=0,neg=0;
 pristine();assert(mount(&b)==1&&b.active.last_id==0);assert(jp_format(&a,&io,identity,replay,&disk)==NXJP_CORRUPT);assert(mount(&a)==1);
 submit(&a,0,src1,"/flat.nq",0);submit(&a,1,src2,"/dir/file.nq",1);
 assert(jp_available(&a)<0);assert(mount(&b)==1&&b.active.last_id==2&&b.active.slots[0].state==NXJP_READY);
 step(&b,0);assert(mount(&a)==1&&a.active.slots[0].state==NXJP_DONE);
 assert(jp_prepare_cancel(&a,1)&&jp_commit(&a,&io)==1);assert(mount(&b)==1&&b.active.slots[1].state==NXJP_CANCELLED);
 submit(&b,0,src1,"/new.nq",0);assert(b.active.last_id==3&&jp_find(&b,1)==-1&&jp_find(&b,2)==1);outside();panels+=3;
 /* Actual compiler/source and deterministic native executor matching fresh cold replay. */
 for(unsigned i=0;i<64;i++){
  pristine();char src[160];snprintf(src,sizeof src,"quantum fn q()->bits[2]{ q=qubits[2](); %s(q[%u]); CX(q[0],q[1]); return measure(q);}",i%2?"H":"X",i%2);
  submit(&a,0,src,"/q.nq",0);step(&a,0);assert(mount(&b)==1);NxJob reference=b.active.slots[0].initial;while(reference.done<reference.target)assert(nx_step(&reference));assert(!memcmp(&reference,&b.active.slots[0].progress,sizeof reference));outside();panels++;
 }
 /* Actual long jobs: cold checkpoint mid-batch sequence and resume. */
 const char longsrc[]="quantum fn long(){ q=qubits[2](); H(q[0]); CX(q[0],q[1]); e=repeat_independent(q,copies=10003); execute_stream(e); }";
 const char longsrc2[]="quantum fn long2(){ q=qubits[2](); X(q[1]); e=repeat_independent(q,copies=12001); execute_stream(e); }";
 pristine();char longpath[81];memset(longpath,'x',sizeof(longpath));longpath[0]='/';longpath[80]=0;
 submit(&a,0,longsrc,longpath,2);submit(&a,1,longsrc2,"/dir/file.nq",2);
 step(&a,0);step(&a,1);assert(a.active.slots[0].progress.done==4096&&a.active.slots[1].progress.done==4096);
 unsigned rb=disk.replays;assert(mount(&b)==1&&disk.replays==rb+2);
 assert(b.active.slots[0].progress.done==4096&&b.active.slots[1].progress.done==4096);
 while(b.active.slots[0].state==NXJP_READY||b.active.slots[1].state==NXJP_READY){
  for(unsigned k=0;k<2;k++)if(b.active.slots[k].state==NXJP_READY)step(&b,k);
 }
 assert(mount(&a)==1);
 for(unsigned k=0;k<2;k++){NxJob ref=a.active.slots[k].initial;while(ref.done<ref.target)assert(nx_step(&ref));assert(!memcmp(&ref,&a.active.slots[k].progress,sizeof ref));}
 panels+=2;
 pristine();submit(&a,0,longsrc,"/long.nq",0);step(&a,0);assert(jp_prepare_cancel(&a,0)&&jp_commit(&a,&io)==1);
 assert(mount(&b)==1&&b.active.slots[0].state==NXJP_CANCELLED&&b.active.slots[0].progress.done==4096);panels++;

 pristine();submit(&a,0,src1,"/q.nq",0);baseline=disk;
 NxJpPayload before=a.active;NxJob j=before.slots[0].progress;assert(nx_step(&j));assert(jp_prepare_step(&a,0,&j,1));NxJpPayload after=a.work;
 for(unsigned mode=1;mode<=3;mode++)for(unsigned at=1;at<=36;at++){
  if(mode==3&&at>16&&at!=18)continue;
  disk=baseline;assert(mount(&a)==1);assert(jp_prepare_step(&a,0,&j,1));disk.calls=0;disk.mode=mode;disk.fail=at;
  (void)jp_commit(&a,&io);assert(mount(&b)==1);
  assert(!memcmp(&b.active,&before,sizeof before)||!memcmp(&b.active,&after,sizeof after));outside();cuts++;
 }
 /* Commit fault schedules for admission and cancellation too. */
 for(unsigned phase=0;phase<2;phase++){
  pristine();if(phase)submit(&a,0,src1,"/cancel.nq",0);
  baseline=disk;before=a.active;
  NxJob initial;assert(compile((const uint8_t*)src1,strlen(src1),&initial));
  if(phase)assert(jp_prepare_cancel(&a,0));else assert(jp_prepare_submit(&a,0,0,(const uint8_t*)"/admit.nq",9,(const uint8_t*)src1,strlen(src1),&initial));
  after=a.work;
  for(unsigned mode=1;mode<=3;mode++)for(unsigned at=1;at<=36;at++){
   if(mode==3&&at>16&&at!=18)continue;
   disk=baseline;assert(mount(&a)==1);
   if(phase)assert(jp_prepare_cancel(&a,0));else assert(jp_prepare_submit(&a,0,0,(const uint8_t*)"/admit.nq",9,(const uint8_t*)src1,strlen(src1),&initial));
   disk.calls=0;disk.mode=mode;disk.fail=at;(void)jp_commit(&a,&io);assert(mount(&b)==1);
   assert(!memcmp(&b.active,&before,sizeof before)||!memcmp(&b.active,&after,sizeof after));outside();cuts++;
  }
 }
 pristine();submit(&a,0,src1,"/q.nq",0);baseline=disk;step(&a,0);assert(mount(&b)==1&&b.active.slots[0].state==NXJP_DONE);
 unsigned latest=b.bank;uint32_t l=NXJP_FIRST+latest*(NXJP_SECTORS+1u);NxJpPayload bad=b.active;
 bad.slots[0].progress.hash^=1;memcpy(disk.raw+(l+1)*512,&bad,sizeof bad);NxJpHeader h;memcpy(&h,disk.raw+l*512,sizeof h);h.payload_crc=jp_crc(&bad,sizeof bad);h.header_crc=0;h.header_crc=jp_crc(&h,sizeof h);memcpy(disk.raw+l*512,&h,sizeof h);
 unsigned writes=disk.writes;assert(mount(&a)==NXJP_STALE&&!a.mounted&&disk.writes==writes);neg++;
 for(unsigned variant=0;variant<2;variant++){
  disk=baseline;assert(mount(&a)==1);step(&a,0);assert(mount(&b)==1);latest=b.bank;l=NXJP_FIRST+latest*(NXJP_SECTORS+1u);bad=b.active;
  if(!variant){bad.slots[0].source[0]='!';bad.slots[0].source_hash=jp_hash(bad.slots[0].source,bad.slots[0].source_len);}
  else bad.last_id+=1;
  memcpy(disk.raw+(l+1)*512,&bad,sizeof bad);memcpy(&h,disk.raw+l*512,sizeof h);h.payload_crc=jp_crc(&bad,sizeof bad);h.header_crc=0;h.header_crc=jp_crc(&h,sizeof h);memcpy(disk.raw+l*512,&h,sizeof h);
  writes=disk.writes;assert(mount(&a)==NXJP_STALE&&!a.mounted&&disk.writes==writes);neg++;
 }
 disk=baseline;assert(mount(&a)==1);uint8_t wrong[32]={1};assert(jp_mount(&b,&io,wrong,replay,&disk)==NXJP_STALE&&!b.mounted);neg++;
 assert(!jp_prepare_submit(&a,1,1,(const uint8_t*)"/x/.nexus-opt",13,(const uint8_t*)src1,strlen(src1),&a.active.slots[0].initial));neg++;
 assert(!jp_prepare_cancel(&a,1));neg++;
 printf("{\"status\":\"pass\",\"exact_panels\":%u,\"fault_cuts\":%u,\"negative_controls\":%u,\"scope\":\"actual Rust compiler and native C executor, simulated cold block banks\"}\n",panels,cuts,neg);return 0;
}
