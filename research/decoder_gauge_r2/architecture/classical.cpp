#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
int mul(int a,int b){int r=0;while(b){if(b&1)r^=a;b>>=1;a<<=1;if(a&4096)a^=4179;}return r;}
int tr(int a){int r=a;for(int i=1;i<12;i++){a=mul(a,a);r^=a;}assert(r<2);return r;}
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};I start=stoull(argv[2]),stop=stoull(argv[3]);U nb=r4(p+24);vector<I> b(nb);mt19937_64 rng(20261231);vector<I> guard{~I(0)};int mode=argc>4?stoi(argv[4]):-1; if(mode==-1){for(int i=0;i<49140;i++)b[i]=rng();}else{int x=1;for(int i=0;i<4095;i++){int a=1;for(int j=0;j<mode/12+1;j++)a=mul(a,x);for(int k=0;k<12;k++)for(int l=0;l<64;l++){int e=mode+l;int c=1;for(int j=0;j<e/12+1;j++)c=mul(c,x);if(tr(mul(c,mul(1<<(e%12),1<<k))))b[12*i+k]|=1ull<<l;}x=mul(x,2);}}
 for(I t=0;t<min(stop,len[1]);t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U bit=0,c=0;if(g&64)bit=next(8);if(g&128)c=next(9);I act=guard.back();if(g&128)act &= b[c];switch(g&127){case 1:if(g&128)guard.push_back(act);else guard.pop_back();break;case 64:b[bit]&=~act;break;case 65:b[bit]|=act;break;case 66:b[bit]^=act;break;case 80:b[bit]&=~act;break;default:break;}if(t>=start&&(t==start||t%1000000==0||t+1==stop)){int z=0;cout<<"T "<<t<<" zeros";for(int i=0;i<4095;i++){I v=0;for(int k=0;k<12;k++)v|=b[i*12+k];if(v==0){z++;if(z<100)cout<<" "<<i;}}cout<<" count="<<z<<"\n";}}
 for(int l=0;l<64;l++){int z=0;for(int i=0;i<4095;i++){I v=0;for(int k=0;k<12;k++)v|=b[i*12+k];if(!(v&(1ull<<l)))z++;}cout<<"lane "<<l<<" zeros "<<z<<"\n";}
}
