/* R6 exact GF(4) quotient-line partition: regenerate the complete R5 rank-one
   table as prerequisite and classify selected two-direction projective lines.
   Every selected pair of residual classes is assigned to its uniquely smallest
   selected pair in the same projective line. All five residual directions,
   including singletons, are included in each actual line. */
#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cassert>
#include <fstream>
#include <iostream>
#include <map>
#include <unordered_map>
#include <chrono>
#include <numeric>
using U=__uint128_t;using V=uint32_t;
constexpr U L=(U(0x5555555555555555ULL)<<64)|0x5555555555555555ULL;
template<class T>T sc(T a,int c){if(!c)return 0;if(c==1)return a;auto lo=a&T(L),hi=(a>>1)&T(L);auto q=hi|((lo^hi)<<1);return c==2?q:q^a;}
template<class T>int cf(T a,int i){return (a>>(2*i))&3;}
int inv(int c){assert(c);return c==1?1:c^1;}
int first(U z){assert(z);uint64_t lo=z;return lo?__builtin_ctzll(lo)/2:32+__builtin_ctzll(uint64_t(z>>64))/2;}
int last(U z){assert(z);uint64_t hi=z>>64;return hi?(127-__builtin_clzll(hi))/2:(63-__builtin_clzll(uint64_t(z)))/2;}
U matrix(int a,int b){U m=0;for(int i=0;i<6;i++)m|=U(sc(b,cf(a,i)))<<(12*i);return m;}
struct BRow{U v;V tag;int pivot;};
struct BigBasis{
 std::vector<BRow> b;
 std::pair<U,V> reduce(U v)const{V tag=0;for(auto&r:b){int c=cf(v,r.pivot);if(c){v^=sc(r.v,c);tag^=sc(r.tag,c);}}return {v,tag};}
 void add(U v,V tag){auto [w,t]=reduce(v);tag^=t;if(!w)return;int p=last(w),c=cf(w,p);b.push_back({sc(w,inv(c)),sc(tag,inv(c)),p});std::sort(b.begin(),b.end(),[](auto&a,auto&b){return a.pivot>b.pivot;});}
};
struct Basis{
 std::array<V,14> b={};int rank=0;
 V reduce(V v)const{for(int p=13;p>=0;p--)if(b[p]){int c=cf(v,p);if(c)v^=sc(b[p],c);}return v;}
 bool add(V v){v=reduce(v);if(!v)return false;int p=(31-__builtin_clz(v))/2;v=sc(v,inv(cf(v,p)));assert(!b[p]);b[p]=v;rank++;
  for(int q=p+1;q<14;q++)if(b[q]&&cf(b[q],p))b[q]^=sc(v,cf(b[q],p));return true;}
 bool contains(V v)const{return !reduce(v);}
};
struct Entry{uint64_t hi,lo;V tag;uint16_t a,b;uint8_t scale;};
bool less(const Entry&a,const Entry&b){if(a.hi!=b.hi)return a.hi<b.hi;if(a.lo!=b.lo)return a.lo<b.lo;if(a.a!=b.a)return a.a<b.a;return a.b<b.b;}
bool same(const Entry&a,const Entry&b){return a.hi==b.hi&&a.lo==b.lo;}
struct Class{U q;uint32_t start,end;};
struct Hash{size_t operator()(U x)const noexcept {uint64_t a=x,b=x>>64;return (a^(b*0x9e3779b97f4a7c15ULL))*0xbf58476d1ce4e5b9ULL;}};
std::array<V,8> masks;
int support(V t){int m=0;for(int b=0;b<8;b++)if(t&masks[b])m|=1<<b;return m;}
V maskv(int m){V t=0;for(int b=0;b<8;b++)if(m>>b&1)t|=masks[b];return t;}
int dim(int m){return __builtin_popcount(maskv(m))/2;}
struct LinePoint{V tag;int qa,qb;uint16_t a,b;uint8_t scale;};
struct Line{int support;int ext_count;Basis Vfull;std::vector<LinePoint> pts;};
int main(int argc,char**argv){
 auto start=std::chrono::steady_clock::now();std::ifstream in(argv[1]);std::vector<std::array<int,4>> terms;for(int a,b,c,w;in>>a>>b>>c>>w;)terms.push_back({a,b,c,w});assert(terms.size()==14);
 BigBasis B;for(int i=0;i<14;i++){auto t=terms[i];B.add(matrix(t[0],t[1]),1U<<(2*i));}assert(B.b.size()==14);
 for(int i=0;i<5;i++)masks[i]=3U<<(2*i);for(int i=0;i<3;i++)masks[5+i]=63U<<(2*(5+3*i));
 std::vector<int>pts;for(int i=1;i<4096;i++)if(cf(i,first(U(i)))==1)pts.push_back(i);assert(pts.size()==1365);
 std::vector<Entry> ext,inside;ext.reserve(pts.size()*pts.size());
 for(int a:pts)for(int b:pts){U m=matrix(a,b);auto [r,t]=B.reduce(m);if(!r){inside.push_back({0,0,t,uint16_t(a),uint16_t(b),1});continue;}
   int c=inv(cf(r,first(r)));U q=sc(r,c);ext.push_back({uint64_t(q>>64),uint64_t(q),sc(t,c),uint16_t(a),uint16_t(b),uint8_t(c)});
 }
 std::sort(ext.begin(),ext.end(),less);std::vector<Class>classes;classes.reserve(ext.size());std::unordered_map<U,int,Hash> lookup;lookup.reserve(ext.size());
 int threshold=argc>3?atoi(argv[3]):5;std::vector<int>selected;
 for(size_t i=0;i<ext.size();){size_t j=i+1;while(j<ext.size()&&same(ext[i],ext[j]))j++;U q=(U(ext[i].hi)<<64)|ext[i].lo;int k=classes.size();classes.push_back({q,uint32_t(i),uint32_t(j)});lookup.emplace(q,k);if(int(j-i)>=threshold)selected.push_back(k);i=j;}
 std::ofstream out(argv[2]);long long actual_pairs=0,canonical_lines=0,noncanonical=0,external_points_visits=0;std::map<std::array<int,3>,long long>hist;std::map<int,int>supporthist;
 out<<"inside "<<inside.size()<<"\n";for(auto&e:inside)out<<e.a<<" "<<e.b<<" "<<e.tag<<" "<<int(e.scale)<<"\n";
 for(size_t i=0;i<selected.size();i++)for(size_t j=i+1;j<selected.size();j++){
  int x=selected[i],y=selected[j];U q1=classes[x].q,q2=classes[y].q;actual_pairs++;std::array<int,5>ids={x,y,-1,-1,-1};std::array<int,5>as={1,0,0,0,0},bs={0,1,0,0,0};
  int m=2;for(int l=1;l<=3;l++){
   U r=q1^sc(q2,l);int c=inv(cf(r,first(r)));r=sc(r,c);auto it=lookup.find(r);if(it!=lookup.end()){ids[m]=it->second;as[m]=c;bs[m]=sc(l,c);m++;}
  }
  std::vector<int>sel;for(int z:ids)if(z>=0&&int(classes[z].end-classes[z].start)>=threshold)sel.push_back(z);
  std::sort(sel.begin(),sel.end());assert(sel.size()>=2);
  if(sel[0]!=x||sel[1]!=y){noncanonical++;continue;}canonical_lines++;
  V t0=ext[classes[x].start].tag,t1=ext[classes[y].start].tag;Basis full;V aff=0;std::vector<LinePoint> point;
  for(int k=0;k<5;k++)if(ids[k]>=0){auto c=classes[ids[k]];for(uint32_t p=c.start;p<c.end;p++){auto e=ext[p];V d=e.tag^sc(t0,as[k])^sc(t1,bs[k]);aff|=d;full.add(d);point.push_back({d,as[k],bs[k],e.a,e.b,e.scale});external_points_visits++;}}
  int s=support(aff);assert(s&&full.rank>0);int n=point.size();hist[{dim(s),full.rank,n}]++;supporthist[s]++;
  // All exact points in each selected line. Output quotient coordinates and
  // W differences (reference exterior pair absorbed into two new basis axes).
  out<<"line "<<s<<" "<<n<<" "<<full.rank<<" "<<uint64_t(q1>>64)<<" "<<uint64_t(q1)<<" "<<uint64_t(q2>>64)<<" "<<uint64_t(q2)<<" "<<t0<<" "<<t1<<"\n";
  for(auto p:point)out<<p.tag<<" "<<p.qa<<" "<<p.qb<<" "<<p.a<<" "<<p.b<<" "<<int(p.scale)<<"\n";
 }
 assert(actual_pairs==canonical_lines+noncanonical);
 std::cout<<"point_count "<<pts.size()<<" pair_count "<<pts.size()*pts.size()<<" residual_classes "<<classes.size()<<" threshold "<<threshold<<" selected_classes "<<selected.size()<<" actual_class_pairs "<<actual_pairs<<" canonical_lines "<<canonical_lines<<" noncanonical_pairs "<<noncanonical<<" external_point_visits "<<external_points_visits<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
 for(auto [k,v]:hist)std::cout<<"dim "<<k[0]<<" rank "<<k[1]<<" points "<<k[2]<<" lines "<<v<<"\n";
 for(auto [k,v]:supporthist)std::cout<<"support "<<k<<" lines "<<v<<"\n";
}
