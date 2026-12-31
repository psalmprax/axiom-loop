/* R6 exact rank-13 feasibility in the surviving two-direction spaces.
   Quotient the W+two-direction span by its six-dimensional output target M.
   Rank <=13 requires quotient dimension <=7. Enumerate every independent
   7-subset of normalized projected rank-one points. A lower-rank solution
   can always extend its quotient span to rank7 using further points.
   The closure includes all rank-one points in the chosen quotient subspace;
   its lifted span must have rank13 to contain all of M. */
#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cassert>
#include <fstream>
#include <iostream>
#include <chrono>
#include <set>
using V=uint32_t;
constexpr V L=0x55555555U;
V sc(V a,int c){if(!c)return 0;if(c==1)return a;auto lo=a&L,hi=(a>>1)&L;auto q=hi|((lo^hi)<<1);return c==2?q:q^a;}
int cf(V a,int i){return (a>>(2*i))&3;}
int inv(int c){assert(c);return c==1?1:c^1;}
int last(V a){assert(a);return (31-__builtin_clz(a))/2;}
V normalized(V a){if(!a)return 0;return sc(a,inv(cf(a,last(a))));}
struct Basis{
 std::array<V,16> b={},tag={};int rank=0;
 std::pair<V,V> reduce(V v)const{V t=0;for(int p=15;p>=0;p--)if(b[p]){int c=cf(v,p);if(c){v^=sc(b[p],c);t^=sc(tag[p],c);}}return {v,t};}
 bool add(V v,V t=0){auto [w,u]=reduce(v);v=w;t^=u;if(!v)return false;int p=last(v),c=inv(cf(v,p));b[p]=sc(v,c);tag[p]=sc(t,c);rank++;return true;}
};
struct Point{V tag;int a,b,scale;};
struct Instance{
 std::vector<Point> pts;std::array<V,6>M;std::vector<V> projected;
 long long nodes=0,bases=0,closures_checked=0,full_rank=0,found=0;int max_closure=0,target=13,qtarget=7;std::vector<int> chosen;
 bool check(const std::vector<V>&r,int x){
  V norm=normalized(r[x]);assert(norm);std::vector<int>ids;
  for(int j=0;j<(int)r.size();j++)if(!r[j]||normalized(r[j])==norm)ids.push_back(j);
  max_closure=std::max(max_closure,int(ids.size()));if((int)ids.size()<target)return false;
  closures_checked++;Basis P;std::vector<int>ind;
  for(int i:ids)if(P.add(pts[i].tag))ind.push_back(i);
  if(P.rank==target)full_rank++;
  for(V m:M)if(P.reduce(m).first)return false;
  assert(P.rank<=target);chosen=ind;found++;return true;
 }
 bool dfs(const std::vector<V>&r,int p,int depth){
  nodes++;int n=r.size();
  if(depth==qtarget-1){
   for(int i=p;i<n;i++)if(r[i]){bases++;if(check(r,i))return true;}return false;
  }
  for(int i=p;i<=n-(qtarget-depth);i++)if(r[i]){
   V v=normalized(r[i]);int pivot=last(v);std::vector<V>child=r;for(auto&x:child){int c=cf(x,pivot);if(c)x^=sc(v,c);}
   if(dfs(child,i+1,depth+1))return true;
  }
  return false;
 }
 void output(std::ofstream&out,int label){
  assert(found);Basis P;for(int i=0;i<(int)chosen.size();i++)assert(P.add(pts[chosen[i]].tag,1U<<(2*i)));std::vector<int>c(chosen.size(),0);
  for(int j=0;j<6;j++){auto[w,t]=P.reduce(M[j]);assert(!w);for(int i=0;i<(int)chosen.size();i++)c[i]|=cf(t,i)<<(2*j);}
  int n=0;for(int v:c)n+=v!=0;out<<"candidate "<<label<<" rank "<<n<<"\n";
  for(int i=0;i<(int)chosen.size();i++)if(c[i]){auto p=pts[chosen[i]];out<<p.a<<" "<<p.b<<" "<<c[i]<<" "<<p.scale<<"\n";}
 }
};
int main(int argc,char**argv){
 auto start=std::chrono::steady_clock::now();std::ifstream in(argv[1]);std::vector<std::array<int,4>> terms;for(int a,b,c,w;in>>a>>b>>c>>w;)terms.push_back({a,b,c,w});assert(terms.size()==14);std::array<V,6>M={};
 for(int i=0;i<14;i++){auto t=terms[i];for(int j=0;j<6;j++)M[j]|=V(cf(sc(t[2],t[3]),j))<<(2*i);}
 Basis MB;for(V v:M)MB.add(v);assert(MB.rank==6);
 std::ifstream f(argv[2]);std::string mode;int n;f>>mode>>n;assert(mode=="inside"&&n==20);std::vector<Point>inside;
 for(int i=0;i<n;i++){Point p;f>>p.a>>p.b>>p.tag>>p.scale;inside.push_back(p);}
 std::ofstream out(argv[3]);long long totalnodes=0,totalbases=0,totalclosures=0,totalfull=0,totalfound=0;int label=0,target=argc>4?atoi(argv[4]):13;
 while(f>>mode){
  assert(mode=="line");int mask,n,rank;uint64_t h1,l1,h2,l2;V t0,t1;f>>mask>>n>>rank>>h1>>l1>>h2>>l2>>t0>>t1;
  Instance I;I.pts=inside;I.M=M;I.target=target;I.qtarget=target-6;
  for(int i=0;i<n;i++){Point p;int qa,qb;f>>p.tag>>qa>>qb>>p.a>>p.b>>p.scale;p.tag|=V(qa)<<28|V(qb)<<30;I.pts.push_back(p);}
  Basis Q,P;for(auto p:I.pts){P.add(p.tag);V q=MB.reduce(p.tag).first;I.projected.push_back(q);Q.add(q);}
  assert(Q.rank>=I.qtarget&&P.rank==Q.rank+6);
  bool found=I.dfs(I.projected,0,0);assert(found==(I.found>0));
  std::cout<<"line "<<label<<" target "<<target<<" points "<<I.pts.size()<<" quotient_rank "<<Q.rank<<" lifted_rank "<<P.rank<<" nodes "<<I.nodes<<" independent_bases "<<I.bases<<" max_closure "<<I.max_closure<<" closures_checked "<<I.closures_checked<<" full_rank_closures "<<I.full_rank<<" found "<<I.found<<std::endl;
  if(found)I.output(out,label);
  totalnodes+=I.nodes;totalbases+=I.bases;totalclosures+=I.closures_checked;totalfull+=I.full_rank;totalfound+=I.found;label++;
 }
 std::cout<<"lines "<<label<<" target "<<target<<" nodes "<<totalnodes<<" independent_bases "<<totalbases<<" closures_checked "<<totalclosures<<" full_rank_closures "<<totalfull<<" found "<<totalfound<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
