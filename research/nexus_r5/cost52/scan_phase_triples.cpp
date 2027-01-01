#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
using Form=bitset<890>;
struct Phase{U t;array<Form,3> f;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nr=r4(p+28);assert(nq==889);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<Phase> pending;ofstream out(argv[2]);I ccz=0,triples=0,quad=0,updates=0;
 auto emit=[&](vector<Phase> group){
  out<<group.size();
  for(auto &P:group){out<<"\t"<<P.t;for(auto&f:P.f){out<<"\t";for(int q=0;q<890;q++)if(f[q])out<<q<<",";}}
  out<<"\n";
 };
 for(U t=0;t<len[1];t++){
  U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}
  if(g&64)next(8);if(g&128)next(9);
  if(g==48){
   ccz++;Phase cur;cur.t=t;for(int k=0;k<3;k++)cur.f[k].set(a[k]);
   for(size_t i=0;i<pending.size();i++)for(size_t j=i+1;j<pending.size();j++){
     emit({pending[i],pending[j],cur});triples++;
     for(size_t k=j+1;k<pending.size();k++){emit({pending[i],pending[j],pending[k],cur});quad++;}
   }
   pending.push_back(cur);continue;
  }
  if(g==33||g==34||g==17){
   for(auto &P:pending)for(auto &f:P.f){
     if(g==33){if(f[a[1]]){f.flip(a[0]);updates++;}}
     else if(g==34){bool x=f[a[0]],y=f[a[1]];f[a[0]]=y;f[a[1]]=x;updates++;}
     else if(f[a[0]]){f.flip(889);updates++;}
   }
  }else if(g==0||g==6||g==16||g==32||g==144||g==160){} // diagonal incl classical guard, untouched basis states
  else pending.clear(); // no HMR, classical writes, push/pop, nonlinear/conditional basis transform
  if(pending.size()>64)pending.erase(pending.begin(),pending.begin()+32);
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"ccz "<<ccz<<" triples "<<triples<<" quadruples "<<quad<<" affine_updates "<<updates<<"\n";
}
