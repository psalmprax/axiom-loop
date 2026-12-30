// Exact affine-frame graph for reversible half-word multiplication on the
// 36 reachable (word, inverse-norm) pairs. Scalar bits stay live and fixed as
// a span. A CCX replaces one live direction t by t XOR (a AND b) with both
// controls in the retained hyperplane K. Affine maps between bases are free
// for the T-count search but will be paid during literal synthesis.
#include <array>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <stdexcept>
using U=uint64_t;
using Key=std::array<U,7>;using K6=std::array<U,6>;
static int hi(U a){return 63-__builtin_clzll(a);}
struct B{
 std::array<U,64> row{};int rank=0;
 U red(U v)const{for(int j=63;j>=0;j--)if(row[j]&&(v>>j&1))v^=row[j];return v;}
 bool add(U v){v=red(v);if(!v)return false;row[hi(v)]=v;rank++;return true;}
 template<size_t N> std::array<U,N> key()const{
  if(rank!=N)throw std::runtime_error("rank");
  auto r=row;for(int j=0;j<64;j++)if(r[j])for(int i=j+1;i<64;i++)if(r[i]>>j&1)r[i]^=r[j];
  std::array<U,N> k{};size_t p=0;for(U x:r)if(x)k[p++]=x;return k;
 }
};
template<size_t N>static B bas(const std::array<U,N>&k){B b;for(U x:k)b.add(x);return b;}
template<size_t N>struct Hash{size_t operator()(const std::array<U,N>&a)const noexcept{U z=0x9e3779b97f4a7c15ULL;for(U x:a){z^=x+0x9e3779b97f4a7c15ULL+(z<<6)+(z>>2);}return z;}};
static int gf(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&8)a^=11;}return z;}
static int inv(int x){if(!x)return 0;for(int y=1;y<8;y++)if(gf(x,y)==1)return y;throw std::runtime_error("inverse");}
static int norm(int x){int a=x&7,b=x>>3;return gf(a,a)^gf(a,b)^gf(5,gf(b,b));}
static U lin(const Key&v,int m){U r=0;for(int j=0;j<7;j++)if(m>>j&1)r^=v[j];return r;}
static U lin6(const K6&v,int m){U r=0;for(int j=0;j<6;j++)if(m>>j&1)r^=v[j];return r;}
struct Frame{K6 k;U t;};
static std::vector<Frame> frames(const Key&s,const std::array<U,4>&pin){
 // Enumerate seven h via exact scalar subspace containment.
 B pinb=bas(pin);std::vector<U> e(pin.begin(),pin.end());
 for(U x:s)if(pinb.add(x))e.push_back(x);
 if(e.size()!=7)throw std::runtime_error("pin");
 std::vector<Frame> out;
 for(int h=1;h<8;h++){
  int p=__builtin_ctz((unsigned)h)+4;B b;
  for(int j=0;j<7;j++)if(j!=p)b.add(e[j]^((j>=4&&(h>>(j-4)&1))?e[p]:0));
  out.push_back({b.key<6>(),e[p]});
 }return out;
}
struct Step{Key parent;K6 k;U a,b;uint8_t depth;};
using Map=std::unordered_map<Key,Step,Hash<7>>;
struct Link{Key node;U t;};
using Index=std::unordered_multimap<K6,Link,Hash<6>>;
static std::vector<std::pair<U,U>> atom_pairs(const K6& k,U one){
 // choose constant-first basis, discard complements (same coset).
 B b;b.add(one);std::vector<U> q;
 for(U x:k)if(b.add(x))q.push_back(x);
 if(q.size()!=5)throw std::runtime_error("frame basis");
 std::vector<U> val(32);for(int i=1;i<32;i++){int j=__builtin_ctz((unsigned)i);val[i]=val[i&(i-1)]^q[j];}
 // canonical representative of each two-dimensional linear form span.
 std::vector<std::pair<U,U>> out;
 for(int a=1;a<32;a++)for(int c=a+1;c<32;c++)if((a^c)>c)out.emplace_back(val[a],val[c]);
 return out;
}
static std::vector<Key> expand(const std::vector<Key>&front,Map&seen,const std::array<U,4>&pin,int depth){
 std::vector<Key> next;
 for(const Key&s:front)for(auto f:frames(s,pin)){
  B kb=bas(f.k);auto sb=bas(s);
  for(auto [a,b]:atom_pairs(f.k,pin[0])){
   U p=a&b;if(!sb.red(p))continue;B k=kb;k.add(f.t^p);auto t=k.key<7>();
   if(seen.emplace(t,Step{s,f.k,a,b,(uint8_t)depth}).second)next.push_back(t);
  }
 }return next;
}
struct Cross{bool ok=false;Key l,r;K6 k;U a=0,b=0;};
static Cross crossing(const Map& L,const Map&R,const std::array<U,4>&pin,int maxdepth){
 // Index shared retained hyperplanes. Adjacent spans have same K; their
 // unique odd coordinates differ by an exact product modulo K.
 Index idx;idx.reserve(R.size()*5);
 for(auto&[s,n]:R)if(n.depth<=maxdepth)for(auto f:frames(s,pin))idx.emplace(f.k,Link{s,f.t});
 std::cerr<<"right frame index "<<idx.size()<<"\n";
 Cross win;
 for(auto&[s,n]:L)if(n.depth<=maxdepth)for(auto f:frames(s,pin)){
  auto range=idx.equal_range(f.k);if(range.first==range.second)continue;
  B k=bas(f.k);std::unordered_map<U,std::pair<U,U>> p;
  for(auto[a,b]:atom_pairs(f.k,pin[0]))p.emplace(k.red(a&b),std::pair(a,b));
  for(auto i=range.first;i!=range.second;i++){
   auto z=p.find(k.red(f.t^i->second.t));
   if(z!=p.end()){win={true,s,i->second.node,f.k,z->second.first,z->second.second};return win;}
  }
 }return win;
}
static void emit(std::ostream& f,const Key&root,const Key&target,const Map&L,const Map&R,const Cross&c,bool direct){
 struct E{Key before,after;K6 k;U a,b;};std::vector<E> seq;
 Key p=c.l;while(p!=root){auto r=L.at(p);seq.push_back({r.parent,p,r.k,r.a,r.b});p=r.parent;}
 std::reverse(seq.begin(),seq.end());
 if(!direct)seq.push_back({c.l,c.r,c.k,c.a,c.b});
 p=c.r;while(p!=target){auto r=R.at(p);seq.push_back({p,r.parent,r.k,r.a,r.b});p=r.parent;}
 f<<",\"count\":"<<seq.size()<<",\"steps\":[";bool first=true;
 auto arr=[&](auto x){f<<"[";bool c=false;for(U v:x){if(c)f<<",";c=true;f<<v;}f<<"]";};
 for(auto&e:seq){if(!first)f<<",";first=false;f<<"{\"before\":";arr(e.before);f<<",\"after\":";arr(e.after);f<<",\"retained\":";arr(e.k);f<<",\"a\":"<<e.a<<",\"b\":"<<e.b<<"}";}
 f<<"]";
}
int main(int argc,char**argv){try{
 if(argc!=3)throw std::runtime_error("output side");int side=std::stoi(argv[2]);if(side<0||side>1)throw std::runtime_error("side");
 std::vector<int> dom;for(int x=0;x<64;x++)dom.push_back(((x>>(3*side))&7)|(inv(norm(x))<<3));std::sort(dom.begin(),dom.end());dom.erase(std::unique(dom.begin(),dom.end()),dom.end());
 U one=(1ULL<<dom.size())-1;Key init{},tar{};init[0]=tar[0]=one;
 for(int j=0;j<6;j++)for(size_t i=0;i<dom.size();i++){if(dom[i]>>j&1)init[j+1]|=1ULL<<i;
 int y=gf(dom[i]&7,dom[i]>>3)|(dom[i]&56);if(y>>j&1)tar[j+1]|=1ULL<<i;}
 std::array<U,4> pin{one,init[4],init[5],init[6]};
 Key root=bas(init).key<7>(),goal=bas(tar).key<7>();Map L,R;L.reserve(300000);R.reserve(300000);L.emplace(root,Step{root,{},0,0,0});R.emplace(goal,Step{goal,{},0,0,0});
 std::vector<Key> fl{root},fr{goal};
 bool done=false,direct=false;Cross c;std::vector<size_t> ls{1},rs{1};
 for(int d=1;d<=2;d++){
 fl=expand(fl,L,pin,d);fr=expand(fr,R,pin,d);ls.push_back(fl.size());rs.push_back(fr.size());
 std::cerr<<"depth "<<d<<" "<<fl.size()<<" "<<fr.size()<<"\n";
 int best=100;
 for(auto&[x,n]:L){auto j=R.find(x);if(j!=R.end()&&n.depth+j->second.depth<best){best=n.depth+j->second.depth;c={true,x,x,{},0,0};}}
 if(c.ok){done=true;direct=true;break;}
 c=crossing(L,R,pin,d);if(c.ok){done=true;break;}
 }
 std::ofstream f(argv[1]);f<<"{\"side\":"<<side<<",\"domain\":[";for(size_t i=0;i<dom.size();i++){if(i)f<<",";f<<dom[i];}
 f<<"],\"left_counts\":[";for(size_t i=0;i<ls.size();i++){if(i)f<<",";f<<ls[i];}f<<"],\"right_counts\":[";for(size_t i=0;i<rs.size();i++){if(i)f<<",";f<<rs[i];}f<<"],\"found\":"<<(done?"true":"false");
 if(done)emit(f,root,goal,L,R,c,direct);f<<"}\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
