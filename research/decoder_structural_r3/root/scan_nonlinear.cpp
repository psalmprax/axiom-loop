#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int main(int argc,char**argv){
 if(argc<3)return 1;bool permissive=argc>3&&atoi(argv[3]);int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==889||nq==900||nq==887);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<I> lastread(nq,0),lastwrite(nq,0),lastbitwrite(nb,0);
 unordered_map<I,I> prev;prev.reserve(100000);
 I barrier=0,comparisons=0,wins=0,nonlinear=0;map<U,I> counts,admitted;
 ofstream out(argv[2]);out<<"old\tnew\topcode\ta\tb\tc\tcond_plus1\tlast_barrier\tlast_bit_write\tlastwrite_a\tlastwrite_b\tlastread_a\tlastread_b\n";
 for(I t=0;t<len[1];t++){
  I i=t+1;U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  U base=op&127;for(U k=0;k<arity;k++)assert(q[k]<nq);
  if(base==1||base==18||base==80||base==3){barrier=i;if(base==80)lastbitwrite[bit]=i;continue;}
  if(base>=64){lastbitwrite[bit]=i;if(!permissive){barrier=i;}continue;}
  if(base==48||base==49){
    counts[base]++;
    if(base==48)sort(q,q+3);else if(q[0]>q[1])swap(q[0],q[1]);
    I key=(I(cond)<<38)|(I(base)<<30)|(I(q[0])<<20)|(I(q[1])<<10)|q[2];
    auto it=prev.find(key);bool win=false;
    if(it!=prev.end()){
      comparisons++;I old=it->second;
      I bound=barrier;
      if(cond)bound=max(bound,lastbitwrite[cond-1]);
      switch(base){
       case 48:bound=max({bound,lastwrite[q[0]],lastwrite[q[1]],lastwrite[q[2]]});break;
       case 49:bound=max({bound,lastwrite[q[0]],lastwrite[q[1]],lastread[q[2]]});break;
       case 17:bound=max(bound,lastread[q[0]]);break;
       case 32:bound=max({bound,lastwrite[q[0]],lastwrite[q[1]]});break;
       case 33:bound=max({bound,lastwrite[q[0]],lastread[q[1]]});break;
       case 34:bound=max({bound,lastwrite[q[0]],lastwrite[q[1]],lastread[q[0]],lastread[q[1]]});break;
      }
      if(old>=bound&&old>barrier){
       out<<old-1<<"\t"<<t<<"\t"<<op<<"\t"<<q[0]<<"\t"<<q[1]<<"\t"<<q[2]<<"\t"<<cond<<"\t"<<barrier<<"\t"<<(cond?lastbitwrite[cond-1]:0)<<"\t"<<lastwrite[q[0]]<<"\t"<<lastwrite[q[1]]<<"\t"<<lastread[q[0]]<<"\t"<<lastread[q[1]]<<"\n";
       wins++;admitted[base]++;prev.erase(it);win=true;
      }
    }
    if(!win)prev[key]=i;
  }
  switch(base){
   case 0:case 6:break;
   case 16:lastread[q[0]]=i;break;
   case 17:lastwrite[q[0]]=i;break;
   case 32:lastread[q[0]]=lastread[q[1]]=i;break;
   case 33:lastread[q[0]]=i;lastwrite[q[1]]=i;break;
   case 34:for(U k=0;k<2;k++)lastread[q[k]]=lastwrite[q[k]]=i;break;
   case 48:for(U k=0;k<3;k++)lastread[q[k]]=i;nonlinear++;break;
   case 49:lastread[q[0]]=lastread[q[1]]=i;lastwrite[q[2]]=i;nonlinear++;break;
   case 50:for(U k=0;k<3;k++)lastread[q[k]]=i;lastwrite[q[1]]=lastwrite[q[2]]=i;nonlinear++;break;
   default:cerr<<"unknown opcode "<<op<<" at "<<t<<"\n";return 2;
  }
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"instructions "<<len[1]<<" nonlinear "<<nonlinear<<" comparisons "<<comparisons<<" paired_cancels "<<wins<<" permissive "<<permissive<<"\n";
 for(auto [k,v]:counts)cout<<"base "<<k<<" examined "<<v<<" cancellation_pairs "<<admitted[k]<<"\n";
}
