#define main campaign_replay_unused_main
#include "native_replay.cpp"
#undef main
// Same literal gate implementation/same oracle rows, but full actual state
// is never duplicated into full input/want arrays; oracle regenerates tiles.
int main(int argc,char**argv){
 if(argc!=9)throw std::runtime_error("usage cand0 cand1 oracle0 oracle1 tiles rounds seed threads");
 const auto start=Clock::now();
 std::array<std::vector<Gate>,2>g{read_gates(argv[1]),read_gates(argv[2])};
 std::array<std::vector<Row>,2>rows{read_rows(argv[3]),read_rows(argv[4])};
 U tiles=std::stoul(argv[5]),rounds=std::stoul(argv[6]),threads=std::stoul(argv[8]);W seed=std::stoull(argv[7]),width=W(tiles)*n;
 if(tiles<1||tiles>100||rounds<1||rounds>16||threads<1||threads>8)throw std::runtime_error("scope");
 std::vector<W>actual(width),input_tile(n),oracle_tile(n);SHA input_hash,oracle_hash,actual_hash;W gates=0,ccx=0;
 for(U tile=0;tile<tiles;tile++){gates+=g[tile&1].size();for(auto x:g[tile&1])ccx+=x.op;}
 std::vector<W>gate_times,job_times;W changed=0;
 for(U r=0;r<rounds+2;r++){
  const auto job=Clock::now();for(W i=0;i<width;i++)actual[i]=mix(seed+W(r)*width+i);
  input_hash.add(actual);const auto t=Clock::now();execute(g,actual,tiles,threads,false);
  const W gate=ns(t);if(r>=2)gate_times.push_back(gate);
  for(U tile=0;tile<tiles;tile++){
   // Independently regenerate original input, not candidate output.
   W offset=W(tile)*n;
   for(U j=0;j<n;j++)input_tile[j]=mix(seed+W(r)*width+offset+j);
   oracle_tile=input_tile;
   for(const auto&row:rows[tile&1]){W v=0;for(U i:row.in)v^=input_tile[i];oracle_tile[row.target]^=input_tile[row.control]&v;}
   for(U j=0;j<n;j++){if(actual[offset+j]!=oracle_tile[j])return 4;changed+=(input_tile[j]!=oracle_tile[j]);}
   oracle_hash.add(oracle_tile);
  }
  actual_hash.add(actual);if(r>=2)job_times.push_back(ns(job));
 }
 auto ih=input_hash.hex(),oh=oracle_hash.hex(),ah=actual_hash.hex();if(oh!=ah)throw std::runtime_error("digest mismatch");
 auto gt=gate_times,jt=job_times;std::sort(gt.begin(),gt.end());std::sort(jt.begin(),jt.end());
 std::cout<<"{\"passed\":true,\"qubits\":"<<width<<",\"tiles\":"<<tiles<<",\"seed\":"<<seed<<",\"threads\":"<<threads<<",\"rounds_timed\":"<<rounds<<",\"warmup_rounds\":2,\"actual_basis_lanes\":"<<W(rounds+2)*64<<",\"dirty_bit_comparisons\":"<<W(rounds+2)*64*width<<",\"allocated_state_bytes\":"<<(width+2*n)*8<<",\"full_actual_state_bytes\":"<<width*8<<",\"oracle_tile_scratch_bytes\":"<<2*n*8<<",\"gates\":"<<gates<<",\"ccx\":"<<ccx<<",\"input_sha256\":\""<<ih<<"\",\"oracle_sha256\":\""<<oh<<"\",\"output_sha256\":\""<<ah<<"\",\"changed_wordplanes\":"<<changed<<",\"mismatches\":0,\"gate_median_ns\":"<<gt[gt.size()/2]<<",\"full_verified_job_median_ns\":"<<jt[jt.size()/2]<<",\"gate_timings_ns\":[";
 for(U i=0;i<gate_times.size();i++)std::cout<<(i?",":"")<<gate_times[i];
 std::cout<<"],\"full_verified_job_timings_ns\":[";for(U i=0;i<job_times.size();i++)std::cout<<(i?",":"")<<job_times[i];std::cout<<"],\"wall_ns_excluding_compilation\":"<<ns(start)<<"}\n";
}
