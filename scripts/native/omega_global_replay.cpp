#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std; using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
// Independent paired basis-trajectory, signed phase, classical state and executed-cost replay.
// Uses identical random tapes; falsification only, not the official verifier.
int main(int argc,char**argv){
 if(argc!=4){cerr<<"source.kmb seed final.bin\n";return 1;}
 int fd=open(argv[1],O_RDONLY);struct stat st;fstat(fd,&st);auto p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0); assert(p!=MAP_FAILED);
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 for(int i=0;i<nr;i++)pos+=16+u64(p+pos+8);
 array<const char*,12> sec{};array<W,12> n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n[k]=u64(p+pos+8);sec[k]=p+pos+16;pos+=16+n[k];}
 vector<bool> fixed(nq,false);pos=104;for(int z=0;z<nr;z++){auto len=u64(p+pos+8);auto q=p+pos+16;unsigned sl=u32(q),nv=u32(q+4);for(unsigned j=0;j<nv;j++){unsigned w=u32(q+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=16+len;}
 vector<W> v(nq),bits(nb);mt19937_64 rng(stoull(argv[2]));for(int q=0;q<nq;q++)if(fixed[q])v[q]=rng();for(auto&b:bits)b=rng();W phase=0;array<W,64> cost{};vector<W> guards={~W(0)};W c3=0,c2=0,c1=0,cbit=0,ccond=0,measurements=0;
 for(W i=0;i<n[1];i++){
  unsigned op=(unsigned char)sec[1][i],base=op&127;int k=(base&48)/16;array<int,3> q{};W guard=guards.back();
  if(op&128)guard&=bits[u32(sec[9]+4*ccond++)];
  if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  if(op==129){guards.push_back(guard);continue;}if(op==1){guards.pop_back();continue;}
  auto tog=[&](int a,W x){v[a]^=guard&x;}; if(base==48||base==49||base==50){W z=guard;while(z){unsigned b=__builtin_ctzll(z);++cost[b];z&=z-1;}}
  switch(base){
  case 17:tog(q[0],~W(0));break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],v[q[0]]&v[q[1]]);break;
  case 34:{W d=v[q[0]]^v[q[1]];tog(q[0],d);tog(q[1],d);break;}
  case 50:{W d=v[q[0]]&(v[q[1]]^v[q[2]]);tog(q[1],d);tog(q[2],d);break;}
  case 80:{W r=rng();phase^=guard&v[q[0]]&r;tog(q[0],v[q[0]]);bits[bit]^=guard&(bits[bit]^r);++measurements;break;}
  case 64:bits[bit]&=~guard;break;case 65:bits[bit]|=guard;break;case 66:bits[bit]^=guard;break;
  case 0:case 16:case 32:case 48:{W pr=guard;for(int j=0;j<k;j++)pr&=v[q[j]];phase^=pr;break;}default:assert(false);
  }

 }
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])return 8;ofstream out(argv[3],ios::binary);out.write((char*)v.data(),8*nq);out.write((char*)bits.data(),8*nb);out.write((char*)&phase,8);out.write((char*)cost.data(),8*64);out.write((char*)&measurements,8);if(!out)return 9;cerr<<"64 basis/measurement histories, values/phase/cost, hmr="<<measurements<<"\n";return 0;
}
