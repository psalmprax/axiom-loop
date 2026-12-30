#define main archived_main
#include "../width/parser_snapshot.cpp"
#undef main
#include <filesystem>
struct Sc{I push;bool pure=true;};
struct Frame{int mode;bool emit;vector<pair<I,uint8_t>> before;};
int main(int argc,char**argv){try{
 require(argc==3,"source output-prefix");Source s(argv[1]);string dst=argv[2];
 // Determine scopes containing only classical writes/guards. NEG and any
 // quantum event block removal of that scope, including HMR RNG identity.
 vector<uint8_t>pure(s.ops);vector<Sc>stack;
 for(I i=0;i<s.ops;i++){auto e=s.next(i);
   if(e.op==129){stack.push_back({i});continue;}
   if(e.op==1){require(!stack.empty(),"pop");auto a=stack.back();stack.pop_back();pure[a.push]=a.pure;if(!stack.empty()&&!a.pure)stack.back().pure=false;continue;}
   bool classical=e.base==64||e.base==65||e.base==66;
   if(!classical&&!stack.empty())stack.back().pure=false;
 }
 s.finish();s.ofs.fill(0);s.depth=0;
 vector<uint8_t>v(s.nb,0),reg(s.nb,0); // convention: all unregistered scratch starts zero
 W off=104;for(I i=0;i<u32(s.p+28);i++){W n=u64(s.p+off+8);const char*r=s.p+off+16;I a=u32(r),k=u32(r+4);require(8ull+a+4ull*k==n,"register");
  for(I j=0;j<k;j++){I b=u32(r+8+a+4*j);if(!(b>>31)){require(b<(I)s.nb,"class data");v[b]=2;reg[b]=1;}}off+=16+n;
 }
 vector<Frame>frames; W dead_scope=0,true_scope=0,dead_gate=0,known_noop=0,repr=0,kept=0,cb=0,cg=0,quant=0,hmr=0,join=0;
 ofstream o(dst+".op",ios::binary),b(dst+".bit",ios::binary),g(dst+".guard",ios::binary);require(o&&b&&g,"out");
 auto set=[&](I q,uint8_t x){if(v[q]==x)return;
   for(auto &f:frames)if(f.mode==2){bool seen=false;for(auto a:f.before)if(a.first==q){seen=true;break;}if(!seen)f.before.push_back({q,v[q]});}
   v[q]=x;
 };
 auto emit=[&](int op,int bit,int guard){uint8_t x=op;o.write((char*)&x,1);++kept;
  if(op&64){require(bit>=0,"bit");I y=bit;b.write((char*)&y,4);++cb;}
  if(op&128){require(guard>=0,"guard");I y=guard;g.write((char*)&y,4);++cg;}
 };
 for(I i=0;i<s.ops;i++){
   W a=s.ofs[8],c=s.ofs[9];auto e=s.next(i);
   int bit=e.base&64?u32(s.sec[8]+a):-1,guard=e.op&128?u32(s.sec[9]+c):-1;
   bool parent=!frames.empty()&&frames.back().mode==0;
   if(e.op==129){
     int mode=parent?0:v[guard];bool keep=!pure[i]||mode==2;
     if(!keep){if(mode==0)++dead_scope;else ++true_scope;}
     if(keep)emit(e.op,bit,guard);frames.push_back({mode,keep,{}});continue;
   }
   if(e.op==1){
     auto f=move(frames.back());frames.pop_back();
     if(f.mode==2)for(auto [k,old]:f.before)if(v[k]!=old){set(k,2);++join;}
     if(f.emit)emit(e.op,bit,guard);continue;
   }
   bool classical=e.base==64||e.base==65||e.base==66;
   if(classical){
     if(parent||guard>=0&&v[guard]==0){++dead_gate;continue;}
     uint8_t prev=v[bit],next=e.base==64?0:e.base==65?1:prev==2?2:prev^1;
     // Unknown toggle changes value even if abstract state remains unknown.
     bool noop=e.base!=66&&prev==next&&prev!=2;
     if(noop){++known_noop;continue;}
     int op=e.op;
     if(guard>=0&&v[guard]==1){op=e.base;guard=-1;++repr;}
     if(guard>=0)next=(prev==next)?prev:2;
     set(bit,next);emit(op,bit,guard);continue;
   }
   // Retain every original quantum event and its direct condition exactly.
   ++quant;if(e.base==80){++hmr;if(!parent&&(guard<0||v[guard]!=0))set(bit,2);}
   emit(e.op,bit,guard);
 }
 s.finish();require(frames.empty(),"frames");o.close();b.close();g.close();
 cout<<"{\"source_ops\":"<<s.ops<<",\"new_ops\":"<<kept<<",\"bit_operands\":"<<cb<<",\"guard_operands\":"<<cg<<",\"false_classical_scopes_removed\":"<<dead_scope<<",\"true_classical_scopes_removed\":"<<true_scope<<",\"classical_never_executed\":"<<dead_gate<<",\"classical_known_noops\":"<<known_noop<<",\"classical_direct_to_unconditional\":"<<repr<<",\"quantum_events_retained\":"<<quant<<",\"HMR_retained\":"<<hmr<<",\"conservative_joins\":"<<join<<"}\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
