#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
using Key=vector<pair<U,I>>;
struct Prev{I i=0;Key mask;bool valid=false;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);array<const unsigned char*,12>sec{};array<I,12>len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};vector<Key>G(1);vector<I>rd(nb),wr(nb);vector<Prev>P(nb);I toggles=0,comparisons=0,same=0,wins=0;ofstream out(argv[2]);
 auto mask=[&](U cond){Key k=G.back();if(cond){k.push_back({cond-1,wr[cond-1]});sort(k.begin(),k.end());k.erase(unique(k.begin(),k.end()),k.end());}return k;};
 for(I t=0;t<len[1];t++){
  I idx=t+1;U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  if(cond)rd[cond-1]=idx;
  if(op==129){G.push_back(mask(cond));continue;}if(op==1){assert(G.size()>1);G.pop_back();continue;}
  U base=op&127;
  if(base==66){
   toggles++;auto &old=P[bit];auto k=mask(cond);bool win=false;
   if(cond!=bit+1&&old.valid){comparisons++;
    if(old.mask==k){same++;if(rd[bit]<=old.i){wins++;out<<old.i-1<<" "<<t<<" "<<bit<<" "<<k.size();for(auto[b,v]:k)out<<" "<<b<<" "<<v;out<<"\n";win=true;}}
   }
   wr[bit]=idx;if(win||cond==bit+1)old.valid=false;else old={idx,move(k),true};
  }else if(base==64||base==65||base==80){P[bit].valid=false;wr[bit]=idx;}
 }
 assert(G.size()==1);cout<<"canonical_guards toggles "<<toggles<<" comparisons "<<comparisons<<" same_activation "<<same<<" wins "<<wins<<" saved "<<2*wins<<"\n";
}
