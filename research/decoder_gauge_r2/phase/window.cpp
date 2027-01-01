#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Gate{I i;U op,a,b,c,cond,bit;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==900);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<Gate> w; I nblocks=0,cczs=0,ncc=0,maxlen=0,npairs=0;map<I,I> hist;ofstream out(argv[2]);
 auto flush=[&](){if(ncc){nblocks++;hist[ncc]++;npairs+=ncc*(ncc-1)/2;maxlen=max(maxlen,(I)w.size());if(ncc>=2){out<<"BLOCK "<<w.front().i<<" "<<w.back().i<<" "<<ncc<<"\n";for(auto g:w)out<<g.i<<" "<<g.op<<" "<<g.a<<" "<<g.b<<" "<<g.c<<"\n";}}w.clear();ncc=0;};
 int depth=0;
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  if(op==129){flush();depth++;continue;}
  if(op==1){flush();depth--;assert(depth>=0);continue;}
  if(op==48)cczs++;
  if((op==16||op==17||op==32||op==33||op==34||op==48||op==0)){
   if(op==48){ncc++;}
   // drop prefix before first CCZ, anchor frame at first CCZ
   if(ncc)w.push_back({t,op,q[0],q[1],q[2],cond,bit});
  }else flush();
 }
 flush();assert(depth==0);
 cout<<"total CCZ "<<cczs<<" eligible blocks "<<nblocks<<" pairs "<<npairs<<" maxlen "<<maxlen<<"\n"; for(auto [k,v]:hist)cout<<k<<" "<<v<<"\n";
}
