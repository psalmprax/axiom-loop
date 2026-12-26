// Screen unguarded CCX gates for equal quadratic control planes,
// transporting the first update through affine and proven commuting CCX gates.
// No assumptions about initial values. Output is proposals, not a certificate.
#include <algorithm>
#include <bitset>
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
using namespace std;
constexpr int MAXQ=2048;
using Bits=bitset<MAXQ>;
uint64_t u64(const uint8_t*p){uint64_t x;memcpy(&x,p,8);return x;}
uint32_t u32(const uint8_t*p){uint32_t x;memcpy(&x,p,4);return x;}
int main(int argc,char**argv){
 if(argc!=3){cerr<<"source.kmb proposals.tsv\n";return 2;}
 int fd=open(argv[1],O_RDONLY); if(fd<0)throw runtime_error("open");
 struct stat st{}; if(fstat(fd,&st))throw runtime_error("stat");
 auto d=(const uint8_t*)mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);
 if(d==MAP_FAILED||st.st_size<104||u32(d+16)!=2)throw runtime_error("header");
 unsigned nq=u32(d+20),nr=u32(d+28); if(nq>MAXQ)throw runtime_error("width");
 uint64_t pos=104;
 for(unsigned i=0;i<nr;i++){if(pos+16>uint64_t(st.st_size))throw runtime_error("register");pos+=16+u64(d+pos+8);}
 const uint8_t* col[12]{};uint64_t sz[12]{};
 while(pos<uint64_t(st.st_size)){if(pos+16>uint64_t(st.st_size))throw runtime_error("section");auto k=u64(d+pos),n=u64(d+pos+8);
  if(k<1||k>11||col[k]||n>uint64_t(st.st_size)-pos-16)throw runtime_error("column");
  col[k]=d+pos+16;sz[k]=n;pos+=16+n;}
 if(sz[1]!=u64(d+32))throw runtime_error("instruction count");
 uint64_t idx[4]{},proposals=0,pairs=0,maxspan=0,ccx=0;
 struct Term{uint64_t start; Bits a,b,v; bool ca=false,cb=false;};
 vector<Term> active; active.reserve(256);
 ofstream out(argv[2]);if(!out)throw runtime_error("output");
 auto swapbit=[](Bits& s,unsigned x,unsigned y){bool t=s[x];s[x]=s[y];s[y]=t;};
 for(uint64_t i=0;i<sz[1];i++){
  uint8_t op=col[1][i],k=(op&48)/16; unsigned q[3]{};
  if(k){uint64_t j=idx[k]++;unsigned base=k==1?7:k==2?5:2;
   for(unsigned t=0;t<k;t++){if(4*j+4>sz[base+t])throw runtime_error("operand");q[t]=u32(col[base+t]+4*j);if(q[t]>=nq)throw runtime_error("qubit");}}
  if(!active.empty()&&i-active.front().start>20000)
   active.erase(remove_if(active.begin(),active.end(),[&](const Term& z){return i-z.start>20000;}),active.end());
  if(op==49){
   ++ccx;
   Bits plane;plane[q[0]]=plane[q[1]]=true;
   bool fused=false;
   for(const auto& z:active){
    ++pairs;const auto &a=z.a,&b=z.b,&v=z.v;
    if((a&~plane).none()&&(b&~plane).none()&&a.any()&&b.any()&&a!=b&&!v[q[0]]&&!v[q[1]]){
     out<<z.start<<'\t'<<i+1<<'\t'<<q[0]<<'\t'<<q[1]<<'\t'<<q[2]<<'\t'
        <<(int(a[q[0]])+2*int(a[q[1]]))<<'\t'<<(int(b[q[0]])+2*int(b[q[1]]))<<'\t'<<z.ca<<'\t'<<z.cb<<'\t';
     for(unsigned j=0;j<nq;j++)if(v[j])out<<j<<',';
     out<<'\n'; ++proposals;maxspan=max(maxspan,i-z.start+1);fused=true;break;
    }
   }
   if(fused){active.clear();continue;}
   // Retain only updates that provably commute with this intervening CCX.
   active.erase(remove_if(active.begin(),active.end(),[&](const Term& z){
    return z.a[q[2]]||z.b[q[2]]||z.v[q[0]]||z.v[q[1]];
   }),active.end());
   if(active.size()==128)active.erase(active.begin());
   Term z;z.start=i;z.a[q[0]]=z.b[q[1]]=z.v[q[2]]=true;active.push_back(z);
  }else if(op==33){
   for(auto& z:active){z.a[q[0]]=z.a[q[0]]^z.a[q[1]];z.b[q[0]]=z.b[q[0]]^z.b[q[1]];z.v[q[1]]=z.v[q[1]]^z.v[q[0]];}
  }else if(op==34){for(auto& z:active){swapbit(z.a,q[0],q[1]);swapbit(z.b,q[0],q[1]);swapbit(z.v,q[0],q[1]);}}
  else if(op==17){for(auto& z:active){z.ca^=z.a[q[0]];z.cb^=z.b[q[0]];}}
  else active.clear();
 }
 for(unsigned k=1;k<=3;k++){unsigned base=k==1?7:k==2?5:2;for(unsigned t=0;t<k;t++)if(4*idx[k]!=sz[base+t])throw runtime_error("unconsumed column");}
 cerr<<"unconditional_ccx="<<ccx<<" commuting_pairs="<<pairs<<" proposals="<<proposals<<" max_span="<<maxspan<<"\n";
 munmap((void*)d,st.st_size);close(fd);
}
