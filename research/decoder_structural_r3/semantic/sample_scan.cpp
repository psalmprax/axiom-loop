#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}array<const unsigned char*,12> sec{};array<I,12>len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<I> Q(nq),B(nb),G{~I(0)};mt19937_64 rng(stoull(argv[2]));for(auto&q:Q)q=rng();for(auto&b:B)b=rng();
 I cnt=0,active=0,zero=0,one=0,eq=0,comp=0;map<string,I> hist;ofstream out(argv[3]);
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  I g=G.back();if(cond)g&=B[cond-1];U base=op&127;
  if(op==129){G.push_back(g);continue;}if(op==1){assert(G.size()>1);G.pop_back();continue;}
  if(base==48||base==49||base==50){
   cnt++;active+=__builtin_popcountll(g);
   auto emit=[&](string why,U a,U b){out<<t<<" "<<why<<" "<<a<<" "<<b<<" "<<__builtin_popcountll(g)<<"\n";hist[why]++;};
   if(__builtin_popcountll(g)>=8){
    U lim=base==49?2:(base==48?3:1);
    for(U j=0;j<lim;j++){I x=Q[q[j]]&g;if(x==0)emit("zero",j,0);if(x==g)emit("one",j,0);}
    for(U j=0;j<lim;j++)for(U k=j+1;k<lim;k++){I x=(Q[q[j]]^Q[q[k]])&g;if(!x)emit("equal",j,k);if(x==g)emit("comp",j,k);}
    if(base==50){I d=(Q[q[1]]^Q[q[2]])&g;if(!d)emit("swap_equal",1,2);if(d==g)emit("swap_comp",1,2);}
   }
   if(base==49)Q[q[2]]^=g&Q[q[0]]&Q[q[1]];
   if(base==50){I d=g&Q[q[0]]&(Q[q[1]]^Q[q[2]]);Q[q[1]]^=d;Q[q[2]]^=d;}
   continue;
  }
  switch(base){
  case 17:Q[q[0]]^=g;break;case 18:Q[q[0]]&=~g;break;case 33:Q[q[1]]^=g&Q[q[0]];break;
  case 34:{I d=g&(Q[q[0]]^Q[q[1]]);Q[q[0]]^=d;Q[q[1]]^=d;break;}
  case 64:B[bit]&=~g;break;case 65:B[bit]|=g;break;case 66:B[bit]^=g;break;
  case 80:B[bit]=(B[bit]&~g)|(rng()&g);Q[q[0]]&=~g;break;
  case 0:case 6:case 16:case 32:break;default:cerr<<"unknown "<<op<<"\n";return 2;
  }
 }
 assert(G.size()==1);cout<<"nonlinear "<<cnt<<" active "<<active<<"\n";for(auto [k,v]:hist)cout<<k<<" "<<v<<"\n";
}
