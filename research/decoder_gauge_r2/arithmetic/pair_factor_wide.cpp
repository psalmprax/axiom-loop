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
#include <bitset>
#include <algorithm>
using U=uint64_t;
U rd64(const uint8_t*p){U x;memcpy(&x,p,8);return x;}
uint32_t rd32(const uint8_t*p){uint32_t x;memcpy(&x,p,4);return x;}
struct Op{int code,a,b,c;};
int parity(U x){return __builtin_parityll(x);}
int main(int argc,char**argv){if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};fstat(fd,&st);auto m=(const uint8_t*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);U p=104;for(U i=0;i<rd32(m+28);i++)p+=16+rd64(m+p+8);std::array<const uint8_t*,12>s{};std::array<U,12> n{};while(p<U(st.st_size)){auto k=rd64(m+p),l=rd64(m+p+8);if(k>=12)return 2;s[k]=m+p+16;n[k]=l;p+=16+l;}
std::ofstream out(argv[2]);out<<"start\tend\tsupport\tpotential_CCX\tP\tQ\tU_equals_V\n";U a3=0,a2=0,a1=0,probes=0,hit=0,too_wide=0;U prev=0;bool valid=false;std::vector<Op> gap;gap.reserve(8193);Op first{};
auto check=[&](U i,Op second){
 // local operands <=64. Observe only two CCX separated by affine positive operations.
 std::array<int,1024> idx;idx.fill(-1);int nw=0;
 auto reg=[&](int a){if(idx[a]==-1)idx[a]=nw++;};for(auto e:{first,second}){reg(e.a);reg(e.b);reg(e.c);}for(auto e:gap){reg(e.a);if(e.code!=17)reg(e.b);}
 if(nw<=64 && gap.size()<=512)return;using B=std::bitset<1024>;std::vector<B>A(nw);std::vector<int> constants(nw);
 for(int j=0;j<nw;j++)A[j].set(j);
 auto get=[&](int a){return idx[a];};for(auto e:gap){int a=get(e.a);if(e.code==17){constants[a]^=1;continue;}int b=get(e.b);if(e.code==33){A[b]^=A[a];constants[b]^=constants[a];}else{std::swap(A[a],A[b]);std::swap(constants[a],constants[b]);}}
 B f,g,u,v;f.set(get(first.a));g.set(get(first.b));u.set(get(first.c));v.set(get(second.c));B l=A[get(second.a)],r=A[get(second.b)];int lc=constants[get(second.a)],rc=constants[get(second.b)];
 for(auto it=gap.rbegin();it!=gap.rend();it++){auto e=*it;if(e.code==17)continue;int a=get(e.a),b=get(e.b);if(e.code==33){if(v[a])v.flip(b);}else if(v[a]!=v[b]){v.flip(a);v.flip(b);}}
 // enumerate image of four linear forms with independent generators, at most16 states.
 std::array<int,4> bas{};std::vector<int> basis;for(int j=0;j<nw;j++){int x=int(f[j])|(int(g[j])<<1)|(int(l[j])<<2)|(int(r[j])<<3);int y=x;for(int k=3;k>=0;k--)if(y>>k&1){if(bas[k])y^=bas[k];else{bas[k]=y;basis.push_back(x);break;}}}
 int d=basis.size(),N=1<<d;int P=0,Qv=0;int lu=(l&u).count()&1,ru=(r&u).count()&1;for(int x=0;x<N;x++){int y=0;for(int j=0;j<d;j++)if(x>>j&1)y^=basis[j];int p=((y&1)!=0)&&((y&2)!=0);int q=(((y>>2&1)^lc^(lu&p))&((y>>3&1)^rc^(ru&p)));P|=p<<x;Qv|=q<<x;}
 // ANF non-affine quotient masks.
 auto anf=[&](int t){int z[16]{};for(int j=0;j<N;j++)z[j]=t>>j&1;for(int k=0;k<d;k++)for(int j=0;j<N;j++)if(j>>k&1)z[j]^=z[j^(1<<k)];int ret=0;for(int j=0;j<N;j++)if(__builtin_popcount(j)>1&&z[j])ret|=1<<j;return ret;};
 int pn=anf(P),qn=anf(Qv);if(!pn)return;probes++;
 int rem=0,cost=2;
 if(u==v){rem=pn^qn;cost=rem?1:0;}
 else if(qn==0||qn==pn){rem=pn;cost=1;}
 if(cost==2)return;
 if(rem){int rows[4]{};for(int j=0;j<N;j++)if(rem>>j&1){if(__builtin_popcount(j)!=2)return;int a=__builtin_ctz(j),b=__builtin_ctz(j&(j-1));rows[a]^=1<<b;rows[b]^=1<<a;}int rank=0;for(int j=0;j<d;j++){int p=rank;while(p<d&&!(rows[p]>>j&1))p++;if(p==d)continue;std::swap(rows[rank],rows[p]);for(int k=rank+1;k<d;k++)if(rows[k]>>j&1)rows[k]^=rows[rank];rank++;}if(rank>2)return;}
 out<<prev<<'\t'<<i+1<<'\t'<<nw<<'\t'<<cost<<'\t'<<pn<<'\t'<<qn<<'\t'<<(u==v)<<'\n';hit++;
};
for(U i=0;i<n[1];i++){
 uint8_t op=s[1][i];int a=0,b=0,c=0;
 if((op&48)==48){a=rd32(s[2]+a3*4);b=rd32(s[3]+a3*4);c=rd32(s[4]+a3*4);a3++;}
 else if((op&48)==32){a=rd32(s[5]+a2*4);b=rd32(s[6]+a2*4);a2++;}
 else if((op&48)==16){a=rd32(s[7]+a1*4);a1++;}
 if(op==49){if(valid)check(i,Op{op,a,b,c});valid=true;prev=i;first=Op{op,a,b,c};gap.clear();}
 else if(valid&&(op==17||op==33||op==34)&&gap.size()<8192){gap.push_back(Op{op,a,b,c});}else{valid=false;gap.clear();}
}
std::cerr<<"pair probes="<<probes<<" possible reductions="<<hit<<" width refusals="<<too_wide<<"\n";
}
