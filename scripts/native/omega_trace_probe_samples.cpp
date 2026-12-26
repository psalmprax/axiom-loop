#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std; using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
// Replay source value trajectories on authorized packed basis-state samples.
// This is falsification only; the phase is deliberately not simulated.
int main(int argc,char**argv){
 if(argc!=5){cerr<<"source.kmb sample.bin probes.tsv seed\n";return 1;}
 int fd=open(argv[1],O_RDONLY);struct stat st;fstat(fd,&st);auto p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0); assert(p!=MAP_FAILED);
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 for(int i=0;i<nr;i++)pos+=16+u64(p+pos+8);
 array<const char*,12> sec{};array<W,12> n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n[k]=u64(p+pos+8);sec[k]=p+pos+16;pos+=16+n[k];}
 vector<W> v(nq),bits(nb);ifstream in(argv[2],ios::binary);in.read((char*)v.data(),8*nq);in.read((char*)bits.data(),8*nb);assert(in.good());mt19937_64 rng(stoull(argv[4]));
 struct Probe{W end,start;int target,constant;vector<int> q;};
 vector<Probe> probes;size_t idx=0;ifstream f(argv[3]); Probe x;int count;
 while(f>>x.end>>x.start>>x.target>>x.constant>>count){if(count<0||count>nq||x.end>=n[1])return 2;x.q.resize(count);for(auto&q:x.q){if(!(f>>q)||q<0||q>=nq)return 2;}probes.push_back(x);}
 if(!f.eof()||!is_sorted(probes.begin(),probes.end(),[](auto&a,auto&b){return a.end<b.end;}))return 2;
 vector<W> guards={~W(0)};W c3=0,c2=0,c1=0,cbit=0,ccond=0;
 int alive=count_if(v.begin(),v.end(),[](W x){return x!=0;});
 for(W i=0;i<n[1];i++){
 while(idx<probes.size()&&i==probes[idx].end){
   auto&pr=probes[idx++];W val=pr.constant?~W(0):0;
   for(int q:pr.q)val^=v[q];
   cout<<pr.start<<" "<<pr.target<<" "<<__builtin_popcountll(val&guards.back())<<" "<<__builtin_popcountll(guards.back())<<"\n";
 }

  unsigned op=(unsigned char)sec[1][i],base=op&127;int k=(base&48)/16;array<int,3> q{};W guard=guards.back();
  if(op&128)guard&=bits[u32(sec[9]+4*ccond++)];
  if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  if(op==129){guards.push_back(guard);continue;}if(op==1){guards.pop_back();continue;}
  auto tog=[&](int a,W x){W before=v[a];v[a]^=guard&x;alive+=int(v[a]!=0)-int(before!=0);};
  switch(base){
  case 17:tog(q[0],~W(0));break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],v[q[0]]&v[q[1]]);break;
  case 34:{W d=v[q[0]]^v[q[1]];tog(q[0],d);tog(q[1],d);break;}
  case 50:{W d=v[q[0]]&(v[q[1]]^v[q[2]]);tog(q[1],d);tog(q[2],d);break;}
  case 80:tog(q[0],v[q[0]]);bits[bit]^=guard&(bits[bit]^rng());break;
  case 64:bits[bit]&=~guard;break;case 65:bits[bit]|=guard;break;case 66:bits[bit]^=guard;break;
  case 0:case 16:case 32:case 48:break;default:assert(false);
  }

 }
 assert(idx==probes.size()); cerr<<"captured "<<idx<<" probes\n";
}
