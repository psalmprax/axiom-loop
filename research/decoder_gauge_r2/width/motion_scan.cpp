#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Move{I orig,last;U target,a,b,op,cond;};
int main(int argc,char**argv){
 if(argc!=4)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==900);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<I> qlast(nq,0),blast(nb,0);I barrier=0,lastHMR=0;
 unordered_map<I,U> starts,ends;ifstream in(argv[2]);string line;getline(in,line);U q,zero;I a,b;while(in>>q>>a>>b>>zero){starts.emplace((a<<10)|q,q);if(zero)ends.emplace((b<<10)|q,q);}
 vector<Move> pending;
 ofstream out(argv[3]);out<<"kind\tq\torig\tmove_after_or_before\top\tcond\n";
 I init=0,hmr=0;
 auto emit=[&](Move m,I t){if(t>m.orig+1){out<<"late\t"<<m.target<<"\t"<<m.orig<<"\t"<<t<<"\t"<<m.op<<"\t"<<m.cond<<"\n";init++;}};
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  U base=op&127;for(U k=0;k<arity;k++)assert(q[k]<nq);
  bool bar=base==1||base==3; // same guard stack only
  array<U,2>w{};U nw=0;
  if(base==17||base==18||base==80)w[nw++]=q[0];
  if(base==33)w[nw++]=q[1];
  if(base==49)w[nw++]=q[2];
  if(base==34){w[nw++]=q[0];w[nw++]=q[1];}
  if(base==50){w[nw++]=q[1];w[nw++]=q[2];}
  for(size_t j=0;j<pending.size();){
   auto m=pending[j];bool stop=bar;
   for(U k=0;k<arity;k++)if(q[k]==m.target)stop=true;
   for(U k=0;k<nw;k++)if(w[k]==m.a||w[k]==m.b)stop=true;
   if((op&64)&&m.cond&&bit==m.cond-1)stop=true;
   // preserve order across any HMR, even if disjoint, to enable exact native replay.
   if(base==80)stop=true;
   if(stop){emit(m,t);pending[j]=pending.back();pending.pop_back();}else j++;
  }
  if(op==80&&ends.count((t<<10)|q[0])){
    // strict lower bound after last logical quantum use, classical access,
    // condition stack barrier and previous HMR.
    I x=max({qlast[q[0]],blast[bit],barrier,lastHMR});
    if(t>x+1){out<<"early\t"<<q[0]<<"\t"<<t<<"\t"<<x<<"\t"<<op<<"\t0\n";hmr++;}
  }
  if(base==17||base==33||base==49){
   U target=q[arity-1];
   if(target>=840&&starts.count((t<<10)|target)){
    U ca=base==17?UINT32_MAX:q[0],cb=base==49?q[1]:UINT32_MAX;
    pending.push_back({t,0,target,ca,cb,op,cond});
   }
  }
  for(U k=0;k<arity;k++)qlast[q[k]]=t;
  if(op&64)blast[bit]=t;if(cond)blast[cond-1]=t;
  if(bar)barrier=t;if(base==80)lastHMR=t;
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"ops "<<len[1]<<" late_initializer_moves "<<init<<" early_HMR_moves "<<hmr<<"\n";
}
