#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};I start=stoull(argv[2]),stop=stoull(argv[3]);for(I t=0;t<min(stop,len[1]);t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U b=0,c=0;if(g&64)b=next(8);if(g&128)c=next(9);if(t>=start)cout<<t<<" "<<g<<" "<<a[0]<<" "<<a[1]<<" "<<a[2]<<" "<<b<<" "<<c<<"\n";}}
