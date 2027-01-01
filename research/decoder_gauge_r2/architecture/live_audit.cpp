#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct G{I t;U op,a,b,c,bit,cond;};
// 1=0, 2=1, 3 unknown. Track exact dependency on erased prefix separately.
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};I start=110330467,stop=160865761;U nb=r4(p+24);vector<uint8_t> v(nb,1),defined(nb,0);fill(v.begin(),v.begin()+49140,3);vector<int> gs{2};map<U,I> live;map<U,I> prefix_live;vector<uint8_t> pstate,fixed;I reads=0,tainted_reads=0;map<U,I> read_stats;
 auto read=[&](U bit,I t){if(t>=start&&t<stop){reads++;if(!defined[bit]){if(!live.count(bit))live[bit]=t;tainted_reads++;read_stats[bit]++;}}};
 for(I t=0;t<len[1];t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U b=0,c=0;if(g&64)b=next(8);if(g&128)c=next(9);
 if(t==2854759){assert(gs.size()==1);fixed=v;} if(t==start){assert(gs.size()==1);pstate=v;fill(defined.begin(),defined.end(),0);fill(defined.begin(),defined.begin()+49140,1);}
 if(t==stop){assert(gs.size()==1);for(auto [b,t0]:live)cout<<"LIVE "<<b<<" "<<t0<<" initial="<<int(pstate[b])<<" fixed="<<int(fixed[b])<<" reads="<<read_stats[b]<<"\n";cout<<"prefix nonzero or unknown ";I zero=0,one=0,unknown=0;for(U j=49140;j<nb;j++){zero+=pstate[j]==1;one+=pstate[j]==2;unknown+=pstate[j]==3;}cout<<zero<<" "<<one<<" "<<unknown<<" reads="<<reads<<" unresolved="<<tainted_reads<<" distinct="<<live.size()<<"\n";}
 int act=gs.back();if(g&128){read(c,t);int w=v[c];act=(act==1||w==1)?1:(act==2&&w==2)?2:3;}
 if(g==129){gs.push_back(act);continue;}if(g==1){gs.pop_back();continue;}
 if((g&127)>=64&&(g&127)<=66||g==80){int base=g&127;auto old=v[b];if(base==66)read(b,t);int newv=base==64?1:base==65?2:base==66?((old&1?2:0)|(old&2?1:0)):3;if(act==2){v[b]=newv;if(base!=66)defined[b]=1;}else if(act==3)v[b]|=newv;}
 }
 assert(gs.size()==1);
}
