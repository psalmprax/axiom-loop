// Evaluate the existing scoped max-plus depth directly on a proposed window
// overlay. No binary emitted. This is a cost screen; exact gate semantics and
// literal source equality are still independently checked by the splicer.
#define main archived_depth_main
#include "axiom_ir_r4_reaction_depth.cpp"
#undef main
#define AXIOM_GEO_RESET_BOUNDARY
#define require stream_require
#define main archived_pairs_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#undef require
struct Window{I a,b;vector<Event> gates;};
int main(int argc,char**argv){try{
 require(argc==3||argc==5,"SOURCE OVERLAY [OMIT_BEGIN OMIT_END]");
 Source src(argv[1]);require(src.len[10]==0&&src.len[11]==8&&u64(src.sec[11])==0,"unsupported metadata");
 ifstream f(argv[2]);require(bool(f),"overlay open");vector<Window>w;string l;
 while(getline(f,l)){
  istringstream row(l);
  if(l.empty())throw runtime_error("blank row");
  if(l[0]=='W'){char c;Window z{};require(bool(row>>c>>z.a>>z.b)&&z.a<z.b&&z.b<=src.ops,"window range");require(w.empty()||w.back().b<=z.a,"overlap");w.push_back(move(z));}
  else {require(!w.empty(),"operation without window");Event e{};require(bool(row>>e.op),"opcode");
   require(e.op==17||e.op==33||e.op==34||e.op==49,"unsupported candidate gate");e.k=(e.op&48)/16;
   for(int i=0;i<e.k;i++){require(bool(row>>e.q[i])&&e.q[i]>=0&&e.q[i]<src.nq,"wire");for(int j=0;j<i;j++)require(e.q[j]!=e.q[i],"aliased gate");}
   string s;require(!(row>>s),"trailing operand");w.back().gates.push_back(e);}
 }
 size_t lo=w.size(),hi=w.size();if(argc==5){lo=stoull(argv[3]);hi=stoull(argv[4]);require(lo<=hi&&hi<=w.size(),"omit interval");}
 Depth d(src.nq,src.nb);size_t k=0;uint64_t used=0,deleted=0;int scope=-1;
 auto apply=[&](Event e,U b,U c){array<U,3> q{};for(int j=0;j<e.k;j++)q[j]=e.q[j];if(e.op==129)d.push(c);else d.apply(e.op,q,b,c,false);};
 for(I i=0;i<src.ops;i++){
  auto e=src.next(i);U b=e.base&64?u32(src.sec[8]+src.ofs[8]-4):0,c=e.op&128?u32(src.sec[9]+src.ofs[9]-4):0;
  if(k<w.size()&&i>=w[k].a&&i<w[k].b){
   if(i==w[k].a)scope=e.depth;
   require(e.op==e.base&&(e.base==17||e.base==33||e.base==34||e.base==49)&&e.depth==scope,"source window boundary");
   if(k>=lo&&k<hi)apply(e,b,c);
   if(i+1==w[k].b){
    if(k<lo||k>=hi){for(auto x:w[k].gates)apply(x,0,0);used++;require(w[k].gates.size()<w[k].b-w[k].a,"cost");deleted+=w[k].b-w[k].a-w[k].gates.size();}
    k++;
   }
  }else apply(e,b,c);
 }
 src.finish();require(k==w.size(),"not all windows visited");require(d.guard.size()==1,"guard");
 cout<<d.result()<<" "<<used<<" "<<deleted<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
