// Exact six-input, 64-value XAG omission/refeed search.
// Each AND adds a vector to the Boolean-function span; for a proposed omitted
// gate solve a * b = target modulo the currently available span, choosing
// a from the declared finite candidate set and solving b exactly by GF(2)
// elimination. This is a gate-network screen, not proof of global optimality.
#include <cstdint>
#include <vector>
#include <array>
#include <iostream>
#include <fstream>
#include <algorithm>
#include <random>
#include <limits>
#include <stdexcept>
using U=uint64_t; using V=std::vector<U>;
static int hi(U a){return 63-__builtin_clzll(a);}
struct Basis{
 std::array<U,64> row{},mask{};
 std::pair<U,U> reduce(U v,U c=0)const {for(int k=63;k>=0;k--)if(row[k]&&(v>>k&1)){v^=row[k];c^=mask[k];}return {v,c};}
 bool add(U v,U c){auto z=reduce(v,c);if(!z.first)return false;int k=hi(z.first);row[k]=z.first;mask[k]=z.second;return true;}
};
static U combine(const V& vals,U m){U a=0;while(m){int i=__builtin_ctzll(m);m&=m-1;if(i>=int(vals.size()))throw std::runtime_error("mask range");a^=vals[i];}return a;}
static Basis basis(const V& v){Basis b;for(size_t i=0;i<v.size();i++)b.add(v[i],U(1)<<i);return b;}
struct Gate{U a,b;};
struct Net{std::vector<Gate> g;V out;};
static V input(){V v{~U(0)};for(int j=0;j<6;j++){U a=0;for(int x=0;x<64;x++)if(x>>j&1)a|=U(1)<<x;v.push_back(a);}return v;}
static V values(const Net& n){V v=input();for(auto g:n.g)v.push_back(combine(v,g.a)&combine(v,g.b));return v;}
struct Result{bool ok=false;U a=0,b=0;U probes=0;bool exhaustive=false;};
static Result find(const V& known,const Basis& B,U target,U pref1,U pref2,std::mt19937_64& rng,U cap){
 int n=known.size();auto goal=B.reduce(target).first;if(!goal)throw std::runtime_error("redundant");
 Result r;U max=(U(1)<<n)-1; r.exhaustive=max<=cap;
 // Lookup reduced residue of any target-product in S; retain witnesses.
 std::array<U,8*256> lut{};
 for(int block=0;block<8;block++) for(int val=1;val<256;val++){
    int bit=__builtin_ctz((unsigned)val);
    lut[block*256+val]=lut[block*256+(val&(val-1))]^B.reduce(U(1)<<(block*8+bit)).first;
 }
 auto reduced=[&](U x){U z=0;for(int i=0;i<8;i++)z^=lut[i*256+((x>>(8*i))&255)];return z;};
 auto probe=[&](U lm){
   if(!lm)return false;
   r.probes++;U a=combine(known,lm);if(!a)return false;
   Basis K;for(int j=0;j<n;j++)K.add(reduced(a&known[j]),U(1)<<j);
   auto z=K.reduce(goal);if(z.first)return false;
   U b=z.second;if(B.reduce((a&combine(known,b))^target).first)throw std::runtime_error("invalid exact kernel");
   r.ok=true;r.a=lm;r.b=b;return true;
 };
 // Preferred original factors, independently resolved in current span.
 for(U u:{pref1,pref2}){auto z=B.reduce(u);if(!z.first && z.second&&probe(z.second))return r;}
 if(max<=cap){for(U a=1;a<=max;a++)if(probe(a))return r;return r;}
 for(int i=0;i<n;i++)if(probe(U(1)<<i))return r;
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++)if(probe((U(1)<<i)|(U(1)<<j)))return r;
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++)for(int k=j+1;k<n;k++)if(probe((U(1)<<i)|(U(1)<<j)|(U(1)<<k)))return r;
 for(U i=r.probes;i<cap;i++)if(probe(1+(rng()%max)))return r;
 return r;
}
struct Attempt{bool ok;Net net;int failed;U probes;U exhaustive_calls;};
static Attempt omit(const Net& root,int skip,U seed,U cap){
 V original=values(root),known=input();Basis B=basis(known);Net net;
 std::mt19937_64 rng(seed);U probes=0,exhaustive=0;
 for(int i=0;i<int(root.g.size());i++){
  if(i==skip)continue;U t=original[7+i];if(!B.reduce(t).first)continue;
  // Preserve actual original operand truth values when still available.
  V oldprefix(original.begin(),original.begin()+7+i);
  auto g=root.g[i];auto r=find(known,B,t,combine(oldprefix,g.a),combine(oldprefix,g.b),rng,cap);
  probes+=r.probes;exhaustive+=r.exhaustive;
  if(!r.ok)return {false,{},i,probes,exhaustive};
  U found=combine(known,r.a)&combine(known,r.b);
  net.g.push_back({r.a,r.b});B.add(found,U(1)<<known.size());known.push_back(found);
  if(B.reduce(t).first)throw std::runtime_error("target not recovered");
 }
 for(U m:root.out){U t=combine(original,m);auto z=B.reduce(t);if(z.first)return {false,{},-2,probes,exhaustive};net.out.push_back(z.second);}
 if(net.g.size()>=root.g.size())return {false,{},-3,probes,exhaustive};
 return {true,net,-1,probes,exhaustive};
}
static void emit(std::ostream& f,const Net& n){
 f<<"{\"gates\":[";for(size_t i=0;i<n.g.size();i++){if(i)f<<",";f<<"["<<n.g[i].a<<","<<n.g[i].b<<"]";}f<<"],\"output_masks\":[";
 for(size_t i=0;i<n.out.size();i++){if(i)f<<",";f<<n.out[i];}f<<"]}";
}
int main(int argc,char**argv){try{
 if(argc!=4)throw std::runtime_error("SOURCE OUTPUT CAP");
 std::ifstream in(argv[1]);size_t n,k;in>>n>>k;Net root;for(size_t i=0;i<n;i++){Gate g;in>>g.a>>g.b;root.g.push_back(g);}for(size_t i=0;i<k;i++){U m;in>>m;root.out.push_back(m);}
 U cap=std::stoull(argv[3]);Net best=root;std::ofstream f(argv[2]);f<<"{\"baseline_and\":"<<n<<",\"cap\":"<<cap<<",\"rounds\":[";bool first=true;int r=0,stalls=0;U total=0;
 while(stalls<2){
  r++;bool accept=false;int before=best.g.size();U probes=0,exact=0;int tested=0;
  for(int skip=0;skip<before;skip++){
   auto a=omit(best,skip,541000+U(1009*r+skip),cap);probes+=a.probes;exact+=a.exhaustive_calls;tested++;
   if(a.ok){best=a.net;accept=true;break;}
  }
  total+=probes;if(!first)f<<",";first=false;
  f<<"{\"round\":"<<r<<",\"before\":"<<before<<",\"after\":"<<best.g.size()<<",\"accepted\":"<<(accept?"true":"false")<<",\"omissions_tested\":"<<tested<<",\"left_probes\":"<<probes<<",\"exhaustive_calls\":"<<exact<<"}";f.flush();
  std::cerr<<"round "<<r<<" "<<before<<" -> "<<best.g.size()<<" probes "<<probes<<"\n";
  stalls=accept?0:stalls+1;
 }
 f<<"],\"total_probes\":"<<total<<",\"final_and\":"<<best.g.size()<<",\"scope\":\"bounded left directions; exact right kernels; not global rank\",\"final\":";emit(f,best);f<<"}\n";
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
