#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Prev{I time=0;U target=0;};
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq<1024);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<I> rd(nq),wr(nq),bw(nb);I barrier=0,last_end=0,checks=0,wins=0,canc=0,share=0,merge=0;
 unordered_map<I,Prev> prev,product,combine;
 ofstream out(argv[2]);out<<"old\tnew\tkind\ta\tb\tc\td\tcond_plus1\n";
 for(I t=0;t<len[1];t++){
  I i=t+1;U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  U base=op&127;for(U k=0;k<arity;k++)assert(q[k]<nq);
  if(base==1||base==18||base>=64||base==3){barrier=i;continue;}
  if(base==48||base==49){
   U a=q[0],b=q[1],c=q[2];
   if(base==48){sort(q,q+3);a=q[0];b=q[1];c=q[2];}
   else if(a>b)swap(a,b);
   I key=(I(cond)<<32)|(I(base==49)<<30)|(I(a)<<20)|(I(b)<<10)|c;
   I pk=(I(cond)<<20)|(I(a)<<10)|b;
   I bound=max({last_end,barrier,wr[a],wr[b]});
   if(cond)bound=max(bound,bw[cond-1]);
   if(base==48)bound=max(bound,wr[c]);else bound=max({bound,wr[c],rd[c]});
   bool win=false;
   auto it=prev.find(key);
   if(it!=prev.end()){
    checks++;I old=it->second.time;
    if(old>=bound&&old>last_end&&old>barrier){
     out<<old-1<<"\t"<<t<<"\tcancel\t"<<a<<"\t"<<b<<"\t"<<c<<"\t"<<c<<"\t"<<cond<<"\n";
     win=true;canc++;
    }
   }
   if(!win&&base==49){
    auto jt=product.find(pk);
    if(jt!=product.end()){
     checks++;I old=jt->second.time;U d=jt->second.target;
     // d was prior target. No use of d or c between endpoints.
     if(d!=c&&old>=bound&&old>=rd[d]&&old>=wr[d]&&old>last_end&&old>barrier){
      out<<old-1<<"\t"<<t<<"\tshare\t"<<a<<"\t"<<b<<"\t"<<d<<"\t"<<c<<"\t"<<cond<<"\n";
      win=true;share++;
     }
    }
   }
   if(!win&&base==49){
    for(auto [common,other]:{pair<U,U>{a,b},{b,a}}){
     I ck=(I(cond)<<20)|(I(c)<<10)|common;
     auto jt=combine.find(ck);
     if(jt==combine.end())continue;
     checks++;I old=jt->second.time;U prior=jt->second.target;
     // Both CNOT wrapper wires must remain unchanged, and the target
     // may not be read or written across the original interval.
     // Temporary parity is restored at the old endpoint.
     if(prior!=other&&old>=bound&&old>=wr[prior]&&old>last_end&&old>barrier){
      out<<old-1<<"\t"<<t<<"\tmerge\t"<<common<<"\t"<<prior<<"\t"<<other<<"\t"<<c<<"\t"<<cond<<"\n";
      win=true;merge++;break;
     }
    }
   }
   if(win){wins++;last_end=i;}
   prev[key]={i,c};if(base==49){
      product[pk]={i,c};
      combine[(I(cond)<<20)|(I(c)<<10)|a]={i,b};
      combine[(I(cond)<<20)|(I(c)<<10)|b]={i,a};
   }
  }
  switch(base){
   case 0:case 6:break;
   case 16:rd[q[0]]=i;break;
   case 17:wr[q[0]]=i;break;
   case 32:rd[q[0]]=rd[q[1]]=i;break;
   case 33:rd[q[0]]=i;wr[q[1]]=i;break;
   case 34:for(U k=0;k<2;k++)rd[q[k]]=wr[q[k]]=i;break;
   case 48:for(U k=0;k<3;k++)rd[q[k]]=i;break;
   case 49:rd[q[0]]=rd[q[1]]=i;wr[q[2]]=i;break;
   case 50:for(U k=0;k<3;k++)rd[q[k]]=i;wr[q[1]]=wr[q[2]]=i;break;
   default:cerr<<"unknown "<<op<<"\n";return 2;
  }
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"ops "<<len[1]<<" checks "<<checks<<" disjoint wins "<<wins<<" cancel "<<canc<<" share "<<share<<" merge "<<merge<<" static T saved "<<2*canc+share+merge<<"\n";
}
