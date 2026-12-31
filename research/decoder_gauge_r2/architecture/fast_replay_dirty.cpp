#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};vector<I>b(r4(p+24)),ph(840);ifstream f(argv[2],ios::binary);f.read((char*)b.data(),49140*8);assert(f);vector<I>gs{~I(0)};set<I>cuts;for(int j=3;j<argc;j++)cuts.insert(stoull(argv[j]));I stop=*cuts.rbegin();mt19937_64 rng(202612311427);
 for(I t=0;t<=stop;t++){if(t==2953039||t==26204647){assert(gs.size()==1);for(U j=49140;j<106028;j++)b[j]=rng();}if(cuts.count(t)){assert(gs.size()==1);ofstream o(string("best/architecture/fast-v3-")+to_string(t)+"-bits.bin",ios::binary);o.write((char*)b.data(),b.size()*8);ofstream q(string("best/architecture/fast-v3-")+to_string(t)+"-phase.bin",ios::binary);q.write((char*)ph.data(),ph.size()*8);}if(t==stop)break;
 U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U bit=0,c=0;if(g&64)bit=next(8);if(g&128)c=next(9);I act=gs.back();if(g&128)act&=b[c];if(g==129){gs.push_back(act);continue;}if(g==1){gs.pop_back();continue;}if(g==144){assert(a[0]<840);ph[a[0]]^=act;continue;}int base=g&127;assert(base>=64&&base<=66);if(base==64)b[bit]&=~act;else if(base==65)b[bit]|=act;else b[bit]^=act;}
}
