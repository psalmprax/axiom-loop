#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <cstdint>
#include <vector>
#include <iostream>
#include <fstream>
#include <cstring>
#include <array>
#include <algorithm>
using U=uint64_t;
U rd64(const uint8_t*p){U x;memcpy(&x,p,8);return x;}
uint32_t rd32(const uint8_t*p){uint32_t x;memcpy(&x,p,4);return x;}
struct Op{int code,a,b,c;};
int parity(U x){return __builtin_parityll(x);}
int main(int argc,char**argv){if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};fstat(fd,&st);auto m=(const uint8_t*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);U p=104;for(U i=0;i<rd32(m+28);i++)p+=16+rd64(m+p+8);std::array<const uint8_t*,12>s{};std::array<U,12> n{};while(p<U(st.st_size)){auto k=rd64(m+p),l=rd64(m+p+8);if(k>=12)return 2;s[k]=m+p+16;n[k]=l;p+=16+l;}
std::ofstream out(argv[2]);out<<"start\tend\tsupport\tpotential_CCX\tquotient_dimension\tdegree\tP\tQ\tR\n";U a3=0,a2=0,a1=0,probes=0,hit=0,too_wide=0;std::array<U,2>prev{};int seen=0;std::vector<Op> gap1,gap2;gap1.reserve(513);gap2.reserve(513);std::array<Op,2>prior{};
auto check=[&](U i,Op third){
 std::array<int,1024> idx;idx.fill(-1);int nw=0;auto reg=[&](int a){if(idx[a]==-1)idx[a]=nw++;};for(auto e:{prior[0],prior[1],third}){reg(e.a);reg(e.b);reg(e.c);}for(auto& G:{gap1,gap2})for(auto e:G){reg(e.a);if(e.code!=17)reg(e.b);}
 if(nw>64){too_wide++;return;}std::array<U,64>A{};std::array<int,64> constants{};
 for(int j=0;j<nw;j++)A[j]=U(1)<<j;
 auto get=[&](int a){return idx[a];};auto update=[&](const std::vector<Op>&gap){for(auto e:gap){int a=get(e.a);if(e.code==17){constants[a]^=1;continue;}int b=get(e.b);if(e.code==33){A[b]^=A[a];constants[b]^=constants[a];}else{std::swap(A[a],A[b]);std::swap(constants[a],constants[b]);}}};
 auto down=[&](U&v,const std::vector<Op>&gap){for(auto it=gap.rbegin();it!=gap.rend();it++){auto e=*it;if(e.code==17)continue;int a=get(e.a),b=get(e.b);if(e.code==33){if(v>>a&1)v^=U(1)<<b;}else if(((v>>a)^(v>>b))&1)v^=(U(1)<<a)|(U(1)<<b);}};
 std::array<U,6>L{};std::array<U,3>V{};std::array<int,6>C{};
 for(int j=0;j<3;j++){auto e=j==2?third:prior[j];L[2*j]=A[get(e.a)];L[2*j+1]=A[get(e.b)];C[2*j]=constants[get(e.a)];C[2*j+1]=constants[get(e.b)];V[j]=U(1)<<get(e.c);if(j==2)down(V[j],gap2);if(j>=1)down(V[j],gap1);if(j==0)update(gap1);if(j==1)update(gap2);}
 std::array<int,6>bas{};std::vector<int>basis;for(int j=0;j<nw;j++){int x=0;for(int k=0;k<6;k++)x|=((L[k]>>j)&1)<<k;int y=x;for(int k=5;k>=0;k--)if(y>>k&1){if(bas[k])y^=bas[k];else{bas[k]=y;basis.push_back(x);break;}}}
 int d=basis.size(),N=1<<d;std::array<U,3> F{};for(int x=0;x<N;x++){int y=0;for(int j=0;j<d;j++)if(x>>j&1)y^=basis[j];U diff=0;for(int j=0;j<3;j++){int a=(y>>(2*j)&1)^C[2*j]^parity(L[2*j]&diff),b=(y>>(2*j+1)&1)^C[2*j+1]^parity(L[2*j+1]&diff);if(a&&b){F[j]|=U(1)<<x;diff^=V[j];}}}
 auto anf=[&](U t){int z[64]{};for(int j=0;j<N;j++)z[j]=t>>j&1;for(int k=0;k<d;k++)for(int j=0;j<N;j++)if(j>>k&1)z[j]^=z[j^(1<<k)];U ret=0;for(int j=0;j<N;j++)if(__builtin_popcount(j)>1&&z[j])ret|=U(1)<<j;return ret;};
 for(auto& f:F)f=anf(f);probes++;std::array<U,64> B{};int rank=0,deg=0;for(int j=0;j<nw;j++){U w=0;for(int k=0;k<3;k++)if(V[k]>>j&1)w^=F[k];for(int k=0;k<N;k++)if(w>>k&1)deg=std::max(deg,__builtin_popcount(k));while(w){int k=63-__builtin_clzll(w);if(!B[k]){B[k]=w;rank++;break;}w^=B[k];}}
 if(rank>=3)return;
 auto quad_rank=[&](U w){if(!w)return 0;int x[6]{};for(int z=0;z<N;z++)if(w>>z&1){if(__builtin_popcount(z)!=2)return 99;int a=__builtin_ctz(z),b=__builtin_ctz(z&(z-1));x[a]^=1<<b;x[b]^=1<<a;}int r=0;for(int j=0;j<d;j++){int p=r;while(p<d&&!(x[p]>>j&1))p++;if(p==d)continue;std::swap(x[r],x[p]);for(int k=r+1;k<d;k++)if(x[k]>>j&1)x[k]^=x[r];r++;}return r;};
 std::vector<U> Bb;for(auto z:B)if(z)Bb.push_back(z);
 if(rank==2){int good=(quad_rank(Bb[0])==2)+(quad_rank(Bb[1])==2)+(quad_rank(Bb[0]^Bb[1])==2);if(deg==2&&good<2)return;if(deg>2&&good==0)return;}
 if(rank==1&&quad_rank(Bb[0])>2)return;
 out<<prev[0]<<'\t'<<i+1<<'\t'<<nw<<'\t'<<rank<<'\t'<<d<<'\t'<<deg<<'\t'<<F[0]<<'\t'<<F[1]<<'\t'<<F[2]<<'\n';hit++;
};
for(U i=0;i<n[1];i++){
 uint8_t op=s[1][i];int a=0,b=0,c=0;
 if((op&48)==48){a=rd32(s[2]+a3*4);b=rd32(s[3]+a3*4);c=rd32(s[4]+a3*4);a3++;}
 else if((op&48)==32){a=rd32(s[5]+a2*4);b=rd32(s[6]+a2*4);a2++;}
 else if((op&48)==16){a=rd32(s[7]+a1*4);a1++;}
 if(op==49){if(seen==2)check(i,Op{op,a,b,c});if(seen>=1){gap1.swap(gap2);prev[0]=prev[1];prior[0]=prior[1];}gap2.clear();prev[1]=i;prior[1]=Op{op,a,b,c};seen=std::min(2,seen+1);}
 else if(seen&&(op==17||op==33||op==34)&&gap2.size()<512){gap2.push_back(Op{op,a,b,c});}else{seen=0;gap1.clear();gap2.clear();}
}
std::cerr<<"triple probes="<<probes<<" possible reductions="<<hit<<" width refusals="<<too_wide<<"\n";
}
