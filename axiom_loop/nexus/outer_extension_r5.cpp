/* R5 exhaustive rank<=13 feasibility in every single-external-direction
   extension of the actual GF4 rank-14 pair span. Independent solver uses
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
struct Bucket{U quotient;std::vector<Point> p;V affected;int blockmask;};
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
 if(B.rank>sdim-2)return; // any useful external representation needs >=2 points
 if(b==8){
  internal_candidates++;
  ICandidate I;I.B=B;I.ids=ids;I.budget=sdim-1-B.rank;
  Basis target;V maskv=supportmask(mask);
  for(int i=0;i<6;i++){I.target[i]=B.reduce(M[i]&maskv);target.add(I.target[i]);}
  I.target_rank=target.rank;
  // No internal-only strict improvement, guaranteed by local block minima.
  assert(I.target_rank>0);
  if(I.target_rank+1<=I.budget&&I.target_rank+1<=emax)out.push_back(I);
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
 recurse(mask,0,sdim,maxbucket[mask],B,ids,out);std::cout<<"support "<<mask<<" dimension "<<sdim<<" feasible_internal "<<out.size()<<" classes "<<classes_by_support[mask]<<std::endl;return out;
}
bool covers(const Basis&B,const std::array<V,6>&target){for(V v:target)if(!B.contains(v))return false;return true;}
bool try_bucket(const Bucket&bucket,std::ofstream&out){
 int n=bucket.p.size();int sdim=dimension(bucket.affected);int mask=bucket.blockmask;
 auto&cs=get_candidates(mask);
 for(auto&I:cs){
  internal_checks++;if(I.target_rank+1>n)continue;
  std::vector<V>d(n);Basis full;for(int i=1;i<n;i++){d[i]=I.B.reduce(bucket.p[i].tag^bucket.p[0].tag);full.add(d[i]);}
  if(!covers(full,I.target))continue;full_projection_pass++;
  // Test all selected external subsets with feasible size; an external set
  // contributes its differences, since the common residual coordinate must cancel.
  int budget=std::min(n,I.budget);assert(n<=20);
  for(unsigned subset=1;subset<(1U<<n);subset++){
   int k=__builtin_popcount(subset);if(k<I.target_rank+1||k>budget)continue;
   subset_checks++;int p=__builtin_ctz(subset);Basis E;
   for(unsigned q=subset&(subset-1);q;q&=q-1){int j=__builtin_ctz(q);E.add(d[j]^d[p]);}
   if(!covers(E,I.target))continue;
   assert(I.B.rank+k<=sdim-1);found++;
   out<<"found "<<mask<<" internal "<<I.ids.size()<<" external "<<k<<" affected_dim "<<sdim<<std::endl;
   for(int id:I.ids){auto x=inside[id];out<<"I "<<x.a<<" "<<x.b<<" "<<x.scale<<" "<<x.tag<<std::endl;}
   for(unsigned q=subset;q;q&=q-1){auto x=bucket.p[__builtin_ctz(q)];out<<"E "<<x.a<<" "<<x.b<<" "<<x.scale<<" "<<x.tag<<std::endl;}
   // Unaffected full blocks are included as their original basis terms.
   for(int i=0;i<14;i++)if(!(bucket.affected>>(2*i)&3)){auto t=terms[i];out<<"U "<<t[0]<<" "<<t[1]<<" 1 "<<(1U<<(2*i))<<std::endl;}
   return true;
  }
 }
 return false;
}
int main(int argc,char**argv){
 auto start=std::chrono::steady_clock::now();std::ifstream in(argv[1]);for(int a,b,c,w;in>>a>>b>>c>>w;)terms.push_back({a,b,c,w});assert(terms.size()==14);
 for(int i=0;i<14;i++){auto t=terms[i];matrices.push_back(matrix(t[0],t[1]));for(int j=0;j<6;j++)M[j]|=V(cf(sc(t[2],t[3]),j))<<(2*i);}
 std::ifstream f(argv[2]);std::string mode;int n;f>>mode>>n;assert(mode=="inside"&&n==20);for(int i=0;i<n;i++){Point p;f>>p.a>>p.b>>p.tag>>p.scale;assert(compose(p.tag)==sc(matrix(p.a,p.b),p.scale));identities++;inside.push_back(p);}
 init_blocks();std::vector<Bucket>buckets;
 while(f>>mode>>n){assert(mode=="bucket"&&n>=2);uint64_t hi,lo;f>>hi>>lo;Bucket B;B.quotient=(U(hi)<<64)|lo;B.affected=0;
  for(int i=0;i<n;i++){Point p;f>>p.a>>p.b>>p.tag>>p.scale;assert((compose(p.tag)^B.quotient)==sc(matrix(p.a,p.b),p.scale));identities++;B.p.push_back(p);if(i)B.affected|=p.tag^B.p[0].tag;}
  B.blockmask=blocksupport(B.affected);B.affected=supportmask(B.blockmask);assert(B.affected);
  maxbucket[B.blockmask]=std::max(maxbucket[B.blockmask],n);classes_by_support[B.blockmask]++;buckets.push_back(B);
 }
 std::ofstream out(argv[3]);long long processed=0;
 for(auto&B:buckets){processed++;if(try_bucket(B,out))break;}
 std::cout<<"processed "<<processed<<" shared_classes "<<buckets.size()<<" identities "<<identities<<" local_spans "<<local_spans<<" internal_candidates_built "<<internal_candidates<<" internal_projection_checks "<<internal_checks<<" full_projection_passes "<<full_projection_pass<<" external_subset_checks "<<subset_checks<<" found "<<found<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
