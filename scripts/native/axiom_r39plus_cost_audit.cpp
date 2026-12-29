// Independent static comparator for complete KMB v2 source and challenger.
// This models unit-latency serial dependencies on touched wires and classical
// bits. It is not the official reaction-depth scorer or physical latency.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <numeric>
int main(int argc,char**argv){try{
 require(argc==2,"usage: audit SOURCE.kmb"); Source s(argv[1]);
 vector<W> qr(s.nq),cr(s.nb);vector<W>guards{0};array<W,256>count{};
 W used=0,three=0,maxdepth=0,measure=0,conditional=0,control_blocks=0,units=0;
 for(I i=0;i<s.ops;++i){ W bo=s.ofs[8],co=s.ofs[9];Event e=s.next(i);count[e.op]++;
   int cl=e.base&64?u32(s.sec[8]+bo):-1,c=e.op&128?u32(s.sec[9]+co):-1;
   W t=guards.back();if(c>=0){t=max(t,cr[c]);++conditional;}
   if(e.op==129){guards.push_back(t);++control_blocks;continue;}
   if(e.op==1){require(guards.size()>1,"guard pop");guards.pop_back();continue;}
   if(e.k==3)++three;
   for(int j=0;j<e.k;j++){t=max(t,qr[e.q[j]]);used=max(used,W(e.q[j]+1));}
   if(cl>=0)t=max(t,cr[cl]);
   if(!e.k&&cl<0&&e.base!=0)continue; // NEG (base 0) is a phase operation
   ++units;++t; for(int j=0;j<e.k;j++)qr[e.q[j]]=t;
   if(cl>=0)cr[cl]=t; if(e.base==80)++measure;maxdepth=max(maxdepth,t);
 }
 s.finish();require(guards.size()==1,"guard balance");
 cout<<"{\"allocated_qubits\":"<<s.nq<<",\"highest_used_wire_plus_one\":"<<used<<",\"classical_bits\":"<<s.nb<<",\"instructions\":"<<s.ops<<",\"bytes\":"<<s.size<<",\"static_T_like\":"<<three<<",\"HMR\":"<<measure<<",\"conditional_instructions\":"<<conditional<<",\"control_blocks\":"<<control_blocks<<",\"modeled_unit_operations\":"<<units<<",\"modeled_dependency_depth\":"<<maxdepth<<",\"opcode_counts\":{";bool b=false;for(int i=0;i<256;i++)if(count[i]){if(b)cout<<",";b=true;cout<<"\""<<i<<"\":"<<count[i];}cout<<"}}\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}return 0;}
