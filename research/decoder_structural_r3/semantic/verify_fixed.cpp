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
 map<I,pair<I,U>>rem;ifstream in(argv[2]);I a,b;U bit;while(in>>a>>b>>bit){assert(a<b&&b<len[1]&&bit<nb&&rem.emplace(a,make_pair(b,bit)).second);}for(auto[k,v]:rem)assert(!rem.count(v.first));
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};vector<I> pending(nb,len[1]);int depth=0;I seen=0;vector<U>removed;
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;U base=op&127;
  if(auto it=rem.find(t);it!=rem.end()){
   assert((base==64||base==65||base==66)&&it->second.second==bit);
   assert(pending[bit]==len[1]||pending[bit]==it->second.first);
   pending[bit]=it->second.first;seen++;removed.push_back(t);continue;
  }
  if(cond)assert(pending[cond-1]==len[1]); // no retained condition observes altered classical value
  if(op==129){depth++;continue;}if(op==1){depth--;assert(depth>=0);continue;}
  if((base==64||base==65||base==80)&&!cond&&depth==0){if(pending[bit]!=len[1]){assert(pending[bit]==t);pending[bit]=len[1];}}
 }
 assert(depth==0&&seen==rem.size());for(I x:pending)assert(x==len[1]);for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 ofstream out(argv[3],ios::binary);out.write((char*)removed.data(),removed.size()*4);cout<<"independently_verified_fixed_dce "<<seen<<" no_retained_read_before_overwrite_and_final_equal\n";
}
