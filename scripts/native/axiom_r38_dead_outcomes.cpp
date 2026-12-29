// Screen dead measured outcomes whose only read exactly cancels the phase.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <map>
struct Trial{I hmr,correction=NONE; int q,c1,c2; bool used=false,ok=true;};
int main(int argc,char**argv){try{
 require(argc==3,"source selected HMR endpoints");Source s(argv[1]);ifstream in(argv[2]);require(bool(in),"endpoints");map<I,Trial> proposals;I h;int q,a,b;
 while(in>>h>>q>>a>>b){require(h<s.ops&&a!=b&&a!=q&&b!=q,"candidate endpoint");require(proposals.emplace(h,Trial{h,NONE,q,a,b}).second,"duplicate HMR");}
 vector<int> registered(s.nb,0);W off=104;for(int z=0;z<(int)u32(s.p+28);z++){W len=u64(s.p+off+8);require(u64(s.p+off)==0&&len>=8,"register framing");const char*p=s.p+off+16;I sl=u32(p),nv=u32(p+4);require(8+W(sl)+4*W(nv)==len,"register size");for(I j=0;j<nv;j++){I w=u32(p+8+sl+4*j);if(!(w>>31)){require(w<(I)s.nb,"classical register bounds");registered[w]=1;}}off+=16+len;}
 vector<Trial*> active(s.nb,nullptr);vector<int64_t> last(s.nq,-1);size_t accepted=0;
 auto close=[&](int bit){auto t=active[bit];if(t&&t->ok&&t->used){cout<<t->hmr<<'\t'<<t->correction<<'\t'<<bit<<'\n';accepted++;}active[bit]=nullptr;};
 for(I i=0;i<s.ops;i++){
   W bo=s.ofs[8],co=s.ofs[9];Event e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,guard=e.op&128?u32(s.sec[9]+co):-1;
   if(guard>=0&&active[guard]){auto t=active[guard];if(t->used||e.op!=160||e.depth||!((e.q[0]==t->c1&&e.q[1]==t->c2)||(e.q[1]==t->c1&&e.q[0]==t->c2))||last[t->c1]>t->hmr||last[t->c2]>t->hmr)t->ok=false;else{t->used=true;t->correction=i;}}
   if(cl>=0&&active[cl]){
     if(!e.depth&&e.op==e.base&&(e.base==64||e.base==65||e.base==80))close(cl);
     else active[cl]->ok=false;
   }
   auto it=proposals.find(i);if(it!=proposals.end()){
      auto&t=it->second;require(e.op==80&&!e.depth&&e.q[0]==t.q,"source HMR mismatch");
      if(!registered[cl])active[cl]=&t;
   }
   if(e.base==17||e.base==33||e.base==49||e.base==80)last[e.q[e.k-1]]=i;
   else if(e.base==34||e.base==50)for(int j=e.k-2;j<e.k;j++)last[e.q[j]]=i;
 }
 s.finish();for(int bit=0;bit<s.nb;bit++)close(bit);
 cerr<<"admitted="<<accepted<<" of "<<proposals.size()<<"\n";
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
