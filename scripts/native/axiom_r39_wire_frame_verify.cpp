// Independent full replay. Track inverse ownership, not the emitter's frame.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <numeric>
int main(int argc,char**argv){try{
 require(argc==3||argc==4,"SOURCE CANDIDATE [scoped]");bool scoped=argc==4;require(!scoped||string(argv[3])=="scoped","mode");Source a(argv[1]),b(argv[2]);require(!u64(a.p+80)&&!u64(a.p+88)&&!u64(a.p+96)&&a.len[10]==0&&(a.len[11]==0||(a.len[11]==8&&!u64(a.sec[11]))),"unsupported annotations");require(a.nq==b.nq&&a.nb==b.nb,"wire interface");
 W ar=104,br=104;require(u32(a.p+28)==u32(b.p+28),"register count");for(int z=0;z<(int)u32(a.p+28);z++){ar+=16+u64(a.p+ar+8);br+=16+u64(b.p+br+8);}
 require(ar==br&&!memcmp(a.p+104,b.p+104,ar-104),"register data");
 require(!memcmp(a.p,b.p,32)&&!memcmp(a.p+64,b.p+64,40),"immutable header");
 for(int k=8;k<=11;k++)require(a.len[k]==b.len[k]&&!memcmp(a.sec[k],b.sec[k],a.len[k]),"immutable column");
 vector<int> owner(a.nq);iota(owner.begin(),owner.end(),0);
 I j=0;W omissions=0,tail=0,checked=0,scope_restorations=0;vector<vector<pair<int,int>>> entry;
 for(I i=0;i<a.ops;i++){
   W abit=a.ofs[8],acond=a.ofs[9];auto e=a.next(i);
   if(scoped&&e.op==129)entry.emplace_back();
   if(e.op==34&&(e.depth==0||scoped)){
     auto x=find(owner.begin(),owner.end(),e.q[0]),y=find(owner.begin(),owner.end(),e.q[1]);require(x!=owner.end()&&y!=owner.end(),"lost ownership");
     if(e.depth){auto&z=entry.back();for(auto ptr:{x,y}){int pos=ptr-owner.begin(),logical=*ptr;if(none_of(z.begin(),z.end(),[&](auto p){return p.second==logical;}))z.emplace_back(pos,logical);}}
     iter_swap(x,y);omissions++;continue;
   }
   if(scoped&&e.op==1){
     require(!entry.empty()&&(int)entry.size()==e.depth,"scope exit depth");
     auto&z=entry.back();
     while(j<b.ops&&(unsigned char)b.sec[1][j]==34){auto f=b.next(j++);require(f.depth==e.depth&&f.k==2,"wrong restoration scope");
       // Only the recorded displaced physical slots may be restored.
       for(int k=0;k<2;k++)require(any_of(z.begin(),z.end(),[&](auto p){return p.first==f.q[k];}),"foreign restoration slot");
       swap(owner[f.q[0]],owner[f.q[1]]);scope_restorations++;
     }
     for(auto [p,l]:z)require(owner[p]==l,"scope owner mismatch");entry.pop_back();
   }
   require(j<b.ops,"candidate premature end");W bbit=b.ofs[8],bcond=b.ofs[9];auto f=b.next(j++);
   require(e.op==f.op&&e.depth==f.depth&&e.k==f.k,"gate opcode / arity / scope");
   for(int k=0;k<e.k;k++)require(owner[f.q[k]]==e.q[k],"translated wire mismatch");
   if(e.base&64)require(u32(a.sec[8]+abit)==u32(b.sec[8]+bbit),"measurement/classical operand");
   if(e.op&128)require(u32(a.sec[9]+acond)==u32(b.sec[9]+bcond),"condition mismatch");
   checked++;
 }
 a.finish();require(entry.empty(),"open owner scope");
 while(j<b.ops){auto e=b.next(j++);require(e.op==34&&!e.depth&&e.k==2,"nonpermutation restoration");swap(owner[e.q[0]],owner[e.q[1]]);tail++;}
 b.finish();for(int k=0;k<a.nq;k++)require(owner[k]==k,"terminal frame mismatch");
 require(checked+omissions==a.ops&&checked+tail+scope_restorations==b.ops,"event accounting");
 cout<<"{\"status\":\"PASS_FULL_INVERSE_FRAME_REPLAY\",\"retained_events_checked\":"<<checked<<",\"absorbed_swaps_verified\":"<<omissions<<",\"terminal_swaps_verified\":"<<tail<<",\"scope_restorations_verified\":"<<scope_restorations<<",\"registered_and_classical_columns_identical\":true}\n";
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
