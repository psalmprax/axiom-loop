#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct G{I t;U op,a,b,c,bit,cond;};
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};deque<G> w;bool inside=false;int depth=0,base=0,nx=0,nz=0;I guards=0;vector<U>bits;ofstream out(argv[2]);set<vector<U>> seen;
 for(I t=0;t<len[1];t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U b=0,c=0;if(g&64)b=next(8);if(g&128)c=next(9);G k{t,g,a[0],a[1],a[2],b,c};
 if(t>=21500000&&t<26500000&&g==129&&!inside&&w.size()>=13){bool ok=true;auto p=w.end()-13;ok=p->op==64&&p->bit==c;vector<U>v;for(auto q=p+1;q!=w.end();q++){ok&=q->op==193&&q->bit==c;v.push_back(q->cond);}if(ok){inside=true;base=depth+1;nx=nz=0;bits=v;out<<t<<" "<<c;for(U b:bits)out<<" "<<b;out<<" ";}}
 if(inside){nx+=g==49;nz+=g==48;if(g==1&&depth==base){assert(nx==10&&nz==1);out<<t<<" "<<nx<<" "<<nz<<"\n";inside=false;guards++;sort(bits.begin(),bits.end());assert(seen.insert(bits).second);}}
 if(g==129)depth++;else if(g==1)depth--;w.push_back(k);if(w.size()>32)w.pop_front();}
 assert(!inside&&depth==0);cout<<"cells "<<guards<<" unique guard mask words "<<seen.size()<<"\n";
}
