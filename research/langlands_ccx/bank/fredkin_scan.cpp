#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct G{U op=0,a=0,b=0,t=0,c=0;};
bool same(G a,G b){return a.op==b.op&&a.a==b.a&&a.b==b.b&&a.t==b.t&&a.c==b.c;}
int main(int argc,char**argv){
 assert(argc==3);int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 I pos=104;U nr=r4(p+28);for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 G x,y,z;I matches=0,all=0;ofstream out(argv[2]);out<<"idx\tctrl\ta\tb\tcond_plus1\n";I last_end=0;
 for(I t=0;t<len[1];t++){
  z={};z.op=sec[1][t];U arity=(z.op%64)/16;
  if(arity==1)z.a=next(7);
  else if(arity==2){z.a=next(5);z.b=next(6);}
  else if(arity==3){z.a=next(2);z.b=next(3);z.t=next(4);}
  if(z.op&64)next(8);if(z.op&128)z.c=next(9)+1;
  if((z.op&127)==49){all++;if(z.a>z.b)swap(z.a,z.b);}
  if(t>=2&&t-2>=last_end&&(z.op&127)==49&&same(x,z)&&y.op==z.op&&y.c==z.c){
   U ctrl=UINT_MAX,a=UINT_MAX,b=z.t;
   if(z.a==y.a||z.a==y.b){ctrl=z.a;a=z.b;}
   else if(z.b==y.a||z.b==y.b){ctrl=z.b;a=z.a;}
   if(ctrl!=UINT_MAX&&a==y.t&&((y.a==ctrl&&y.b==b)||(y.b==ctrl&&y.a==b))&&a!=b&&a!=ctrl&&b!=ctrl){
    out<<t-2<<"\t"<<ctrl<<"\t"<<a<<"\t"<<b<<"\t"<<z.c<<"\n";matches++;last_end=t+1;
   }
  }
  x=y;y=z;
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);cout<<"ops "<<len[1]<<" CCX "<<all<<" Fredkin "<<matches<<"\n";
}
