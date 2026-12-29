// R39 optimistic diagnostic only. Place HMR just after last quantum-wire use
// at a depth-zero boundary, deliberately ignoring classical destination-bit
// hazards as if exact SSA renaming were free. DO NOT emit these moves without
// independent classical def/use renaming proof. No source modification.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using U=uint64_t;
uint32_t u32(const char*p){uint32_t x;std::memcpy(&x,p,4);return x;}
U u64(const char*p){U x;std::memcpy(&x,p,8);return x;}
int main(int argc,char**argv){
 if(argc!=2)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};
 if(fd<0||fstat(fd,&st)||st.st_size<104)return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED||u32(p+16)!=2)return 3;
 size_t pos=104;U size=st.st_size;unsigned nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);std::vector<bool> fixed(nq,false);
 for(unsigned i=0;i<nr;i++){
  if(pos+16>size||u64(p+pos)!=0)return 4;U bytes=u64(p+pos+8);pos+=16;
  if(bytes<8||bytes>size-pos)return 4;unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  if(8+U(sl)+4*U(nv)!=bytes)return 4;
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u){if((w&0x7fffffffu)>=nq)return 4;fixed[w&0x7fffffffu]=true;}}pos+=bytes;
 }
 std::array<const char*,12>sec{};std::array<U,12>n{};
 while(pos<size){if(pos+16>size)return 4;U k=u64(p+pos),b=u64(p+pos+8);if(k<1||k>11||sec[k]||b>size-pos-16)return 4;n[k]=b;sec[k]=p+pos+16;pos+=16+b;}
 if(n[1]!=u64(p+32))return 4;for(int k=1;k<=11;k++)if(!sec[k])return 4;
 std::vector<U>last_q(nq),last_b(nb);std::vector<bool>flag_q(nq),flag_b(nb);
 std::vector<unsigned>pending_q,pending_b;unsigned depth=0;U c3=0,c2=0,c1=0,cbit=0,ccond=0,moves=0;
 auto note_q=[&](unsigned q,U end){if(!depth)last_q[q]=end;else if(!flag_q[q]){flag_q[q]=true;pending_q.push_back(q);}};
 auto note_b=[&](unsigned b,U end){if(!depth)last_b[b]=end;else if(!flag_b[b]){flag_b[b]=true;pending_b.push_back(b);}};
 for(U i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127,ar=(base&48)/16,qs[3]={};int b=-1,c=-1;
  if(ar==3){for(int j=0;j<3;j++){if(c3*4+4>n[j+2])return 4;qs[j]=u32(sec[j+2]+4*c3);}c3++;}
  else if(ar==2){if(c2*4+4>n[5]||c2*4+4>n[6])return 4;qs[0]=u32(sec[5]+4*c2);qs[1]=u32(sec[6]+4*c2++);}
  else if(ar==1){if(c1*4+4>n[7])return 4;qs[0]=u32(sec[7]+4*c1++);}
  for(unsigned j=0;j<ar;j++)if(qs[j]>=nq)return 4;
  if(o&64){if(cbit*4+4>n[8])return 4;b=u32(sec[8]+4*cbit++);if(b<0||unsigned(b)>=nb)return 4;}
  if(o&128){if(ccond*4+4>n[9])return 4;c=u32(sec[9]+4*ccond++);if(c<0||unsigned(c)>=nb)return 4;}
  if(o==129){depth++;note_b(c,i+1);continue;}
  if(o==1){if(!depth)return 5;depth--;if(!depth){for(auto x:pending_q){last_q[x]=i+1;flag_q[x]=false;}for(auto x:pending_b){last_b[x]=i+1;flag_b[x]=false;}pending_q.clear();pending_b.clear();}continue;}
  if(o==80&&!depth&&!fixed[qs[0]]&&last_q[qs[0]]){U dest=last_q[qs[0]];if(dest<i){std::cout<<i<<'\t'<<dest<<'\t'<<qs[0]<<'\t'<<b<<'\n';moves++;}}
  for(unsigned j=0;j<ar;j++)note_q(qs[j],i+1);if(b>=0)note_b(b,i+1);if(c>=0)note_b(c,i+1);
 }
 if(depth||c3*4!=n[2]||c3*4!=n[3]||c3*4!=n[4]||c2*4!=n[5]||c2*4!=n[6]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])return 7;
 std::cerr<<"proposed "<<moves<<" unconditional HMR advances\n";
}
