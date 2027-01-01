#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U v;memcpy(&v,p,4);return v;}
I r8(const unsigned char*p){I v;memcpy(&v,p,8);return v;}
struct Gate{I i;U a,b,t,cond;};
I k2(U a,U b){return (I(a)<<16)|b;}
I k3(U a,U b,U t){return (I(a)<<32)|(I(b)<<16)|t;}
int main(int argc,char**argv){
 if(argc!=3)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;
 auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nr=r4(p+28);assert(nq==889);
 I pos=104;for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<I> lastread(nq,0),lastwrite(nq,0);
 unordered_map<I,Gate> exact,samecontrols,sametarget,phase;
 I barrier=0,last_end=0,ccx=0,ccz=0,nwin=0,comp=0,scope_count=0;map<string,I> kinds;
 ofstream out(argv[2]);out<<"old\tnew\tkind\ta\tb\tt\tc\td\tu\tbarrier\tlastwrite_a\tlastwrite_b\tlastread_t\tcondition_bit_plus1\n";
 auto trygate=[&](const Gate&A,const Gate&B,string kind){
  comp++;
  if(A.i<=last_end||A.i<=barrier)return false;
  bool ok=kind=="phase_cancel"?max({lastwrite[A.a],lastwrite[A.b],lastwrite[A.t]})<=A.i:max({lastwrite[A.a],lastwrite[A.b],lastread[A.t]})<=A.i;
  if(!ok)return false;
  out<<A.i-1<<"\t"<<B.i-1<<"\t"<<kind<<"\t"<<A.a<<"\t"<<A.b<<"\t"<<A.t<<"\t"<<B.a<<"\t"<<B.b<<"\t"<<B.t<<"\t"<<barrier<<"\t"<<lastwrite[A.a]<<"\t"<<lastwrite[A.b]<<"\t"<<lastread[A.t]<<"\t"<<A.cond<<"\n";
  nwin++;kinds[kind]++;last_end=B.i;return true;
 };
 for(I j=0;j<len[1];j++){
  I i=j+1;U op=sec[1][j],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  if((op/64)%2)next(8);U cond=op>=128?next(9)+1:0;U base=op&127;
  for(U x=0;x<arity;x++)assert(q[x]<nq);
  if(base==1||base==18||base>=64){barrier=i;scope_count++;continue;} // guard scope transition or classical write/reset/measure
  switch(base){
  case 0:case 6:break; // inert metadata
  case 16:lastread[q[0]]=i;break;
  case 17:lastwrite[q[0]]=i;break;
  case 32:lastread[q[0]]=lastread[q[1]]=i;break;
  case 33:lastread[q[0]]=i;lastwrite[q[1]]=i;break;
  case 34:for(U k=0;k<2;k++)lastread[q[k]]=lastwrite[q[k]]=i;break;
  case 48:{
    ccz++;sort(q,q+3);Gate B{i,q[0],q[1],q[2],cond};auto k=(I(cond)<<48)|k3(B.a,B.b,B.t);auto it=phase.find(k);
    if(it!=phase.end())trygate(it->second,B,"phase_cancel");
    phase[k]=B;for(U k=0;k<3;k++)lastread[q[k]]=i;break;
  }
  case 49:{
    ccx++;if(q[0]>q[1])swap(q[0],q[1]);Gate B{i,q[0],q[1],q[2],cond};bool won=false;
    auto k=(I(cond)<<48)|k3(B.a,B.b,B.t);auto it=exact.find(k);
    if(it!=exact.end())won=trygate(it->second,B,"ccx_cancel");
    auto kct=(I(cond)<<48)|k2(B.a,B.b);auto ic=samecontrols.find(kct);
    if(!won&&ic!=samecontrols.end()&&ic->second.t!=B.t)won=trygate(ic->second,B,"common_controls");
    for(U c:{B.a,B.b})if(!won){auto kt=(I(cond)<<48)|k2(B.t,c);auto iz=sametarget.find(kt);if(iz!=sametarget.end()&&(iz->second.a!=B.a||iz->second.b!=B.b))won=trygate(iz->second,B,"common_target_control");}
    exact[k]=B;samecontrols[kct]=B;sametarget[(I(cond)<<48)|k2(B.t,B.a)]=B;sametarget[(I(cond)<<48)|k2(B.t,B.b)]=B;
    lastread[B.a]=lastread[B.b]=i;lastwrite[B.t]=i;break;
  }
  case 50: for(U k=0;k<3;k++)lastread[q[k]]=i;lastwrite[q[1]]=lastwrite[q[2]]=i;break;
  default:cerr<<"unknown opcode "<<op<<" at "<<j<<"\n";return 2;
  }
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"instructions "<<len[1]<<" ccx "<<ccx<<" ccz "<<ccz<<" comparisons "<<comp<<" barriers "<<scope_count<<" exact_nonoverlap_wins "<<nwin<<"\n";
 for(auto [k,v]:kinds)cout<<k<<" "<<v<<"\n";
}
