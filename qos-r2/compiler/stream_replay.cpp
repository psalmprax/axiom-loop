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
std::vector<Gate> load(const std::string&p,U n){std::ifstream f(p,std::ios::binary);assert(f&&get(f)==n);U k=get(f);std::vector<Gate>g(k);f.read((char*)g.data(),sizeof(Gate)*k);assert(f&&f.peek()==EOF);std::vector<bool>used(n);for(auto x:g){assert(x.op<=1&&x.a<n&&x.b<n&&(x.op==0||x.c<n));assert(x.a!=x.b&&(x.op==0||(x.a!=x.c&&x.b!=x.c)));used[x.a]=used[x.b]=true;if(x.op)used[x.c]=true;}assert(std::count(used.begin(),used.end(),true)==n);return g;}
struct Template{std::array<std::vector<Gate>,4>g;std::vector<Block>blocks;};
Template read(const std::string&dir,U n){Template a;std::array<std::string,4>names{"source","strong","v2","v3"};for(int i=0;i<4;i++)a.g[i]=load(dir+"/"+names[i]+".bin",n);
 std::ifstream f(dir+"/oracle.bin",std::ios::binary);assert(f&&get(f)==n);U k=get(f);a.blocks.resize(k);std::vector<bool>used(n);for(auto&b:a.blocks){b.c=get(f);assert(b.c<n);used[b.c]=true;U a=get(f);b.rows.resize(a);for(auto&r:b.rows){r.y=get(f);assert(r.y<n);used[r.y]=true;U z=get(f);r.in.resize(z);for(auto&x:r.in){x=get(f);assert(x<n);used[x]=true;}}}assert(f.peek()==EOF);assert(std::count(used.begin(),used.end(),true)==n);return a;
}
int main(int argc,char**argv){assert(argc==5);std::string dir=argv[1],mode=argv[2];U rounds=std::stoul(argv[3]),tiles=std::stoul(argv[4]),n=100000;assert(rounds>=2&&tiles>=1&&tiles<=100);assert(mode=="primary"||mode=="heldout"||mode=="mixed");std::array<std::string,4>names{"source","strong","v2","v3"};
 auto a=read(dir+"/native-primary",n);auto b=read(dir+"/native-heldout",n);
 std::vector<const Template*> templates;for(U i=0;i<tiles;i++)templates.push_back(mode=="primary"?&a:mode=="heldout"?&b:i%2?&b:&a);
 W width=W(n)*tiles;std::array<W,4>ops{},ccx{};for(auto t:templates)for(int j=0;j<4;j++){ops[j]+=t->g[j].size();for(auto x:t->g[j])ccx[j]+=x.op;}
 std::mt19937_64 rng(202701010408);std::array<std::vector<W>,4>timings;W digest=0;std::vector<W>q(width),want(width),state(width);using Clock=std::chrono::steady_clock;
 W nonzero=0,changed=0;
 for(U round=0;round<rounds+2;round++){for(auto&x:state)x=rng();want=state;
 for(U tile=0;tile<tiles;tile++){auto s=state.data()+W(tile)*n;auto w=want.data()+W(tile)*n;for(auto&bl:templates[tile]->blocks)for(auto&r:bl.rows){W x=0;for(U i:r.in)x^=s[i];w[r.y]^=s[bl.c]&x;}}
  std::array<int,4>order{0,1,2,3};std::shuffle(order.begin(),order.end(),rng);
  for(int j:order){q=state;auto t=Clock::now();for(U tile=0;tile<tiles;tile++){auto p=q.data()+W(tile)*n;for(const auto&e:templates[tile]->g[j]){if(e.op==0)p[e.b]^=p[e.a];else p[e.c]^=p[e.a]&p[e.b];}}auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();assert(q==want);if(round>=2)timings[j].push_back(ns);}
  if(round>=2)for(W i=0;i<width;i++){W v=want[i];digest=(digest<<1|digest>>63)^v;nonzero+=state[i]!=0;changed+=state[i]!=v;}
 }
 std::cout<<"{\"passed\":true,\"qubits\":"<<width<<",\"tiles\":"<<tiles<<",\"mode\":\""<<mode<<"\",\"rounds_timed\":"<<rounds<<",\"warmup_rounds\":2,\"actual_basis_lanes_each\":"<<W(rounds+2)*64<<",\"timed_basis_lanes_each\":"<<W(rounds)*64<<",\"wire_bit_comparisons_each\":"<<W(rounds+2)*64*width<<",\"oracle_digest_u64\":"<<digest<<",\"nonzero_initial_wordplanes\":"<<nonzero<<",\"changed_wordplanes\":"<<changed<<",\"allocated_state_bytes\":"<<3*width*sizeof(W)<<",\"arms\":[";
 for(int j=0;j<4;j++){auto&t=timings[j];std::sort(t.begin(),t.end());std::cout<<(j?",":"")<<"{\"tag\":\""<<names[j]<<"\",\"gates\":"<<ops[j]<<",\"CCX\":"<<ccx[j]<<",\"CX\":"<<ops[j]-ccx[j]<<",\"used_wires\":"<<width<<",\"literal_gate_executions\":"<<(rounds+2)*ops[j]<<",\"median_ns\":"<<t[t.size()/2]<<",\"min_ns\":"<<t.front()<<",\"max_ns\":"<<t.back()<<"}";}
 std::cout<<"],\"scope\":\"actual full-width allocated uint64 bitplane registers, literal ordered gate execution on every distinct tile offset, independent direct row oracle; repeated two templates, not independent 10M matrix discoveries or general statevector; timing excludes compile/load/oracle/initialization\"}\n";
}
