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
static constexpr int Q=1024,Words=16;using Bits=std::array<U,Words>;
struct Facts{Bits z{},o{};};
int main(int argc,char**argv){if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};fstat(fd,&st);auto m=(const uint8_t*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);int nq=rd32(m+20),nb=rd32(m+24);if(nq>Q)return 3;U p=104;std::vector<int8_t> v(nq,0),bval(nb,0);for(U i=0;i<rd32(m+28);i++){U n=rd64(m+p+8);unsigned sl=rd32(m+p+16),nv=rd32(m+p+20);for(unsigned j=0;j<nv;j++){uint32_t w=rd32(m+p+24+sl+4*j);if(w>>31)v[w&0x7fffffff]=-1;else bval[w]=-1;}p+=16+n;}
std::array<const uint8_t*,12>s{};std::array<U,12> n{};while(p<U(st.st_size)){auto k=rd64(m+p),l=rd64(m+p+8);if(k>=12)return 2;s[k]=m+p+16;n[k]=l;p+=16+l;}
std::vector<Facts> F(nq);std::vector<int64_t> origin(nq,-1),lastzero(nq,-1);std::array<U,Words> live{};U born=0,proposals=0;std::ofstream out(argv[2]);out<<"op\tflag\tflag_origin\tother\tvalue\ttarget\n";
auto mask=[](int f){return U(1)<<(f%64);};auto get=[&](const Bits&x,int f){return bool(x[f/64]&mask(f));};
auto clear=[&](int f){if(origin[f]<0)return;int w=f/64;U z=~mask(f);for(auto& x:F){x.z[w]&=z;x.o[w]&=z;}live[w]&=z;origin[f]=-1;};
auto make=[&](int t,int a,int b,U i){int w=t/64;U bit=mask(t);clear(t);live[w]|=bit;origin[t]=i;born++; // under t=1, a=b=1. Inherit any live antecedent implications.
 for(int q=0;q<nq;q++){
  bool z=(origin[a]>=0 && get(F[q].z,a)) ||(origin[b]>=0 && get(F[q].z,b)) ||v[q]==0;
  bool o=(origin[a]>=0 && get(F[q].o,a)) ||(origin[b]>=0 && get(F[q].o,b)) ||v[q]==1 ||q==a||q==b||q==t;
  if(q==t)z=false;
  if(z&&!o)F[q].z[w]|=bit;else if(o&&!z)F[q].o[w]|=bit;
 }
};
auto fact=[&](int q,int j){if(v[q]==0)return std::pair<U,U>{live[j],0};if(v[q]==1)return std::pair<U,U>{0,live[j]};return std::pair<U,U>{F[q].z[j],F[q].o[j]};};
auto update=[&](int t,int a,int b,int8_t guard,int type,U i){ // type0 X,1 CX,2 CCX,3 HMR
 if(guard==0)return;int8_t d=1;if(type==1)d=v[a];if(type==2)d=(v[a]==0||v[b]==0)?0:(v[a]==1&&v[b]==1)?1:-1;
 if(type!=3&&d==0)return;
 int8_t old=v[t];clear(t);
 for(int j=0;j<Words;j++){
  auto [z,o]=fact(t,j); U dz=0,do1=live[j];
  if(type==1){auto [az,ao]=fact(a,j);dz=az;do1=ao;}
  else if(type==2){auto [az,ao]=fact(a,j);auto [bz,bo]=fact(b,j);dz=az|bz;do1=ao&bo;}
  if(type==3){F[t].z[j]=guard==1?live[j]:z;F[t].o[j]=0;}
  else if(guard==1){F[t].z[j]=(z&dz)|(o&do1);F[t].o[j]=(z&do1)|(o&dz);}
  else{F[t].z[j]=z&dz;F[t].o[j]=o&dz;}
 }
 if(type==3)v[t]=guard==1?0:old==0?0:-1;
 else if(guard==1)v[t]=old>=0&&d>=0?old^d:-1;
 else v[t]=d==0?old:-1;
 if(v[t]==0)lastzero[t]=i;
 if(type==2&&old==0&&guard==1&&d<0)make(t,a,b,i);
};
U c3=0,c2=0,c1=0,cbit=0,ccond=0;std::vector<int8_t> guards{1};auto land=[](int8_t a,int8_t b)->int8_t{return a==0||b==0?0:a==1&&b==1?1:-1;};
for(U i=0;i<n[1];i++){
 uint8_t op=s[1][i],base=op&127;int a=0,b=0,c=0;int8_t guard=guards.back();if(op&128)guard=land(guard,bval[rd32(s[9]+4*ccond++)]);
 if(op==129){guards.push_back(guard);continue;}if(op==1){guards.pop_back();continue;}
 if((op&48)==48){a=rd32(s[2]+c3*4);b=rd32(s[3]+c3*4);c=rd32(s[4]+c3*4);c3++;}
 else if((op&48)==32){a=rd32(s[5]+c2*4);b=rd32(s[6]+c2*4);c2++;}
 else if((op&48)==16){a=rd32(s[7]+c1*4);c1++;}
 int bit=base&64?rd32(s[8]+4*cbit++):-1;
 if(base==49&&guard!=0){for(auto [f,x]:{std::pair<int,int>{a,b},{b,a}}){if(origin[f]>=0){int k=get(F[x].z,f)?0:get(F[x].o,f)?1:-1;if(k>=0){out<<i<<'\t'<<f<<'\t'<<origin[f]<<'\t'<<x<<'\t'<<k<<'\t'<<c<<'\n';proposals++;break;}}}}
 switch(base){
 case 17:update(a,0,0,guard,0,i);break;
 case 33:update(b,a,0,guard,1,i);break;
 case 49:update(c,a,b,guard,2,i);break;
 case 80:update(a,0,0,guard,3,i);if(guard!=0)bval[bit]=-1;break;
 case 34: if(guard!=0){clear(a);clear(b);if(guard==1){std::swap(v[a],v[b]);std::swap(F[a],F[b]);}else{for(int j=0;j<Words;j++){F[a].z[j]&=F[b].z[j];F[b].z[j]=F[a].z[j];F[a].o[j]&=F[b].o[j];F[b].o[j]=F[a].o[j];}if(v[a]!=v[b])v[a]=v[b]=-1;}}break;
 case 64:if(guard==1)bval[bit]=0;else if(guard<0&&bval[bit]!=0)bval[bit]=-1;break;
 case 65:if(guard==1)bval[bit]=1;else if(guard<0&&bval[bit]!=1)bval[bit]=-1;break;
 case 66:if(guard==1&&bval[bit]>=0)bval[bit]^=1;else if(guard<0)bval[bit]=-1;break;
 case 0:case 16:case 32:case 48:case 6:break;
 default:std::cerr<<"unknown op "<<int(op)<<" at "<<i<<"\n";return 5;
 }
}
std::cerr<<"flag origins="<<born<<" proposals="<<proposals<<"\n";
}
