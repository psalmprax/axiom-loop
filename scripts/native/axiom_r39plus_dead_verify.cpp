// Independent forward difference-taint certificate for a deletion mask.
// This proof is deliberately not reverse liveness. It checks every retained
// guard, exact quantum/HMR event retention, balanced scopes and final interface.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
struct Frame{bool dropped;vector<pair<int,unsigned char>> before;};
int main(int argc,char**argv){try{
 require(argc==4,"source mask output-patch");Source s(argv[1]);ifstream in(argv[2],ios::binary);vector<unsigned char>drop(s.ops);in.read((char*)drop.data(),drop.size());require(bool(in)&&in.peek()==EOF,"mask length");
 ofstream patch(argv[3]);require(bool(patch),"patch");vector<unsigned char>taint(s.nb),registered(s.nb);vector<Frame>stack;
 W off=104;int nr=u32(s.p+28);for(int i=0;i<nr;i++){
  require(u64(s.p+off)==0,"register");W len=u64(s.p+off+8);const char*r=s.p+off+16;
  I names=u32(r),count=u32(r+4);require(W(8)+names+W(4)*count==len,"register shape");
  for(I j=0;j<count;j++){I b=u32(r+8+names+4*j);if(!(b>>31)){require(b<(I)s.nb,"classical register");registered[b]=1;}}off+=16+len;
 }
 W deletes=0,guards=0,hmrs=0,quantum=0,clears=0,classical=0;
 auto set_taint=[&](int bit,unsigned char value){if(taint[bit]==value)return;
   for(auto&f:stack){bool found=false;for(auto old:f.before)if(old.first==bit){found=true;break;}if(!found)f.before.emplace_back(bit,taint[bit]);}
   taint[bit]=value;
 };
 for(I i=0;i<s.ops;i++){
  W bo=s.ofs[8],co=s.ofs[9];Event e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,c=e.op&128?u32(s.sec[9]+co):-1;
  bool d=drop[i];require(drop[i]<=1,"invalid mask");if(d){patch<<i<<'\t'<<e.op<<'\t'<<cl<<'\t'<<c<<'\n';deletes++;}
  if(e.op==129){if(!d){require(stack.empty()||!stack.back().dropped,"retained event under deleted guard");if(taint[c]){cerr<<"tainted push at "<<i<<" bit "<<c<<" depth "<<stack.size()<<"\n";throw runtime_error("tainted retained push condition");}guards++;}stack.push_back({d,{}});continue;}
  if(e.op==1){require(!stack.empty()&&d==stack.back().dropped,"asymmetric scope removal");auto before=move(stack.back().before);stack.pop_back();for(auto old:before)if(old.second)set_taint(old.first,1);continue;}
  if(!d){require(stack.empty()||!stack.back().dropped,"retained event under deleted scope");if(c>=0){require(!taint[c],"tainted direct condition");guards++;}}
  if(e.base==64||e.base==65||e.base==66){classical++;if(d){set_taint(cl,1);continue;}
   if(e.base!=66&&c<0&&taint[cl]){set_taint(cl,0);clears++;}}
  else if(e.base==80){require(!d,"HMR changed");hmrs++;if(c<0&&taint[cl]){set_taint(cl,0);clears++;}}
  else {require((e.base==0||unitary(e.base))&&!d,"quantum/NEG event changed");quantum++;}
 }
 s.finish();require(stack.empty(),"unclosed scope");for(int j=0;j<s.nb;j++)require(!registered[j]||!taint[j],"tainted registered output");
 require(bool(patch),"patch write");cout<<"{\"verified\":true,\"deletions\":"<<deletes<<",\"retained_guard_reads_checked\":"<<guards<<",\"unchanged_HMRs\":"<<hmrs<<",\"unchanged_quantum_events\":"<<quantum<<",\"classical_events_scanned\":"<<classical<<",\"taint_clears\":"<<clears<<",\"registered_outputs_checked\":true}\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}return 0;}
