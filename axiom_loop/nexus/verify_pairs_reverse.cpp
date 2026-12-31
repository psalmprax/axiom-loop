#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Pair{U a,b,opcode,q0,q1,cond;};
int main(int argc,char**argv){
 if(argc!=4)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==889);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;ix[k]=n;pos+=n;}
 U N=len[1];vector<U> links(N,0);vector<Pair> pairs;pairs.reserve(3500000);
 ifstream tab(argv[2]);string line;getline(tab,line);
 while(getline(tab,line)){
  istringstream s(line);Pair P;assert(s>>P.a>>P.b>>P.opcode>>P.q0>>P.q1>>P.cond);
  assert(P.a<P.b&&P.b<N&&P.q0<nq&&P.q1<nq&&P.cond<=nb);
  assert(!links[P.a]&&!links[P.b]);pairs.push_back(P);links[P.a]=links[P.b]=pairs.size();
 }
 auto previous=[&](int k){assert(ix[k]>=4);ix[k]-=4;return r4(sec[k]+ix[k]);};
 vector<U> futureRead(nq,N),futureWrite(nq,N),futureBit(nb,N);
 U barrier=N;I endpoints=0,verified=0;map<U,I> counts;
 for(I j=N;j>0;j--){
  U t=j-1,op=sec[1][t],arity=(op&48)/16;U q[3]{};
  if(arity==1)q[0]=previous(7);else if(arity==2){q[0]=previous(5);q[1]=previous(6);}else if(arity==3){q[0]=previous(2);q[1]=previous(3);q[2]=previous(4);}
  U bit=0,cond=0;if(op&64)bit=previous(8);if(op&128)cond=previous(9)+1;
  U base=op&127;for(U k=0;k<arity;k++)assert(q[k]<nq);
  if(links[t]){
   auto A=pairs[links[t]-1];U a=q[0],b=q[1];if(base==32||base==34){if(a>b)swap(a,b);}
   assert(op==A.opcode&&a==A.q0&&b==A.q1&&cond==A.cond);
   assert(base==16||base==17||base==32||base==33||base==34);endpoints++;
   if(t==A.a){
    assert(barrier>=A.b);if(cond)assert(futureBit[cond-1]>=A.b);
    // Reverse earliest-conflict certificate, independent from producer's
    // forward last-access tables. The intervening gates preserve the first
    // gate's controls and do not read its target, or preserve diagonal support.
    bool ok=false;
    if(base==16)ok=futureWrite[a]>=A.b;
    if(base==17)ok=futureRead[a]>=A.b;
    if(base==32)ok=futureWrite[a]>=A.b&&futureWrite[b]>=A.b;
    if(base==33)ok=futureWrite[a]>=A.b&&futureRead[b]>=A.b;
    if(base==34)ok=min({futureWrite[a],futureWrite[b],futureRead[a],futureRead[b]})>=A.b;
    assert(ok);verified++;counts[base]++;
   }else assert(t==A.b);
  }
  if(base==1||base==18||base==80||base==3){barrier=t;if(base==80)futureBit[bit]=t;continue;}
  if(base>=64){futureBit[bit]=t;barrier=t;continue;}
  switch(base){
   case 0:case 6:break;
   case 16:futureRead[q[0]]=t;break;
   case 17:futureWrite[q[0]]=t;break;
   case 32:futureRead[q[0]]=futureRead[q[1]]=t;break;
   case 33:futureRead[q[0]]=futureRead[q[0]]<t?futureRead[q[0]]:t;futureWrite[q[1]]=t;break;
   case 34:for(U k=0;k<2;k++)futureRead[q[k]]=futureWrite[q[k]]=t;break;
   case 48:for(U k=0;k<3;k++)futureRead[q[k]]=t;break;
   case 49:futureRead[q[0]]=futureRead[q[1]]=t;futureWrite[q[2]]=t;break;
   case 50:for(U k=0;k<3;k++)futureRead[q[k]]=t;futureWrite[q[1]]=futureWrite[q[2]]=t;break;
   default:cerr<<"unknown opcode "<<op<<" at "<<t<<"\n";return 2;
  }
 }
 for(int k=2;k<=9;k++)assert(ix[k]==0);
 assert(verified==pairs.size()&&endpoints==2*pairs.size());
 ofstream out(argv[3],ios::binary);
 for(U t=0;t<N;t++)if(links[t])out.write((char*)&t,4);
 cout<<"verified_pairs "<<verified<<" checked_endpoints "<<endpoints<<" all_section_operand_streams_reversed_exactly 1\n";for(auto[k,v]:counts)cout<<"base "<<k<<" pairs "<<v<<"\n";
}
