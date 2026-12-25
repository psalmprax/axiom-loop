#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdint>
#include <cstring>
#include <vector>
#include <array>
#include <iostream>
#include <algorithm>
#include <set>
#include <cassert>
#include <fstream>
#include <unordered_map>
using namespace std;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
uint64_t seed=0x9e3779b97f4a7c15ull;
uint64_t mix(uint64_t a){a^=a>>30;a*=0xbf58476d1ce4e5b9ull;a^=a>>27;a*=0x94d049bb133111ebull;return a^(a>>31);}
uint64_t atom(uint64_t i){return mix(seed^i^0xb7e151628aed2a6bull);}
uint64_t andf(uint64_t a,uint64_t b){if(!a||!b)return 0;if(a==1)return b;if(b==1||a==b)return a;if(a==(b^1))return 0;if(a>b)swap(a,b);return mix(mix(a^seed)^mix(b+0x9e3779b97f4a7c15ull)^0x123456789abcedfull);}
int main(int argc,char**argv){if(argc>2)seed=stoull(argv[2]);
 assert(argc>=2);int fd=open(argv[1],O_RDONLY);assert(fd>=0);
 struct stat st;fstat(fd,&st);auto p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 int nq=u32(p+20),nr=u32(p+28);assert(nq==900);
 vector<bool> fixed(nq,false);size_t pos=104;
 for(int i=0;i<nr;i++){
  uint64_t k=u64(p+pos),n=u64(p+pos+8);pos+=16;assert(k==0);
  uint32_t sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t v=u32(p+pos+8+sl+4*j);if(v&0x80000000u)fixed.at(v&0x7fffffffu)=true;}
  pos+=n;
 }
 array<const char*,12> sec{};array<uint64_t,12> n{};
 while(pos<(size_t)st.st_size){int k=u64(p+pos);n[k]=u64(p+pos+8);sec[k]=p+pos+16;pos+=16+n[k];}assert(pos==(size_t)st.st_size);
 int nfixed=count(fixed.begin(),fixed.end(),true);vector<uint64_t> val(nq),bits(u32(p+24));vector<int> live(nq,0);
 for(int q=0;q<nq;q++)val[q]=fixed[q]?atom(q+1):0;
 for(unsigned b=0;b<bits.size();b++)bits[b]=atom(10000000ull+b);
 vector<uint64_t> guards={1};uint64_t c3=0,c2=0,c1=0,cbit=0,ccond=0,measure=0,release=0,alloc=0,peak_at=0;int peak=0,active=0;
 vector<uint64_t> alloc_by(nq),rel_by(nq),last(nq);
 uint64_t fullpeak_count=0,fullpeak_after=0,first_full=0;int fullactive=nfixed,fullpeak=nfixed,min_fixed_zero=900;
 vector<uint8_t> flive(nq);for(int q=0;q<nq;q++)flive[q]=fixed[q];
 unordered_map<uint64_t,int> freq;
 auto key=[](uint64_t v){return v&~1ull;};int unique=0;
 auto inc=[&](uint64_t v){v=key(v);if(v&&freq[v]++==0)unique++;};
 auto dec=[&](uint64_t v){v=key(v);if(v){auto i=freq.find(v);assert(i!=freq.end());if(--i->second==0){unique--;freq.erase(i);}}};
 for(auto v:val)inc(v);
 uint64_t candidates=0,scanned=0;
 for(uint64_t i=0;i<n[1];i++){
  unsigned op=(unsigned char)sec[1][i],base=op&127;
  uint64_t guard=guards.back();
  if(op&128){uint32_t t=u32(sec[9]+4*ccond++);assert(t<bits.size());guard=andf(guard,bits[t]);}
  if(op==129){guards.push_back(guard);continue;}
  if(op==1){assert(guards.size()>1);guards.pop_back();continue;}
  int k=(base&48)/16;
  array<int,3> q{};
  if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  uint32_t bit=0;if(base&64){bit=u32(sec[8]+4*cbit++);assert(bit<bits.size());}
  // Candidate generation only: two-input symbolic product hash, then compare
  // with all currently materialized values. A hash hit is not a proof.
  if(base==49||base==48){
   scanned++;
   int p[3]={q[0],q[1],q[2]};int pairs=base==48?3:1;
   for(int j=0;j<pairs;j++){
    int a=p[j],b=p[(j+1)%3],t=p[(j+2)%3];uint64_t d=andf(val[a],val[b]);
    int found=-1;if(d==0)found=-2;else if(d==1)found=-3;
    else for(int h=0;h<nq;h++){if(h==t)continue;if(val[h]==d){found=h;break;}if(val[h]==(d^1)){found=-4-h;break;}}
    if(found!=-1){cout<<i<<" "<<base<<" "<<a<<" "<<b<<" "<<t<<" "<<found<<" "<<val[a]<<" "<<val[b]<<"\n";candidates++;break;}
   }
  }
  array<uint64_t,3>old{};
  for(int j=0;j<k;j++)old[j]=val[q[j]];
  auto tog=[&](int a,uint64_t d){val[a]^=andf(guard,d);};
  switch(base){
   case 17:tog(q[0],1);break;
   case 33:tog(q[1],val[q[0]]);break;
   case 49:tog(q[2],andf(val[q[0]],val[q[1]]));break;
   case 34:{uint64_t d=andf(guard,val[q[0]]^val[q[1]]);val[q[0]]^=d;val[q[1]]^=d;break;}
   case 50:{uint64_t d=andf(andf(guard,val[q[0]]),val[q[1]]^val[q[2]]);val[q[1]]^=d;val[q[2]]^=d;break;}
   case 80:{measure++;val[q[0]]^=andf(guard,val[q[0]]);bits[bit]^=andf(guard,bits[bit]^atom(1000000000ull+i));break;}
   case 64:bits[bit]^=andf(guard,bits[bit]);break;
   case 65:bits[bit]^=andf(guard,bits[bit]^1);break;
   case 66:bits[bit]^=guard;break;
   case 0:case 16:case 32:case 48:break;
   default:cerr<<"unsupported "<<base<<" at "<<i<<endl;return 2;
  }
 }
 cerr<<"scanned "<<scanned<<" candidates "<<candidates<<"\n";
}
