// R37 complete KMB scan. Proposer is a conservative dependence screen;
// separate replay checks intersecting operators on the whole local basis.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
using namespace std;
using I=uint32_t;
using W=uint64_t;
constexpr I NONE=UINT32_MAX;
void require(bool ok,const char* msg){if(!ok)throw runtime_error(msg);}
I u32(const char*p){I x;memcpy(&x,p,4);return x;}
W u64(const char*p){W x;memcpy(&x,p,8);return x;}
struct Event{int op,base,k;array<int,3>q{};int depth;};
struct Source {
 int fd,nq,nb,depth=0; const char*p=nullptr; size_t size=0;
 array<const char*,12>sec{};array<W,12>len{};array<W,10>ofs{};
 W ops;
 Source(const char*path){
   fd=open(path,O_RDONLY);struct stat st{};require(fd>=0&&!fstat(fd,&st)&&st.st_size>=104,"input");size=st.st_size;
   p=(const char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);require(p!=MAP_FAILED&&u32(p+16)==2,"KMB version");
   nq=u32(p+20);nb=u32(p+24);int nr=u32(p+28);ops=u64(p+32);require(nq>0&&nq<1024&&nb>=0&&ops<UINT32_MAX,"limits");
   W off=104;for(int i=0;i<nr;i++){require(off+16<=size&&u64(p+off)==0,"register");W z=u64(p+off+8);require(z<=size-off-16,"register length");off+=16+z;}
   while(off<size){require(off+16<=size,"section");W k=u64(p+off),z=u64(p+off+8);require(k>=1&&k<=11&&!sec[k]&&z<=size-off-16,"section length");sec[k]=p+off+16;len[k]=z;off+=16+z;}
   for(int k=1;k<=11;k++)require(sec[k]!=nullptr,"missing section");require(len[1]==ops,"op count");
 }
 ~Source(){if(p&&p!=MAP_FAILED)munmap((void*)p,size);if(fd>=0)close(fd);}
 Event next(I i){
   Event e{};e.op=(unsigned char)sec[1][i];e.base=e.op&127;e.k=(e.base&48)/16;e.depth=depth;
   switch(e.base){case 0:case 1:case 6:case 16:case 17:case 32:case 33:case 34:case 48:case 49:case 50:case 64:case 65:case 66:case 80:break;
#ifdef AXIOM_GEO_RESET_BOUNDARY
   // Geometry windows explicitly stop at reset. Do not enable this in
   // the older general commuting-pair proposer, whose hazards omit reset.
   case 18:break;
#endif
   default:throw runtime_error("unknown opcode "+to_string(e.op)+" at "+to_string(i));}
   if(e.op&128){require(ofs[9]+4<=len[9]&&u32(sec[9]+ofs[9])<(I)nb,"guard bit");ofs[9]+=4;}
   if(e.op==129)++depth;
   else if(e.op==1){require(depth>0,"guard underflow");--depth;}
   else require(e.base!=1,"guard opcode");
   for(int j=0;j<e.k;j++){int s=e.k==1?7:e.k==2?5+j:2+j;require(ofs[s]+4<=len[s],"operand column");e.q[j]=u32(sec[s]+ofs[s]);ofs[s]+=4;require(e.q[j]>=0&&e.q[j]<nq,"qubit range");for(int l=0;l<j;l++)require(e.q[l]!=e.q[j],"duplicate qubit");}
   if(e.base&64){require(ofs[8]+4<=len[8]&&u32(sec[8]+ofs[8])<(I)nb,"classical bit");ofs[8]+=4;}
   return e;
 }
 void finish(){require(depth==0,"unbalanced guard");for(int j=2;j<=9;j++)require(ofs[j]==len[j],"trailing operands");}
};
bool diag(int b){return b==16||b==32||b==48;}
bool toggle(int b){return b==17||b==33||b==49;}
bool swapgate(int b){return b==34||b==50;}
bool unitary(int b){return diag(b)||toggle(b)||swapgate(b);}
void canonical(Event&e){
 if(diag(e.base)||e.base==34)sort(e.q.begin(),e.q.begin()+e.k);
 else if(e.base==49&&e.q[0]>e.q[1])swap(e.q[0],e.q[1]);
 else if(e.base==50&&e.q[1]>e.q[2])swap(e.q[1],e.q[2]);
}
W key(Event e){canonical(e);W v=e.base;for(int i=0;i<e.k;i++)v=(v<<10)|e.q[i];return v;}
struct Pair{I a,b;int op;array<int,3>q{};int k;};
struct Screen{
 vector<int64_t>touch,write,read,hard;
 Screen(int n):touch(n,-1),write(n,-1),read(n,-1),hard(n,-1){}
 int64_t hazard(const Event&e){
   int64_t m=-1;
   if(diag(e.base))for(int j=0;j<e.k;j++)m=max(m,write[e.q[j]]);
   if(toggle(e.base)){for(int j=0;j<e.k-1;j++)m=max(m,write[e.q[j]]);
     int t=e.q[e.k-1];m=max({m,read[t],hard[t]});}
   if(swapgate(e.base))for(int j=0;j<e.k;j++)m=max(m,touch[e.q[j]]);
   return m;
 }
 void update(const Event&e,I i){
   for(int j=0;j<e.k;j++)touch[e.q[j]]=i;
   if(diag(e.base)){for(int j=0;j<e.k;j++)read[e.q[j]]=i;}
   else if(toggle(e.base)){for(int j=0;j<e.k-1;j++)read[e.q[j]]=i;write[e.q[e.k-1]]=i;}
   else if(swapgate(e.base)||e.base==80){for(int j=0;j<e.k;j++)read[e.q[j]]=write[e.q[j]]=hard[e.q[j]]=i;}
 }
};
void propose(Source&s,const char*path){
 ofstream out(path);require(bool(out),"proof output");Screen m(s.nq);unordered_map<W,I>seen;seen.reserve(2000000);
 W pairs=0;for(I i=0;i<s.ops;i++){Event e=s.next(i);if(unitary(e.base)&&e.op==e.base&&!e.depth){
   W k=key(e);auto it=seen.find(k);
   if(it!=seen.end()&&m.hazard(e)<=it->second){
      canonical(e);out<<it->second<<"\t"<<i<<"\t"<<e.base<<"\t"<<e.k;
      for(int j=0;j<e.k;j++)out<<"\t"<<e.q[j];out<<"\n";++pairs;seen.erase(it);
   }else seen[k]=i;
 }m.update(e,i);}
 s.finish();require(bool(out),"write proof");cerr<<"proposed_pairs="<<pairs<<"\n";
}
// Exact local signed permutation simulator independent of proposer read/write rules.
pair<unsigned,bool> apply(int b,array<int,3>q,int k,unsigned x,bool sign){
 bool c=true;for(int j=0;j<k;j++)c&=((x>>q[j])&1u)!=0;
 if(diag(b))sign^=c;
 else if(toggle(b)){c=true;for(int j=0;j<k-1;j++)c&=((x>>q[j])&1u)!=0;if(c)x^=1u<<q[k-1];}
 else if(swapgate(b)){if(b==34||((x>>q[0])&1u)){
   int j=k-2,l=k-1;if(((x>>q[j])^(x>>q[l]))&1u)x^=(1u<<q[j])|(1u<<q[l]);}}
 else throw runtime_error("nonunitary local simulation");
 return {x,sign};
}
bool eqcheck(int a,int ka,int b,int kb,array<int,3>mapped,int n){
 array<int,3>q{0,1,2};
 for(unsigned x=0;x<(1u<<n);x++){
   auto y=apply(a,q,ka,x,false);auto ab=apply(b,mapped,kb,y.first,y.second);
   y=apply(b,mapped,kb,x,false);auto ba=apply(a,q,ka,y.first,y.second);
   if(ab!=ba)return false;
 }
 return true;
}
bool commutes(const Pair&a,const Event&b,unordered_map<W,bool>&cache){
 if(b.base==80)return false;require(unitary(b.base),"unsupported crossing");
 array<int,3>map{};int n=a.k;W h=(W(a.op)<<8)|b.base;
 for(int j=0;j<b.k;j++){int q=-1;for(int k=0;k<a.k;k++)if(b.q[j]==a.q[k])q=k;if(q<0)q=n++;map[j]=q;h=(h<<3)|q;}
 // Store arity in key to separate different packed lengths.
 h=(h<<2)|b.k;auto it=cache.find(h);if(it==cache.end())it=cache.emplace(h,eqcheck(a.op,a.k,b.base,b.k,map,n)).first;
 return it->second;
}
vector<Pair> readproof(const char*path,Source&s){
 ifstream in(path);require(bool(in),"proof open");vector<Pair>v;string line;
 while(getline(in,line)){
   Pair z{};istringstream row(line);require(bool(row>>z.a>>z.b>>z.op>>z.k),"proof fields");
   require(z.a<z.b&&z.b<s.ops&&unitary(z.op)&&z.k==(z.op&48)/16,"pair range/opcode");z.q={};
   for(int i=0;i<z.k;i++){require(bool(row>>z.q[i])&&z.q[i]>=0&&z.q[i]<s.nq,"pair qubit");for(int j=0;j<i;j++)require(z.q[i]!=z.q[j],"pair duplicate");}
   string trailing;require(!(row>>trailing)&&row.eof(),"proof trailing fields");v.push_back(z);
 }
 require(in.eof()&&!in.bad(),"proof parse");return v;
}
void verify(Source&s,const char*proof,const char*drops){
 auto v=readproof(proof,s);vector<pair<I,int>>edges;edges.reserve(2*v.size());
 for(int j=0;j<(int)v.size();j++){edges.emplace_back(v[j].a,j);edges.emplace_back(v[j].b,j);}
 sort(edges.begin(),edges.end());for(size_t i=1;i<edges.size();i++)require(edges[i].first!=edges[i-1].first,"duplicate endpoint");
 vector<vector<int>>active(s.nq);vector<I>seen(v.size(),NONE);unordered_map<W,bool>cache;W checks=0;size_t ec=0;
 for(I i=0;i<s.ops;i++){
   Event e=s.next(i);int id=-1;bool begin=false;
   if(ec<edges.size()&&edges[ec].first==i){id=edges[ec++].second;auto&p=v[id];begin=p.a==i;Event canon=e;canonical(canon);
     require(unitary(e.base)&&e.op==e.base&&!e.depth&&e.base==p.op&&e.k==p.k&&canon.q==p.q,"endpoint mismatch");
     if(!begin){for(int j=0;j<p.k;j++){auto&lst=active[p.q[j]];auto it=find(lst.begin(),lst.end(),id);require(it!=lst.end(),"missing active pair");*it=lst.back();lst.pop_back();}}
   }
   for(int j=0;j<e.k;j++)for(int k:active[e.q[j]])if(seen[k]!=i){seen[k]=i;++checks;require(commutes(v[k],e,cache),"noncommuting crossing");}
   if(id>=0&&begin)for(int j=0;j<v[id].k;j++)active[v[id].q[j]].push_back(id);
 }
 s.finish();require(ec==edges.size(),"unvisited endpoints");for(auto&x:active)require(x.empty(),"unclosed pairs");
 ofstream out(drops);require(bool(out),"drop output");array<W,128>counts{};
 for(auto [i,id]:edges){out<<i<<"\t"<<v[id].op<<"\n";++counts[v[id].op];}
 require(bool(out),"write drops");cerr<<"{\"pairs\":"<<v.size()<<",\"exact_intersections\":"<<checks<<",\"local_truth_tables\":"<<cache.size()<<",\"removed_by_opcode\":{";
 bool first=true;for(int i=0;i<128;i++)if(counts[i]){if(!first)cerr<<",";first=false;cerr<<"\""<<i<<"\":"<<counts[i];}cerr<<"}}\n";
}
int main(int argc,char**argv){
 try{require(argc==4||argc==5,"proposal: propose SOURCE PROOF; verify: verify SOURCE PROOF DROPS");Source s(argv[2]);string mode=argv[1];
 if(mode=="propose"&&argc==4)propose(s,argv[3]);else if(mode=="verify"&&argc==5)verify(s,argv[3],argv[4]);else throw runtime_error("mode");
 }catch(const exception&e){cerr<<e.what()<<"\n";return 1;}return 0;
}
