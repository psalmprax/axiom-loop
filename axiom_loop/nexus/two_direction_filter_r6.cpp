/* R6 exact necessary feasibility in two-exterior-direction
   projective line of actual GF4 rank-14 pair span. Independent solver uses
   concrete quotient receipt, validates every listed matrix identity, and
   exploits direct-sum support of internal rank-one points. */
#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cassert>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <chrono>
#include <numeric>
using U=__uint128_t;using V=uint32_t;
constexpr U L=(U(0x5555555555555555ULL)<<64)|0x5555555555555555ULL;
template<class T>T sc(T a,int c){if(!c)return 0;if(c==1)return a;auto lo=a&T(L),hi=(a>>1)&T(L);auto q=hi|((lo^hi)<<1);return c==2?q:q^a;}
template<class T>int cf(T a,int i){return (a>>(2*i))&3;}
int inv(int c){assert(c);return c==1?1:c^1;}
U matrix(int a,int b){U m=0;for(int i=0;i<6;i++)m|=U(sc(b,cf(a,i)))<<(12*i);return m;}
struct Basis{
 std::array<V,14> b={};int rank=0;
 V reduce(V v)const{for(int p=13;p>=0;p--)if(b[p]){int c=cf(v,p);if(c)v^=sc(b[p],c);}return v;}
 bool add(V v){v=reduce(v);if(!v)return false;int p=(31-__builtin_clz(v))/2;v=sc(v,inv(cf(v,p)));assert(!b[p]);b[p]=v;rank++;
  // Fully reduced canonical basis, unique across subset orders.
  for(int q=p+1;q<14;q++)if(b[q]&&cf(b[q],p))b[q]^=sc(v,cf(b[q],p));
  return true;}
 bool contains(V v)const{return !reduce(v);}
};
struct Point{int a,b;V tag;int scale;};
struct LinePoint{V tag;int qa,qb,a,b,scale;};
struct Line{int mask,n,rank;U q1,q2;V t0,t1;std::vector<LinePoint> p;Basis full;};
struct Span{Basis B;std::vector<int> ids;};
struct ICandidate{Basis B;std::vector<int> ids;std::array<V,6> target;int target_rank,budget;};
std::vector<std::array<int,4>> terms;
std::vector<Point> inside;
std::vector<U> matrices;
std::array<V,6> M={};
std::array<V,8> blockmask;
std::array<std::vector<Span>,8> blockspan;
std::map<int,std::vector<ICandidate>> cache;
std::map<int,int> maxbucket;
std::map<int,long long> classes_by_support;
long long identities=0,local_spans=0,internal_candidates=0,internal_checks=0,full_projection_pass=0,subset_checks=0,found=0;
int blocksupport(V t){int m=0;for(int b=0;b<8;b++)if(t&blockmask[b])m|=1<<b;return m;}
V supportmask(int m){V t=0;for(int b=0;b<8;b++)if(m>>b&1)t|=blockmask[b];return t;}
int dimension(V m){return __builtin_popcount(m)/2;}
U compose(V t){U m=0;for(int i=0;i<14;i++)if(cf(t,i))m^=sc(matrices[i],cf(t,i));return m;}
void init_blocks(){
 for(int i=0;i<5;i++)blockmask[i]=3U<<(2*i);
 for(int i=0;i<3;i++)blockmask[5+i]=63U<<(2*(5+3*i));
 for(int b=0;b<8;b++){
  std::vector<int>ids;for(int i=0;i<(int)inside.size();i++)if(inside[i].tag&blockmask[b]){assert(!(inside[i].tag&~blockmask[b]));ids.push_back(i);}
  assert(ids.size()==(b<5?1:5));
  std::set<std::array<V,14>> seen;int min=99;
  for(int m=0;m<(1<<(int)ids.size());m++){
   Span s;for(int i=0;i<(int)ids.size();i++)if(m>>i&1&&s.B.add(inside[ids[i]].tag))s.ids.push_back(ids[i]);
   if(!seen.insert(s.B.b).second)continue;
   bool covers=true;for(V t:M)if(!s.B.contains(t&blockmask[b]))covers=false;
   if(covers)min=std::min(min,s.B.rank);
   blockspan[b].push_back(s);local_spans++;
  }
  std::cout<<"block "<<b<<" span_options "<<blockspan[b].size()<<" exact_min "<<min<<std::endl;
  assert(min==dimension(blockmask[b]));
 }
}
void recurse(int mask,int b,int sdim,int emax,const Basis&B,std::vector<int>&ids,std::vector<ICandidate>&out){
 if(B.rank>sdim-3)return; // two nonzero quotient directions require >=3 exterior points
 if(b==8){
  internal_candidates++;
  ICandidate I;I.B=B;I.ids=ids;I.budget=sdim-1-B.rank;
  Basis target;V maskv=supportmask(mask);
  for(int i=0;i<6;i++){I.target[i]=B.reduce(M[i]&maskv);target.add(I.target[i]);}
  I.target_rank=target.rank;
  // No internal-only strict improvement, guaranteed by local block minima.
  assert(I.target_rank>0);
  if(I.target_rank+2<=I.budget&&I.target_rank+2<=emax)out.push_back(I);
  return;
 }
 if(!(mask>>b&1)){recurse(mask,b+1,sdim,emax,B,ids,out);return;}
 for(auto&s:blockspan[b]){
  Basis NB=B;for(V v:s.B.b)if(v)NB.add(v);
  auto size=ids.size();ids.insert(ids.end(),s.ids.begin(),s.ids.end());
  recurse(mask,b+1,sdim,emax,NB,ids,out);ids.resize(size);
 }
}
std::vector<ICandidate>& get_candidates(int mask){
 auto it=cache.find(mask);if(it!=cache.end())return it->second;
 int sdim=dimension(supportmask(mask));auto&out=cache[mask];std::vector<int>ids;Basis B;
 recurse(mask,0,sdim,13,B,ids,out);std::cout<<"support "<<mask<<" dimension "<<sdim<<" feasible_internal "<<out.size()<<" classes "<<classes_by_support[mask]<<std::endl;return out;
}
bool covers(const Basis&B,const std::array<V,6>&target){for(V v:target)if(!B.contains(v))return false;return true;}
struct VKey{std::array<V,14> b;int n;bool operator<(const VKey&o)const{return b!=o.b?b<o.b:n<o.n;}};
std::map<VKey,bool> checked;
bool feasible(const Line&line){
 auto&cs=get_candidates(line.mask);
 if(cs.empty())return false;
 VKey key{line.full.b,std::min(line.n,13)};
 auto it=checked.find(key);if(it!=checked.end())return it->second;
 for(auto&I:cs){
  internal_checks++;if(I.target_rank+2>line.n||I.target_rank>line.full.rank)continue;
  Basis full;for(V v:line.full.b)if(v)full.add(I.B.reduce(v));
  if(!covers(full,I.target))continue;
  checked[key]=true;return true;
 }
 checked[key]=false;return false;
}
int main(int argc,char**argv){
 auto start=std::chrono::steady_clock::now();std::ifstream in(argv[1]);for(int a,b,c,w;in>>a>>b>>c>>w;)terms.push_back({a,b,c,w});assert(terms.size()==14);
 for(int i=0;i<14;i++){auto t=terms[i];matrices.push_back(matrix(t[0],t[1]));for(int j=0;j<6;j++)M[j]|=V(cf(sc(t[2],t[3]),j))<<(2*i);}
 std::ifstream f(argv[2]);std::string mode;int n;f>>mode>>n;assert(mode=="inside"&&n==20);for(int i=0;i<n;i++){Point p;f>>p.a>>p.b>>p.tag>>p.scale;assert(compose(p.tag)==sc(matrix(p.a,p.b),p.scale));identities++;inside.push_back(p);}
 init_blocks();std::ofstream out(argv[3]);long long processed=0,empty=0,negative=0,positive=0;std::map<int,int>passing_by_rank;
 out<<"inside "<<inside.size()<<"\n";for(auto p:inside)out<<p.a<<" "<<p.b<<" "<<p.tag<<" "<<p.scale<<"\n";
 while(f>>mode){
  assert(mode=="line");Line line;uint64_t h1,l1,h2,l2;f>>line.mask>>line.n>>line.rank>>h1>>l1>>h2>>l2>>line.t0>>line.t1;line.q1=(U(h1)<<64)|l1;line.q2=(U(h2)<<64)|l2;assert(line.q1!=line.q2);
  V aff=0;for(int i=0;i<line.n;i++){LinePoint p;f>>p.tag>>p.qa>>p.qb>>p.a>>p.b>>p.scale;assert(p.qa||p.qb);
   U q=sc(line.q1,p.qa)^sc(line.q2,p.qb);V t=p.tag^sc(line.t0,p.qa)^sc(line.t1,p.qb);
   assert((compose(t)^q)==sc(matrix(p.a,p.b),p.scale));identities++;
   line.p.push_back(p);line.full.add(p.tag);aff|=p.tag;
  }
  assert(line.full.rank==line.rank&&blocksupport(aff)==line.mask);
  processed++;classes_by_support[line.mask]++;
  bool pass=feasible(line);
  if(pass){positive++;passing_by_rank[line.rank]++;out<<"line "<<line.mask<<" "<<line.n<<" "<<line.rank<<" "<<h1<<" "<<l1<<" "<<h2<<" "<<l2<<" "<<line.t0<<" "<<line.t1<<"\n";
   for(auto p:line.p)out<<p.tag<<" "<<p.qa<<" "<<p.qb<<" "<<p.a<<" "<<p.b<<" "<<p.scale<<"\n";
  }else if(get_candidates(line.mask).empty())empty++;else negative++;
 }
 assert(processed==empty+negative+positive);
 std::cout<<"processed "<<processed<<" identities "<<identities<<" local_spans "<<local_spans<<" internal_candidates_built "<<internal_candidates<<" internal_projection_checks "<<internal_checks<<" distinct_projection_flats "<<checked.size()<<" no_internal_feasible "<<empty<<" full_projection_negative "<<negative<<" full_projection_positive "<<positive<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
 for(auto[k,v]:passing_by_rank)std::cout<<"rank "<<k<<" passing "<<v<<"\n";
}
