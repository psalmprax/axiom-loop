/* R6 independently complete GF(4) rank-one residual catalog.
   All projective factor pairs enumerated, residual compressed to the
   22 nonpivot coordinates. Binary records are explicitly little endian:
   q:uint64, W-tag:uint32, first:uint16, second:uint16, scale:uint8. */
#include <array>
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <map>
using U=__uint128_t;
using V=uint32_t;
constexpr U M=(U(0x5555555555555555ULL)<<64)|0x5555555555555555ULL;
template<class T>T scale(T x,int k){
 if(k==0)return 0;if(k==1)return x;
 T lo=x&T(M),hi=(x>>1)&T(M),z=hi|((lo^hi)<<1);
 return k==2?z:z^x;
}
template<class T>int c(T x,int i){return (x>>(2*i))&3;}
int inv(int k){assert(k);return k==1?1:k^1;}
U tensor(int a,int b){U out=0;for(int i=0;i<6;i++)out|=U(scale(b,c(a,i)))<<(12*i);return out;}
int pivot(U x){for(int i=35;i>=0;i--)if(c(x,i))return i;return -1;}
int first(U x){for(int i=0;i<36;i++)if(c(x,i))return i;return -1;}
struct Basis{
 std::array<U,36> m={};std::array<V,36> t={};int rank=0;
 std::pair<U,V> reduce(U x)const{V tag=0;for(int i=35;i>=0;i--)if(m[i]&&c(x,i)){int k=c(x,i);x^=scale(m[i],k);tag^=scale(t[i],k);}return {x,tag};}
 void add(U x,V tag){auto [r,v]=reduce(x);assert(r);int i=pivot(r),k=inv(c(r,i));assert(!m[i]);m[i]=scale(r,k);t[i]=scale(tag^v,k);rank++;}
 uint64_t compress(U r)const{uint64_t q=0;int j=0;for(int i=0;i<36;i++){if(m[i]){assert(!c(r,i));continue;}q|=uint64_t(c(r,i))<<(2*j++);}assert(j==22);return q;}
};
struct Entry{uint64_t q;V tag;uint16_t a,b;uint8_t s;};
bool less(const Entry&a,const Entry&b){if(a.q!=b.q)return a.q<b.q;if(a.a!=b.a)return a.a<b.a;return a.b<b.b;}
void le(std::ofstream&f,uint64_t x,int n){for(int i=0;i<n;i++)f.put(char((x>>(8*i))&255));}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 std::ifstream in(argv[1]);Basis B;int n=0;
 for(int a,b,z,w;in>>a>>b>>z>>w;){assert(n<14);B.add(tensor(a,b),1U<<(2*n++));}
 assert(n==14&&B.rank==14);
 std::vector<int> pts;for(int a=1;a<4096;a++)if(c(a,first(U(a)))==1)pts.push_back(a);
 assert(pts.size()==1365);
 std::vector<Entry> all;all.reserve(pts.size()*pts.size());size_t checks=0;
 for(int a:pts)for(int b:pts){
   U x=tensor(a,b);auto [r,t]=B.reduce(x);int k=r?inv(c(r,first(r))):1;
   uint64_t q=B.compress(scale(r,k));V z=scale(t,k);
   // Independent direct scaled reduction sample, and no loss of pivot coordinate.
   if(((a*4099+b)&1023)==0){auto [rr,tt]=B.reduce(scale(x,k));assert(B.compress(rr)==q&&tt==z);checks++;}
   all.push_back({q,z,uint16_t(a),uint16_t(b),uint8_t(k)});
 }
 std::sort(all.begin(),all.end(),less);
 uint64_t piv=0;for(int i=0;i<36;i++)if(B.m[i])piv|=1ULL<<i;
 std::ofstream out(argv[2],std::ios::binary);le(out,piv,8);le(out,all.size(),8);
 for(auto&e:all){le(out,e.q,8);le(out,e.tag,4);le(out,e.a,2);le(out,e.b,2);le(out,e.s,1);}
 assert(out.good());
 std::map<int,int> hist;int inside=0,dirs=0;
 for(size_t i=0;i<all.size();){size_t j=i+1;while(j<all.size()&&all[j].q==all[i].q)j++;
   if(!all[i].q)inside=j-i;else {dirs++;hist[j-i]++;}i=j;
 }
 std::cout<<"records "<<all.size()<<" inside "<<inside<<" directions "<<dirs<<" pivots "<<piv<<" scaled_checks "<<checks<<"\n";
 for(auto [k,v]:hist)std::cout<<"size "<<k<<" count "<<v<<"\n";
}
