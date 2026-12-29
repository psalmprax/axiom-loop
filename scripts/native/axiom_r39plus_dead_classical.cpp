// Backward liveness of classical outcomes; retain all quantum/HMR events.
// A conditional store cannot kill incoming liveness outside its branch.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <numeric>
struct Frame {I pop; W kept=0;vector<int> killed;};
int main(int argc,char**argv){try{
 require(argc==3,"source output-mask");Source s(argv[1]);
 vector<unsigned char>live(s.nb),drop(s.ops); W off=104;
 int nr=u32(s.p+28);for(int i=0;i<nr;i++){
  require(u64(s.p+off)==0,"register");W len=u64(s.p+off+8);const char*r=s.p+off+16;
  I names=u32(r),count=u32(r+4);require(W(8)+names+W(4)*count==len,"register shape");
  for(I j=0;j<count;j++){I b=u32(r+8+names+4*j);if(!(b>>31)){require(b<(I)s.nb,"classical register");live[b]=1;}}
  off+=16+len;
 }
 array<W,10>pos{};for(int k=2;k<=9;k++)pos[k]=s.len[k];
 auto read=[&](int c){require(pos[c]>=4,"column underflow");pos[c]-=4;return u32(s.sec[c]+pos[c]);};
 vector<Frame>stack;array<W,256>deleted{};W dead=0,empty=0;auto keep=[&](){if(!stack.empty())stack.back().kept++;};
 for(W j=s.ops;j>0;){I i=--j;int op=(unsigned char)s.sec[1][i],base=op&127,k=(base&48)/16;
  int guard=op&128?read(9):-1,bit=base&64?read(8):-1;
  if(guard>=0)require(guard<s.nb,"guard");if(bit>=0)require(bit<s.nb,"bit");
  if(k==3){read(4);read(3);read(2);}else if(k==2){read(6);read(5);}else if(k==1)read(7);
  if(op==1){stack.push_back({i});continue;}
  if(op==129){require(!stack.empty()&&guard>=0,"nested condition");Frame f=move(stack.back());stack.pop_back();
    // Conservatively restore every local liveness kill: branch may not execute.
    for(int b:f.killed)live[b]=1;
    if(!f.kept){drop[i]=drop[f.pop]=1;deleted[op]++;deleted[1]++;empty++;}
    else{live[guard]=1;keep();}
    continue;
  }
  if(base==64||base==65||base==66){require(bit>=0,"class store bit");
    if(!live[bit]){drop[i]=1;dead++;deleted[op]++;continue;}
    if(base!=66&&guard<0){if(!stack.empty())stack.back().killed.push_back(bit);live[bit]=0;}
  }else if(base==80){require(bit>=0,"HMR bit");if(guard<0&&live[bit]){if(!stack.empty())stack.back().killed.push_back(bit);live[bit]=0;}}
  else if(base==0){/* NEG is a phase instruction, never drop. */}
  else require(unitary(base),"unexpected source opcode");
  if(guard>=0)live[guard]=1;keep();
 }
 require(stack.empty(),"unbalanced");for(int k=2;k<=9;k++)require(!pos[k],"unused operands");
 ofstream out(argv[2],ios::binary);out.write((char*)drop.data(),drop.size());require(bool(out),"output");
 cout<<"{\"dead_classical\":"<<dead<<",\"empty_guard_blocks\":"<<empty<<",\"deleted\":"<<accumulate(deleted.begin(),deleted.end(),W(0))<<",\"by_opcode\":{";bool first=true;for(int i=0;i<256;i++)if(deleted[i]){if(!first)cout<<",";first=false;cout<<"\""<<i<<"\":"<<deleted[i];}cout<<"}}\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}return 0;}
