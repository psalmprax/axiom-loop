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
 ix=len;auto prev=[&](int k){assert(ix[k]>=4);ix[k]-=4;return r4(sec[k]+ix[k]);};vector<uint8_t>live(nb,1);vector<I>over(nb,len[1]);vector<U>removed;int depth=0;map<U,I> hist;ofstream out(argv[2]);
 for(I t=len[1];t-->0;){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=prev(7);else if(arity==2){q[0]=prev(5);q[1]=prev(6);}else if(arity==3){q[0]=prev(2);q[1]=prev(3);q[2]=prev(4);}
  U bit=0,cond=0;if(op&64)bit=prev(8);if(op&128)cond=prev(9)+1;U base=op&127;
  if(op==1){depth++;continue;}if(op==129){depth--;assert(depth>=0&&cond);live[cond-1]=1;continue;}
  if((base==64||base==65||base==66)&&!live[bit]){
   assert(over[bit]<len[1]);removed.push_back(t);hist[base]++;out<<t<<" "<<over[bit]<<" "<<bit<<"\n";
   continue; // read of discarded condition not an observation
  }
  if((base==64||base==65||base==80)&&!cond&&depth==0){live[bit]=0;over[bit]=t;}
  if(cond)live[cond-1]=1;
 }
 assert(depth==0);for(int k=2;k<=9;k++)assert(ix[k]==0);
 reverse(removed.begin(),removed.end());ofstream ixout(argv[3],ios::binary);ixout.write((char*)removed.data(),removed.size()*4);
 cout<<"fixed_dce_removed "<<removed.size()<<"\n";for(auto[k,v]:hist)cout<<k<<" "<<v<<"\n";
}
