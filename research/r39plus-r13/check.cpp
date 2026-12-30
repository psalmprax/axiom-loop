#define main archived_main
#include "../width/parser_snapshot.cpp"
#undef main
#include <unordered_map>
struct R{int op,bit,cond;array<int,3>q;int k;};
R read(Source&s,I i){
 auto e=s.next(i);return {e.op,e.base&64?int(u32(s.sec[8]+s.ofs[8]-4)):-1,e.op&128?int(u32(s.sec[9]+s.ofs[9]-4)):-1,e.q,e.k};
}
struct Scope{int truth;bool keep;unordered_map<int,uint8_t>entry;};
int main(int argc,char**argv){try{
 require(argc==3,"source candidate");Source in(argv[1]),out(argv[2]);require(in.nq==out.nq&&in.nb==out.nb,"width");
 W a=104,b=104;int nr=u32(in.p+28);require(nr==(int)u32(out.p+28),"register count");vector<uint8_t>possible(in.nb,1);
 for(int i=0;i<nr;i++){W len=u64(in.p+a+8);require(len==u64(out.p+b+8)&&!memcmp(in.p+a,out.p+b,len+16),"same register");const char*r=in.p+a+16;I n=u32(r),k=u32(r+4);
  for(I j=0;j<k;j++){I bit=u32(r+8+n+4*j);if(!(bit>>31))possible[bit]=3;}a+=16+len;b+=16+len;
 }
 // Independent pure-scope test: count quantum/phase events between entry and exit.
 vector<uint8_t>pure(in.ops);vector<pair<I,W>>qstack;W nonclass=0;
 for(I i=0;i<in.ops;i++){auto r=read(in,i);int x=r.op&127;
  if(r.op==129)qstack.emplace_back(i,nonclass);
  else if(r.op==1){auto [j,n]=qstack.back();qstack.pop_back();pure[j]=(n==nonclass);}
  else if(!(x==64||x==65||x==66))++nonclass;
 }in.finish();require(qstack.empty(),"scope prepass");in.ofs.fill(0);in.depth=0;
 vector<Scope>stk;I j=0;W drop=0,rewritten=0,meas=0,quantum=0,join=0;
 auto verify=[&](R expected){require(j<out.ops,"short candidate");R got=read(out,j++);
   require(got.op==expected.op&&got.bit==expected.bit&&got.cond==expected.cond&&got.k==expected.k&&got.q==expected.q,"candidate instruction mismatch");
 };
 auto update=[&](int bit,uint8_t x){if(possible[bit]==x)return;
   for(auto &s:stk)if(s.truth==3)s.entry.try_emplace(bit,possible[bit]);
   possible[bit]=x;
 };
 for(I i=0;i<in.ops;i++){
  R r=read(in,i);int x=r.op&127;
  bool unreachable=!stk.empty()&&stk.back().truth==1;
  if(r.op==129){int truth=unreachable?1:possible[r.cond];bool keep=!pure[i]||truth==3;stk.push_back({truth,keep,{}});if(keep)verify(r);else ++drop;continue;}
  if(r.op==1){Scope f=move(stk.back());stk.pop_back();
   if(f.truth==3)for(auto [bit,old]:f.entry){uint8_t v=old|possible[bit];if(v!=possible[bit]){update(bit,v);++join;}}
   if(f.keep)verify(r);else ++drop;continue;
  }
  int condition=unreachable?1:r.cond<0?2:possible[r.cond];
  if(x==64||x==65||x==66){
   if(condition==1){++drop;continue;}
   uint8_t old=possible[r.bit];uint8_t changed=x==64?1:x==65?2:((old&1)<<1)|((old&2)>>1);
   if(x!=66&&(old==(x==64?1:2))){++drop;continue;}
   if(condition==2&&r.cond>=0){r.op=x;r.cond=-1;++rewritten;}
   update(r.bit,condition==3?(old|changed):changed);verify(r);continue;
  }
  ++quantum;verify(r);if(x==80){++meas;if(condition!=1)update(r.bit,3);}
 }
 in.finish();out.finish();require(stk.empty()&&j==out.ops,"extra candidate event");
 for(int k=10;k<=11;k++)require(in.len[k]==out.len[k]&&!memcmp(in.sec[k],out.sec[k],in.len[k]),"opaque section changed");
 require(in.ops-out.ops==drop,"deletion count");
 cout<<"{\"verified\":true,\"source_ops\":"<<in.ops<<",\"candidate_ops\":"<<out.ops<<",\"proved_deletions\":"<<drop<<",\"proved_guard_rewrites\":"<<rewritten<<",\"identical_quantum_events\":"<<quantum<<",\"identical_measurement_order\":"<<meas<<",\"registers_and_opaque_sections_exact\":true,\"joins\":"<<join<<"}\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
