#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Prev{I i=0,guard=0,cond_version=0;U cond=0;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);array<const unsigned char*,12>sec{};array<I,12>len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};vector<I>guard{0},wr(nb);vector<vector<Prev>>P(nb);I stores=0,dead=0,unconditional=0,conditional=0;ofstream out(argv[2]);
 for(I t=0;t<len[1];t++){
  I idx=t+1;U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  if(cond)P[cond-1].clear(); // read by another operation, don't erase any pending stores
  if(op==129){guard.push_back(idx);continue;}if(op==1){assert(guard.size()>1);guard.pop_back();continue;}
  U base=op&127;
  if(base==64||base==65||base==80){
   auto &v=P[bit];
   if(guard.back()==0&&!cond){
      for(auto old:v){out<<old.i-1<<" "<<t<<" "<<bit<<" unconditional\n";dead++;unconditional++;}
      v.clear();
   }else if(cond!=bit+1){
      // A maximal suffix of unread writes sharing exactly the current activation.
      // Stop at first different activation because that earlier write could survive.
      while(!v.empty()){
       auto old=v.back();if(old.guard!=guard.back()||old.cond!=cond||(cond&&old.cond_version!=wr[cond-1]))break;
       out<<old.i-1<<" "<<t<<" "<<bit<<" same_guard\n";dead++;conditional++;v.pop_back();
      }
   }
   wr[bit]=idx;
   if(base==80){P[bit].clear();continue;} // preserve HMR no matter what
   stores++;v.push_back({idx,guard.back(),cond?wr[cond-1]:0,cond});
  }else if(base==66){wr[bit]=idx;stores++;P[bit].push_back({idx,guard.back(),cond?wr[cond-1]:0,cond});}
 }
 assert(guard.size()==1);
 cout<<"stores "<<stores<<" dead "<<dead<<" unconditional "<<unconditional<<" conditional "<<conditional<<"\n";
}
