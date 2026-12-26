// Conservative measurement-delimited scratch intervals of the pinned KMB v2.
// Scratch starts zero; only an unguarded HMR ends an interval. Registered
// qubits remain fixed and unclosed intervals extend through the final gate.
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using U=uint64_t;
U u64(const uint8_t*p){U x;memcpy(&x,p,8);return x;}
unsigned u32(const uint8_t*p){unsigned x;memcpy(&x,p,4);return x;}
int main(int argc,char**argv){
 if(argc!=3){std::cerr<<"source.kmb intervals.tsv\n";return 1;}
 int fd=open(argv[1],O_RDONLY);struct stat st{};if(fd<0||fstat(fd,&st)||st.st_size<104)return 2;
 auto p=(const uint8_t*)mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED||u32(p+16)!=2)return 2;
 unsigned nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);U pos=104;
 std::vector<bool> fixed(nq,false);
 for(unsigned i=0;i<nr;i++){
  if(pos+16>U(st.st_size)||u64(p+pos)!=0)return 3;auto z=u64(p+pos+8);pos+=16;
  if(z<8||z>U(st.st_size)-pos)return 3;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);if(8+U(sl)+4*U(nv)!=z)return 3;
  for(unsigned j=0;j<nv;j++){unsigned q=u32(p+pos+8+sl+4*j);if(q&0x80000000u){q&=0x7fffffffu;if(q>=nq)return 3;fixed[q]=true;}}
  pos+=z;
 }
 const uint8_t* col[12]{};U sz[12]{};
 while(pos<U(st.st_size)){if(pos+16>U(st.st_size))return 4;auto k=u64(p+pos),z=u64(p+pos+8);pos+=16;if(k<1||k>11||col[k]||z>U(st.st_size)-pos)return 4;col[k]=p+pos;sz[k]=z;pos+=z;}
 if(sz[1]!=u64(p+32))return 4;
 std::vector<U> start(nq,UINT64_MAX);U cursor[4]{},cbit=0,ccond=0,count=0,reset=0,guarded=0;int depth=0;std::ofstream o(argv[2]);if(!o)return 5;
 for(U i=0;i<sz[1];i++){
  unsigned op=col[1][i],base=op&127,k=(base&48)/16;
  if(base&64){if(4*cbit+4>sz[8]||u32(col[8]+4*cbit)>=nb)return 4;cbit++;}
  if(op&128){if(4*ccond+4>sz[9]||u32(col[9]+4*ccond)>=nb)return 4;ccond++;}
  if(op==129){depth++;continue;}if(op==1){if(!depth)return 6;depth--;continue;}
  unsigned q[3]{};
  if(k){U j=cursor[k]++;unsigned b=k==1?7:k==2?5:2;
   for(unsigned t=0;t<k;t++){if(4*j+4>sz[b+t])return 4;q[t]=u32(col[b+t]+4*j);if(q[t]>=nq)return 4;
    if(!fixed[q[t]]&&start[q[t]]==UINT64_MAX)start[q[t]]=i;
   }
  }
  if(base==80&&!fixed[q[0]]){
   if(depth==0&&op==80){o<<q[0]<<'\t'<<start[q[0]]<<'\t'<<i+1<<"\tHMR\n";start[q[0]]=UINT64_MAX;count++;reset++;}
   else guarded++;
  }
 }
 if(depth||4*cbit!=sz[8]||4*ccond!=sz[9])return 6;
 for(unsigned k=1;k<=3;k++){unsigned b=k==1?7:k==2?5:2;for(unsigned t=0;t<k;t++)if(4*cursor[k]!=sz[b+t])return 4;}
 unsigned f=0;for(unsigned q=0;q<nq;q++){f+=fixed[q];if(start[q]!=UINT64_MAX){o<<q<<'\t'<<start[q]<<'\t'<<sz[1]<<"\tEND\n";count++;}}
 std::cerr<<"qubits="<<nq<<" registered="<<f<<" intervals="<<count<<" unguarded_resets="<<reset<<" guarded_resets="<<guarded<<"\n";
 munmap((void*)p,st.st_size);close(fd);
}
