#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Event{I i;U op;vector<U> q;U cond;int depth;};
struct Last{I i=0;U a=0,b=0;bool valid=false;vector<Event> ev;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==900);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<Last> last(nq);vector<I> wr(nq,0);int depth=0;I comparisons=0,wins=0,total_save=0,phase_hits=0,overbudget=0,arity4=0;ofstream out(argv[2]);
 auto invalidate=[&](U q){last[q].valid=false;last[q].ev.clear();};
 auto read=[&](U q){invalidate(q);};auto write=[&](U q,I i){invalidate(q);wr[q]=i;};
 for(I t=0;t<len[1];t++){
  I idx=t+1;U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  if(op==129){depth++;continue;}
  if(op==1){depth--;assert(depth>=0);continue;}
  U base=op&127;
  if(base==49){
   U a=min(q[0],q[1]),b=max(q[0],q[1]),target=q[2];auto &old=last[target];
   if(op==49&&depth==0&&old.valid&&old.a==a&&old.b==b&&wr[a]<=old.i&&wr[b]<=old.i){
    comparisons++;bool good=true;int nt=0;vector<pair<Event,vector<U>>> emit;
    for(auto e:old.ev){vector<U> supp{a,b};for(U z:e.q)if(z!=target&&find(supp.begin(),supp.end(),z)==supp.end())supp.push_back(z);
     if(supp.size()>3){good=false;break;}if(supp.size()==3)nt++;emit.push_back({e,supp});}
    if(!good)arity4++;else if(nt>=2)overbudget++;else if(!old.ev.empty()){
      phase_hits++;wins++;total_save+=2-nt;
      out<<"PAIR "<<old.i-1<<" "<<t<<" "<<a<<" "<<b<<" "<<target<<" "<<2-nt<<" "<<emit.size()<<"\n";
      for(auto [e,s]:emit){out<<"ADD "<<e.i-1<<" "<<e.op<<" "<<e.cond<<" "<<e.depth<<" "<<s.size();for(U z:s)out<<" "<<z;out<<"\n";}
      old.valid=false;old.ev.clear();
      // Keep writes/reads conservative for disjoint certificates; don't re-use old endpoint
      read(a);read(b);write(target,idx);continue;
    }
   }
   read(a);read(b);write(target,idx);
   if(op==49&&depth==0)last[target]={idx,a,b,true,{}};
   continue;
  }
  switch(base){
   case 16:case 32:case 48:
    for(U j=0;j<arity;j++)if(last[q[j]].valid){if(last[q[j]].ev.size()>=2)invalidate(q[j]);else last[q[j]].ev.push_back({idx,op,vector<U>(q,q+arity),cond,depth});}break;
   case 17:case 18:case 80:write(q[0],idx);break;
   case 33:read(q[0]);write(q[1],idx);break;
   case 34:write(q[0],idx);write(q[1],idx);break;
   case 50:read(q[0]);write(q[1],idx);write(q[2],idx);break;
   case 0:case 64:case 65:case 66:break;
   default:cerr<<"unknown "<<op<<"\n";return 2;
  }
 }
 assert(depth==0);
 cout<<"comparisons "<<comparisons<<" phase_hits "<<phase_hits<<" wins "<<wins<<" T_saved "<<total_save<<" overbudget "<<overbudget<<" arity4 "<<arity4<<"\n";
}
