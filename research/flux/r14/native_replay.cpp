#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
using U=uint64_t;
struct G{int op,a,b,c;};
std::vector<G> read(const char*filename){std::ifstream in(filename);std::vector<G> g;int type,a,b,c;
 while(in>>type>>a>>b){c=-1;if(type==49)in>>c;else assert(type==33);
 assert(a>=0&&a<36&&b>=0&&b<36&&a!=b);if(type==49)assert(c>=0&&c<36&&c!=a&&c!=b);g.push_back({type,a,b,c});}return g;}
unsigned mul(unsigned a,unsigned b){unsigned p=0;for(int i=0;i<12;i++)if(b>>i&1)p^=a<<i;
 for(int k=22;k>=12;k--)if(p>>k&1)p^=0x1053u<<(k-12);return p;}
std::array<U,36> execute(const std::vector<G>&g,std::array<U,36> v){for(auto x:g){if(x.op==33)v[x.b]^=v[x.a];else v[x.c]^=v[x.a]&v[x.b];}return v;}
int main(int argc,char**argv){
 auto old=read(argv[1]),neo=read(argv[2]);std::mt19937_64 rng(2027010214);
 int cases=0,errors=0,phase_errors=0;
 for(int batch=0;batch<512;batch++){
  std::array<U,36> v{},target{},mask{};
  for(int j=0;j<64;j++){
   unsigned a=rng()%4096,b=rng()%4096,z=rng()%4096;
   if(batch<64)a=batch*64+j;else if(batch<128)b=(batch-64)*64+j;
   U pre=U(a)|(U(b)<<12)|(U(z)<<24),post=U(a)|(U(b)<<12)|(U(z^mul(a,b))<<24),m=rng()&((U(1)<<36)-1);
   for(int i=0;i<36;i++){v[i]|=((pre>>i)&1)<<j;target[i]|=((post>>i)&1)<<j;mask[i]|=((m>>i)&1)<<j;}
  }
  auto x=execute(old,v),y=execute(neo,v);U invalid=0,ph=0;
  for(int i=0;i<36;i++){invalid|=(x[i]^target[i])|(y[i]^target[i]);ph^=(y[i]^target[i])&mask[i];}
  errors+=__builtin_popcountll(invalid);phase_errors+=__builtin_popcountll(ph);cases+=64;
 }
 assert(!errors&&!phase_errors);
 std::cout<<"{\"native_cases\":"<<cases<<",\"value_or_restoration_errors\":"<<errors<<",\"signed_mask_errors\":"<<phase_errors<<",\"old_ops\":"<<old.size()<<",\"new_ops\":"<<neo.size()<<",\"official_simulator\":false}\n";
}
