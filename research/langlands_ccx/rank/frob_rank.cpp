#include <array>
#include <vector>
#include <iostream>
#include <cstdint>
#include <algorithm>
#include <fstream>
using namespace std;
using U=__uint128_t;
int mul(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&4096)a^=0x1053;}return z;}
int trace(int a){int z=0;for(int i=0;i<12;i++){z^=a;a=mul(a,a);}if(z>1)abort();return z;}
int mask(int a){int z=0;for(int i=0;i<12;i++)if(trace(mul(a,1<<i)))z|=1<<i;return z;}
U mat(int x){U z=0;int t=0;for(int i=0;i<12;i++)for(int j=i;j<12;j++,t++)if((x>>i&1)&&(x>>j&1))z|=U(1)<<t;return z;}
U target(int h){U z=0;int t=0;for(int i=0;i<12;i++)for(int j=i;j<12;j++,t++)if(trace(mul(h,mul(1<<i,1<<j))))z|=U(1)<<t;return z;}
int hi(U v){auto top=uint64_t(v>>64);return top?127-__builtin_clzll(top):63-__builtin_clzll(uint64_t(v));}
struct Basis{array<U,78>b{};int n=0;bool add(U x){while(x){int h=hi(x);if(b[h])x^=b[h];else{b[h]=x;++n;return 1;}}return 0;}U rem(U x)const{for(int j=77;j>=0;j--)if((x>>j&1)&&b[j])x^=b[j];return x;}bool has(U x)const{while(x){int h=hi(x);if(!b[h])return false;x^=b[h];}return true;}};
struct Orbit{vector<int>a;vector<U>m;};
int main(int argc,char**argv){if(argc!=2)return 2;ofstream out(argv[1]);vector<Orbit>big,small;bool seen[4096]{};Basis shorts;for(int a=1;a<4096;a++)if(!seen[a]){Orbit o;int b=a;do{seen[b]=1;o.a.push_back(b);o.m.push_back(mat(mask(b)));b=mul(b,b);}while(b!=a);if(o.a.size()==12)big.push_back(o);else{for(U t:o.m)shorts.add(t);small.push_back(o);}}int h=0;for(auto&o:big){Basis b;for(int a:o.a)b.add(U(a));if(b.n==12){h=o.a.front();break;}}if(!h)abort();U fullt=target(h),t=shorts.rem(fullt);for(auto&o:big)for(U&m:o.m)m=shorts.rem(m);cout<<"full_orbits "<<big.size()<<" short_orbits "<<small.size()<<" short_span_rank "<<shorts.n<<" target_normal "<<h<<"\n";uint64_t singles=0,pairs=0,triples=0,positive1=0,positive2=0,positive3=0;for(int i=0;i<int(big.size());i++){Basis bi;for(U m:big[i].m)bi.add(m);singles++;if(bi.has(t)){positive1++;out<<"1 "<<i<<"\n";}for(int j=i+1;j<int(big.size());j++){Basis bij=bi;for(U m:big[j].m)bij.add(m);pairs++;if(bij.has(t)){positive2++;out<<"2 "<<i<<" "<<j<<"\n";}for(int k=j+1;k<int(big.size());k++){Basis b=bij;for(U m:big[k].m)b.add(m);triples++;if(b.has(t)){positive3++;out<<"3 "<<i<<" "<<j<<" "<<k<<"\n";}}}if(i%50==0)cerr<<i<<" "<<triples<<" "<<positive3<<"\n";}cout<<"singles "<<singles<<" pairs "<<pairs<<" triples "<<triples<<" positive1 "<<positive1<<" positive2 "<<positive2<<" positive3 "<<positive3<<"\n";}
