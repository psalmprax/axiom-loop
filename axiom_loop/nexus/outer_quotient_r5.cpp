/* AXIOM-NEXUS R5: exhaustive projective rank-one quotient geometry over GF(4).
   For actual outer GF(4)^6 multiplication rank-14 decomposition W, classify
   every projective rank-one matrix by the projectivized residual modulo W.
   Equal residual classes characterize all rank-one points in W+<p>. */
#include <array>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cassert>
#include <fstream>
#include <iostream>
#include <map>
#include <chrono>
using U=__uint128_t;using V=uint32_t;
constexpr U L=(U(0x5555555555555555ULL)<<64)|0x5555555555555555ULL;
template<class T>T sc(T a,int c){if(!c)return 0;if(c==1)return a;auto lo=a&T(L),hi=(a>>1)&T(L);auto q=hi|((lo^hi)<<1);return c==2?q:q^a;}
template<class T>int cf(T a,int i){return (a>>(2*i))&3;}
int inv(int c){assert(c);return c==1?1:c^1;}
int first(U z){assert(z);uint64_t lo=z;return lo?__builtin_ctzll(lo)/2:32+__builtin_ctzll(uint64_t(z>>64))/2;}
int last(U z){assert(z);uint64_t hi=z>>64;return hi?(127-__builtin_clzll(hi))/2:(63-__builtin_clzll(uint64_t(z)))/2;}
U matrix(int a,int b){U m=0;for(int i=0;i<6;i++)m|=U(sc(b,cf(a,i)))<<(12*i);return m;}
struct BRow{U v;V tag;int pivot;};
struct Basis{
 std::vector<BRow> b;
 std::pair<U,V> reduce(U v)const{V tag=0;for(auto&r:b){int c=cf(v,r.pivot);if(c){v^=sc(r.v,c);tag^=sc(r.tag,c);}}return {v,tag};}
 void add(U v,V tag){auto [w,t]=reduce(v);w=w;tag^=t;if(!w)return;int p=last(w),c=cf(w,p);b.push_back({sc(w,inv(c)),sc(tag,inv(c)),p});std::sort(b.begin(),b.end(),[](auto&a,auto&b){return a.pivot>b.pivot;});}
};
struct Entry{uint64_t hi,lo;V tag;uint16_t a,b;uint8_t scale;};
bool less(const Entry&a,const Entry&b){if(a.hi!=b.hi)return a.hi<b.hi;if(a.lo!=b.lo)return a.lo<b.lo;if(a.a!=b.a)return a.a<b.a;return a.b<b.b;}
bool same(const Entry&a,const Entry&b){return a.hi==b.hi&&a.lo==b.lo;}
int main(int argc,char**argv){
 auto start=std::chrono::steady_clock::now();std::ifstream in(argv[1]);std::vector<std::array<int,4>> terms;for(int a,b,c,w;in>>a>>b>>c>>w;)terms.push_back({a,b,c,w});assert(terms.size()==14);
 Basis B;for(int i=0;i<14;i++){auto t=terms[i];B.add(matrix(t[0],t[1]),1U<<(2*i));}assert(B.b.size()==14);
 std::vector<int>pts;for(int i=1;i<4096;i++)if(cf(i,first(U(i)))==1)pts.push_back(i);assert(pts.size()==1365);
 std::vector<Entry> ext,inside;ext.reserve(pts.size()*pts.size());size_t checks=0;
 for(int a:pts)for(int b:pts){U m=matrix(a,b);auto [r,t]=B.reduce(m);if(!r){inside.push_back({0,0,t,uint16_t(a),uint16_t(b),1});continue;}
   int c=inv(cf(r,first(r)));U q=sc(r,c);assert(cf(q,first(q))==1);ext.push_back({uint64_t(q>>64),uint64_t(q),sc(t,c),uint16_t(a),uint16_t(b),uint8_t(c)});
   if(((a*4099+b)&1023)==0){auto [rr,tt]=B.reduce(sc(m,c));assert(rr==q&&tt==sc(t,c));checks++;}
 }
 std::sort(ext.begin(),ext.end(),less);std::map<int,int> hist;size_t coll=0,buckets=0,large=0;std::ofstream out(argv[2]);
 out<<"inside "<<inside.size()<<"\n";for(auto&e:inside)out<<e.a<<" "<<e.b<<" "<<e.tag<<" "<<int(e.scale)<<"\n";
 for(size_t i=0;i<ext.size();){size_t j=i+1;while(j<ext.size()&&same(ext[i],ext[j]))j++;size_t n=j-i;hist[n]++;buckets++;if(n>=2){coll++;out<<"bucket "<<n<<" "<<ext[i].hi<<" "<<ext[i].lo<<"\n";for(size_t k=i;k<j;k++){auto&e=ext[k];out<<e.a<<" "<<e.b<<" "<<e.tag<<" "<<int(e.scale)<<"\n";}}
 if(n>=3)large++;i=j;}
 std::cout<<"rank "<<B.b.size()<<" point_count "<<pts.size()<<" pair_count "<<pts.size()*pts.size()<<" inside "<<inside.size()<<" external "<<ext.size()<<" residual_classes "<<buckets<<" shared_classes "<<coll<<" classes_ge3 "<<large<<" scaled_reduction_checks "<<checks<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
 for(auto [size,n]:hist)std::cout<<"size "<<size<<" classes "<<n<<"\n";
}
