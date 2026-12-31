#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using U=uint32_t;using W=uint64_t;
struct Gate{U op,a,b,c;};
struct Row{U y;std::vector<U> in;};struct Block{U c;std::vector<Row> rows;};
U get(std::ifstream&f){U x;f.read((char*)&x,4);assert(f);return x;}
std::vector<Gate> load(const std::string&p,U n){std::ifstream f(p,std::ios::binary);assert(f&&get(f)==n);U k=get(f);std::vector<Gate>g(k);f.read((char*)g.data(),sizeof(Gate)*k);assert(f&&f.peek()==EOF);for(auto x:g){assert(x.op<=1&&x.a<n&&x.b<n&&(x.op==0||x.c<n));assert(x.a!=x.b&&(x.op==0||(x.a!=x.c&&x.b!=x.c)));}return g;}
int main(int argc,char**argv){assert(argc==3);std::string dir=argv[1];U rounds=std::stoul(argv[2]),n=100000;assert(rounds>=8);std::array<std::string,4>names{"source","strong","v1","v2"};std::array<std::vector<Gate>,4>g;for(int i=0;i<4;i++)g[i]=load(dir+"/"+names[i]+".bin",n);
 std::ifstream f(dir+"/oracle.bin",std::ios::binary);assert(f&&get(f)==n);U k=get(f);std::vector<Block>blocks(k);for(auto&b:blocks){b.c=get(f);assert(b.c<n);U a=get(f);b.rows.resize(a);for(auto&r:b.rows){r.y=get(f);assert(r.y<n);U z=get(f);r.in.resize(z);for(auto&x:r.in){x=get(f);assert(x<n);}}}assert(f.peek()==EOF);
 std::mt19937_64 rng(202612311555);std::array<std::vector<W>,4>timings;W digest=0;std::vector<W>q(n),want(n),state(n);using Clock=std::chrono::steady_clock;
 for(U round=0;round<rounds+2;round++){for(auto&x:state)x=rng();want=state;for(auto&b:blocks)for(auto&r:b.rows){W x=0;for(U i:r.in)x^=state[i];want[r.y]^=state[b.c]&x;}
  std::array<int,4>order{0,1,2,3};std::shuffle(order.begin(),order.end(),rng);
  for(int j:order){q=state;auto t=Clock::now();for(const auto&e:g[j]){if(e.op==0)q[e.b]^=q[e.a];else q[e.c]^=q[e.a]&q[e.b];}auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();assert(q==want);if(round>=2)timings[j].push_back(ns);}
  if(round>=2)for(W v:want)digest=(digest<<1|digest>>63)^v;
 }
 std::cout<<"{\"passed\":true,\"qubits\":"<<n<<",\"rounds_timed\":"<<rounds<<",\"warmup_rounds\":2,\"actual_basis_lanes_each\":"<<W(rounds+2)*64<<",\"timed_basis_lanes_each\":"<<W(rounds)*64<<",\"wire_bit_comparisons_each\":"<<W(rounds+2)*64*n<<",\"oracle_digest_u64\":"<<digest<<",\"arms\":[";
 for(int j=0;j<4;j++){auto&t=timings[j];std::sort(t.begin(),t.end());W cc=0;for(auto&e:g[j])cc+=e.op;std::vector<bool>used(n);for(auto&e:g[j]){used[e.a]=used[e.b]=true;if(e.op)used[e.c]=true;}assert(std::count(used.begin(),used.end(),true)==n);std::cout<<(j?",":"")<<"{\"tag\":\""<<names[j]<<"\",\"gates\":"<<g[j].size()<<",\"CCX\":"<<cc<<",\"CX\":"<<g[j].size()-cc<<",\"used_wires\":"<<n<<",\"median_ns\":"<<t[t.size()/2]<<",\"min_ns\":"<<t.front()<<",\"max_ns\":"<<t.back()<<"}";}
 std::cout<<"],\"scope\":\"actual native uint64 bitplane ordered gate replay, two warmup rounds plus randomized arm order; basis trajectories only, host-local compute timing excludes loading and compilation\"}\n";
}
