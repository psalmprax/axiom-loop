#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);array<const unsigned char*,12>sec{};array<I,12>len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};I start=stoull(argv[2]),stop=stoull(argv[3]);vector<U>G;
 for(I t=0;t<min(stop,len[1]);t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  if(t>=start){cout<<t<<" "<<op<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<" "<<bit<<" "<<cond<<" "<<G.size();for(U g:G)cout<<" "<<g;cout<<"\n";}
  if(op==129)G.push_back(cond);if(op==1)G.pop_back();
 }
}
