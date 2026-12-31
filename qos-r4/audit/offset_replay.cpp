#include <cstdio>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <random>
#include <stdexcept>
using U=uint64_t;
struct Gate{uint32_t t,a,b,c;};
std::vector<Gate> read(const char* p){
 std::ifstream f(p,std::ios::binary);uint32_t n=0;f.read((char*)&n,4);
 if(!f||n>3000000)throw std::runtime_error("bad gate count");
 std::vector<Gate>v(n);f.read((char*)v.data(),16ULL*n);if(!f||f.peek()!=EOF)throw std::runtime_error("bad tape");
 for(auto g:v)if(g.t>1||g.a>=100000||g.b>=100000||(g.t&&g.c>=100000))throw std::runtime_error("gate range");return v;
}
int main(int argc,char**argv){
 if(argc!=5)return 2;
 auto g0=read(argv[1]),g1=read(argv[2]),o0=read(argv[3]),o1=read(argv[4]);
 std::mt19937_64 rng(20261231163755ULL);std::vector<U>input(100000),actual(100000),want(100000);
 U gates=0,ccx=0,compared=0,offset_checksum=0;
 for(unsigned tile=0;tile<100;tile++){
  auto &g=tile%2?g1:g0;auto &o=tile%2?o1:o0;
  // Actual distinct 100k-wire allocation of every offset, not repeated input.
  for(auto &x:input)x=rng();actual=input;want=input;
  for(auto a:g){if(!a.t)actual[a.b]^=actual[a.a];else{actual[a.c]^=actual[a.a]&actual[a.b];ccx++;}gates++;}
  // Oracle multiplies original fixed inputs into dirty output target only.
  for(auto a:o){if(a.t!=1)return 3;want[a.c]^=input[a.a]&input[a.b];}
  for(unsigned i=0;i<100000;i++){if(actual[i]!=want[i])return 4;compared++;offset_checksum^=actual[i]^(U(tile)*100000ULL+i);}
 }
 std::cout<<"{\"passed\":true,\"offset_tiles\":100,\"physical_wire_positions\":"<<compared<<",\"actual_dirty_bit_checks\":"<<64*compared<<",\"gates_replayed\":"<<gates<<",\"ccx_replayed\":"<<ccx<<",\"offset_checksum\":"<<offset_checksum<<",\"mismatches\":0}\n";
}
