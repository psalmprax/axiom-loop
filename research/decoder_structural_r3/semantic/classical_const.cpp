#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);array<const unsigned char*,12>sec{};array<I,12>len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};vector<int>B(nb,-1),G{1};map<U,I>wins;ofstream out(argv[2]);
 auto land=[](int a,int b){if(a==0||b==0)return 0;if(a==1&&b==1)return 1;return -1;};
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;int act=cond?land(G.back(),B[cond-1]):G.back();U base=op&127;
  if(op==129){G.push_back(act);continue;}if(op==1){G.pop_back();continue;}
  if(base==64||base==65||base==66){
   int old=B[bit],n=old;
   if(base==64||base==65){int desire=base-64;if(act==1)n=desire;else if(act==-1&&old!=desire)n=-1;}
   else if(act==1&&old>=0)n=old^1;else if(act==-1)n=-1;
   bool skip=act==0||((base==64||base==65)&&old==int(base-64));
   if(skip){wins[op]++;out<<t<<" "<<op<<" "<<bit<<" "<<cond<<" "<<act<<" "<<old<<"\n";}
   B[bit]=n;
  }else if(base==80&&act!=0)B[bit]=-1;
 }
 assert(G.size()==1);I n=0;for(auto[k,v]:wins){cout<<k<<" "<<v<<"\n";n+=v;}cout<<"constant_redundant "<<n<<"\n";
}
