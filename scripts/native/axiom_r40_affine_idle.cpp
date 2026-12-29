// Exact singleton-affine zero certificates and untouched windows for all wires.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
struct Rows{
 using B=bitset<1024>;int n;vector<B> rows;vector<int> live,known,changed;
 Rows(int n_,const vector<bool>&fixed):n(n_),rows(1024),known(n,0){for(int q=0;q<n;q++)if(!fixed[q])reset(q);}
 void note(int i,int delta){if(rows[i].count()==1&&!rows[i][n]){int q=rows[i]._Find_first();require(q<n,"singleton coordinate");known[q]+=delta;require(known[q]>=0,"singleton count");changed.push_back(q);}}
 void clear(int t){auto it=find_if(live.begin(),live.end(),[&](int i){return rows[i][t];});if(it==live.end())return;
   int p=*it;B v=rows[p];for(int i:live)if(i!=p&&rows[i][t]){note(i,-1);rows[i]^=v;note(i,1);}note(p,-1);rows[p].reset();live.erase(it);
 }
 void reset(int t){clear(t);int i=0;while(rows[i].any())i++;require(i<1024,"rank limit");rows[i].set(t);note(i,1);live.insert(lower_bound(live.begin(),live.end(),i),i);}
 void toggle(int t,int c){for(int i:live)if(rows[i][t]){note(i,-1);rows[i].flip(c);note(i,1);}}
 void swap_cols(int a,int b){for(int i:live)if(rows[i][a]!=rows[i][b]){note(i,-1);rows[i].flip(a);rows[i].flip(b);note(i,1);}}
 int constant(int t)const{for(int i:live)if(rows[i][t]&&rows[i].count()==size_t(1+rows[i][n]))return rows[i][n];return -1;}
 int relation(int a,int b)const{for(int i:live)if(rows[i][a]&&rows[i][b]&&rows[i].count()==size_t(2+rows[i][n]))return rows[i][n];return -1;}
 void ccx(int a,int b,int t){
   if(none_of(live.begin(),live.end(),[&](int i){return rows[i][t];}))return;
   int x=constant(a),y=constant(b);if(x==0||y==0)return;if(x==1){toggle(t,b);return;}if(y==1){toggle(t,a);return;}
   int eq=relation(a,b);if(eq==1)return;if(eq==0){toggle(t,a);return;}clear(t);
 }
};
int both(int x,int y){if(x==0||y==0)return 0;return x==1&&y==1?1:-1;}
int main(int argc,char**argv){try{
 require(argc==2,"SOURCE");Source s(argv[1]);
 vector<bool> fixed(s.nq,false);W off=104;for(int z=0;z<(int)u32(s.p+28);z++){W len=u64(s.p+off+8);require(u64(s.p+off)==0&&len>=8,"register framing");const char*p=s.p+off+16;I sl=u32(p),nv=u32(p+4);require(8+W(sl)+4*W(nv)==len,"register size");for(I j=0;j<nv;j++){I w=u32(p+8+sl+4*j);if(w>>31)fixed.at(w&0x7fffffffu)=true;}off+=16+len;}
 Rows m(s.nq,fixed);vector<int>bits(s.nb,-1),guards{1};vector<I>idle(s.nq,NONE);W windows=0;
 for(int q=0;q<s.nq;q++)if(m.known[q]>0)idle[q]=0;m.changed.clear();
 auto close=[&](int q,I i){if(idle[q]!=NONE){if(idle[q]<i){cout<<q<<'\t'<<idle[q]<<'\t'<<i<<'\n';windows++;}idle[q]=NONE;}};
 auto post=[&](Event e,I i){for(int j=0;j<e.k;j++)m.changed.push_back(e.q[j]);for(int q:m.changed){if(m.known[q]>0){if(idle[q]==NONE)idle[q]=i+1;}else close(q,i+1);}m.changed.clear();};
 for(I i=0;i<s.ops;i++){
   W bo=s.ofs[8],co=s.ofs[9];auto e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,guard=e.op&128?u32(s.sec[9]+co):-1;int g=guard<0?guards.back():both(guards.back(),bits[guard]);
   if(e.op==129){guards.push_back(g);continue;}if(e.op==1){require(guards.size()>1,"guard stack");guards.pop_back();continue;}
   for(int j=0;j<e.k;j++)close(e.q[j],i);
   if(g==0){post(e,i);continue;}
   if(e.base==64||e.base==65){int v=e.base==65;bits[cl]=g==1?v:bits[cl]==v?v:-1;continue;}
   if(e.base==66){bits[cl]=g==1&&bits[cl]!=-1?1-bits[cl]:-1;continue;}
   if(e.base==80){bits[cl]=-1;if(g==1)m.reset(e.q[0]);else m.clear(e.q[0]);post(e,i);continue;}
   if(e.base==17||e.base==33||e.base==49){int t=e.q[e.k-1];if(g!=1)m.clear(t);else if(e.base==17)m.toggle(t,s.nq);else if(e.base==33)m.toggle(t,e.q[0]);else m.ccx(e.q[0],e.q[1],t);}
   else if(e.base==34||e.base==50){int a=e.q[e.k-2],b=e.q[e.k-1];if(e.base==34&&g==1)m.swap_cols(a,b);else if(e.base==50&&g==1&&m.constant(e.q[0])==1)m.swap_cols(a,b);else if(e.base!=50||m.constant(e.q[0])!=0){m.clear(a);m.clear(b);}}
   post(e,i);
 }
 s.finish();require(guards.size()==1,"unclosed guard");for(int q=0;q<s.nq;q++)close(q,s.ops);cerr<<"certified_affine_idle_windows="<<windows<<"\n";
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
