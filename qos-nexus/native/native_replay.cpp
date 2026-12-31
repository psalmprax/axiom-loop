#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include <openssl/evp.h>

using U=uint32_t;using W=uint64_t;
struct Gate{U op,a,b,c;};
struct Row{U control,target;std::vector<U> in;};
static constexpr U n=100000;
using Clock=std::chrono::steady_clock;
W ns(Clock::time_point t){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
U u32(std::ifstream&f){U x;f.read((char*)&x,4);if(!f)throw std::runtime_error("short u32");return x;}
std::vector<Gate> read_gates(const char*path){
 std::ifstream f(path,std::ios::binary);if(!f||u32(f)!=n)throw std::runtime_error("bad width");U k=u32(f);
 if(k>3000000)throw std::runtime_error("gate cap");std::vector<Gate> a(k);f.read((char*)a.data(),16ULL*k);
 if(!f||f.peek()!=EOF)throw std::runtime_error("bad tape size");
 for(auto g:a)if(g.op>1||g.a>=n||g.b>=n||g.a==g.b||(g.op==1&&(g.c>=n||g.a==g.c||g.b==g.c))||(g.op==0&&g.c!=0))throw std::runtime_error("invalid gate");
 return a;
}
std::vector<Row> read_rows(const char*path){
 std::ifstream f(path,std::ios::binary);if(!f||u32(f)!=n)throw std::runtime_error("bad row width");U k=u32(f);if(k>3000000)throw std::runtime_error("row cap");
 std::vector<Row>a(k);for(auto&r:a){r.control=u32(f);r.target=u32(f);U z=u32(f);if(z>n||r.control>=n||r.target>=n||r.control==r.target)throw std::runtime_error("invalid row");
 r.in.resize(z);for(auto&i:r.in){i=u32(f);if(i>=n||i==r.control||i==r.target)throw std::runtime_error("invalid row control");}}
 if(f.peek()!=EOF)throw std::runtime_error("trailing row data");return a;
}
struct SHA{
 EVP_MD_CTX *ctx=EVP_MD_CTX_new();
 SHA(){if(!ctx||EVP_DigestInit_ex(ctx,EVP_sha256(),nullptr)!=1)throw std::runtime_error("sha init");}
 ~SHA(){EVP_MD_CTX_free(ctx);}
 void add(const std::vector<W>&v){if(EVP_DigestUpdate(ctx,v.data(),v.size()*8)!=1)throw std::runtime_error("sha update");}
 std::string hex(){unsigned char out[32];unsigned len=0;if(EVP_DigestFinal_ex(ctx,out,&len)!=1||len!=32)throw std::runtime_error("sha finish");const char* h="0123456789abcdef";std::string s;for(auto b:out){s+=h[b>>4];s+=h[b&15];}return s;}
};
W mix(W x){x+=0x9e3779b97f4a7c15ULL;x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;return x^(x>>31);}
struct Arm{std::string name;const std::array<std::vector<Gate>,2>*g;U threads;std::vector<W> timings,job_timings;W gates=0,ccx=0;SHA hash;};
void execute(const std::array<std::vector<Gate>,2>&t,std::vector<W>&state,U tiles,U threads,bool corrupt){
 auto work=[&](U begin,U end){for(U tile=begin;tile<end;tile++){
   W*p=state.data()+W(tile)*n;auto&g=t[tile&1];bool skipped=false;
   for(auto x:g){if(!x.op)p[x.b]^=p[x.a];else{if(corrupt&&tile==0&&!skipped){skipped=true;continue;}p[x.c]^=p[x.a]&p[x.b];}}
 }};
 if(threads==1){work(0,tiles);return;}
 std::vector<std::thread>pool;for(U i=0;i<threads;i++)pool.emplace_back(work,tiles*i/threads,tiles*(i+1)/threads);for(auto&i:pool)i.join();
}
int main(int argc,char**argv){
 if(argc!=12)throw std::runtime_error("usage baseline0 baseline1 candidate0 candidate1 oracle0 oracle1 tiles rounds seed candidate_workers negative");
 const auto start=Clock::now();std::array<std::vector<Gate>,2>base{read_gates(argv[1]),read_gates(argv[2])},cand{read_gates(argv[3]),read_gates(argv[4])};
 std::array<std::vector<Row>,2>rows{read_rows(argv[5]),read_rows(argv[6])};const U tiles=std::stoul(argv[7]),rounds=std::stoul(argv[8]);const W seed=std::stoull(argv[9]);const U candidate_workers=std::stoul(argv[10]);const bool negative=std::stoul(argv[11])!=0;
 if(tiles<1||tiles>100||rounds<1||rounds>16||candidate_workers<2||candidate_workers>8)throw std::runtime_error("scope");
 const W width=W(tiles)*n;std::vector<W>input(width),oracle(width),actual(width);
 std::array<Arm,4>arms{{{"baseline-serial",&base,1},{"baseline-exclusive4",&base,4},{"candidate-serial",&cand,1},{"candidate-exclusive"+std::to_string(candidate_workers),&cand,candidate_workers}}};
 for(auto&a:arms)for(U tile=0;tile<tiles;tile++){auto&g=(*a.g)[tile&1];a.gates+=g.size();for(auto x:g)a.ccx+=x.op;}
 SHA inhash,oraclehash;std::mt19937_64 order(seed^0x051daaaULL);W mismatches=0,changed=0,total_exec=0,oracle_ns=0,init_ns=0,compare_ns=0;
 for(U r=0;r<rounds+2;r++){
  auto t=Clock::now();for(W i=0;i<width;i++)input[i]=mix(seed+W(r)*width+i);oracle=input;init_ns+=ns(t);
  t=Clock::now();for(U tile=0;tile<tiles;tile++){auto p=input.data()+W(tile)*n;auto q=oracle.data()+W(tile)*n;
   for(const auto&row:rows[tile&1]){W v=0;for(U i:row.in)v^=p[i];q[row.target]^=p[row.control]&v;}}
  oracle_ns+=ns(t);inhash.add(input);oraclehash.add(oracle);
  for(W i=0;i<width;i++)changed+=(input[i]!=oracle[i]);
  std::array<U,4>ord{0,1,2,3};std::shuffle(ord.begin(),ord.end(),order);
  for(U j:ord){
   auto&a=arms[j];const auto job_start=Clock::now();actual=input;t=Clock::now();execute(*a.g,actual,tiles,a.threads,negative&&j>=2);
   const W elapsed=ns(t);if(r>=2)a.timings.push_back(elapsed);total_exec+=a.gates;
   t=Clock::now();if(actual!=oracle){for(W i=0;i<width;i++)mismatches+=__builtin_popcountll(actual[i]^oracle[i]);if(!negative||j<2){std::cerr<<"oracle mismatch arm "<<a.name<<" round "<<r<<"\n";return 4;}}
   compare_ns+=ns(t);a.hash.add(actual);if(r>=2)a.job_timings.push_back(ns(job_start));
  }
  if(negative)break;
 }
 if(negative){std::cout<<"{\"passed\":"<<(mismatches>0?"true":"false")<<",\"negative_control\":true,\"corruption_detected\":"<<(mismatches>0?"true":"false")<<",\"mismatched_dirty_bits\":"<<mismatches<<"}\n";return mismatches?0:5;}
 auto h=oraclehash.hex();std::cout<<"{\"passed\":true,\"qubits\":"<<width<<",\"tiles\":"<<tiles<<",\"seed\":"<<seed
 <<",\"rounds_timed\":"<<rounds<<",\"warmup_rounds\":2,\"actual_basis_lanes_per_arm\":"<<W(rounds+2)*64<<",\"dirty_bit_comparisons_per_arm\":"<<W(rounds+2)*64*width
 <<",\"allocated_state_bytes\":"<<3*width*sizeof(W)<<",\"input_sha256\":\""<<inhash.hex()<<"\",\"oracle_sha256\":\""<<h
 <<"\",\"changed_wordplanes\":"<<changed<<",\"total_literal_gate_executions_all_arms\":"<<total_exec<<",\"oracle_ns\":"<<oracle_ns<<",\"init_ns\":"<<init_ns<<",\"compare_ns\":"<<compare_ns<<",\"mismatches\":0,\"arms\":[";
 for(U j=0;j<arms.size();j++){auto&a=arms[j];auto hash=a.hash.hex();if(hash!=h)throw std::runtime_error("digest mismatch");auto sorted=a.timings;std::sort(sorted.begin(),sorted.end());
  std::cout<<(j?",":"")<<"{\"tag\":\""<<a.name<<"\",\"threads\":"<<a.threads<<",\"gates\":"<<a.gates<<",\"ccx\":"<<a.ccx<<",\"output_sha256\":\""<<hash<<"\",\"median_ns\":"<<sorted[sorted.size()/2]<<",\"min_ns\":"<<sorted.front()<<",\"max_ns\":"<<sorted.back()<<",\"timings_ns\":[";for(U k=0;k<a.timings.size();k++)std::cout<<(k?",":"")<<a.timings[k];std::cout<<"],\"verified_job_timings_ns\":[";for(U k=0;k<a.job_timings.size();k++)std::cout<<(k?",":"")<<a.job_timings[k];auto jobs=a.job_timings;std::sort(jobs.begin(),jobs.end());std::cout<<"],\"verified_job_median_ns\":"<<jobs[jobs.size()/2]<<"}";}
 std::cout<<"],\"wall_ns_excluding_compilation\":"<<ns(start)<<"}\n";
}
