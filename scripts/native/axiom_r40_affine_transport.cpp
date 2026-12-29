// Independent full-prefix affine constraint transport over current coordinates.
// Quantum signed phases do not change basis support; HMR resets measured wire
// and erases its previous bit. Unknown nonlinear/guarded updates project away
// affected affine constraints. No relation is claimed when abstraction loses it.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
struct Constraints{
 using B=bitset<1024>;int n;vector<B> col;B active;
 Constraints(int n_,const vector<bool>&fixed):n(n_),col(n+1){for(int q=0;q<n;q++)if(!fixed[q])reset(q);}
 void clear(int t){B mask=col[t];if(mask.none())return;int pivot=0;while(!mask[pivot])pivot++;
   for(auto&c:col)if(c[pivot])c^=mask;active.reset(pivot);require(col[t].none(),"projection");
 }
 void reset(int t){clear(t);int i=0;while(active[i])i++;require(i<1024,"rank limit");active.set(i);col[t].set(i);}
 void toggle(int t,int c){col[c]^=col[t];}
 int constant(int t)const{
   // Only existing single-coordinate rows; lack of one is conservative.
   for(int r=0;r<1024;r++)if(col[t][r]){bool ok=true;for(int j=0;j<n;j++)if(j!=t&&col[j][r]){ok=false;break;}if(ok)return col[n][r];}
   return -1;
 }
 int relation(int a,int b)const{
   for(int r=0;r<1024;r++)if(col[a][r]&&col[b][r]){bool ok=true;for(int j=0;j<n;j++)if(j!=a&&j!=b&&col[j][r]){ok=false;break;}if(ok)return col[n][r];}
   return -1;
 }
 void ccx(int a,int b,int t){
   if(col[t].none())return;int x=constant(a),y=constant(b);
   if(x==0||y==0)return;if(x==1){toggle(t,b);return;}if(y==1){toggle(t,a);return;}
   int eq=relation(a,b);if(eq==1)return;if(eq==0){toggle(t,a);return;}clear(t);
 }
 vector<int> witness(int q)const{
   vector<int> best;
   for(int r=0;r<1024;r++)if(col[q][r]){vector<int> v;for(int j=0;j<=n;j++)if(col[j][r])v.push_back(j);if(best.empty()||v.size()<best.size())best=move(v);}
   return best;
 }
};
int both(int x,int y){return x==0||y==0?0:x==1&&y==1?1:-1;}
int main(int argc,char**argv){try{
 require(argc==3,"SOURCE QUERIES");Source s(argv[1]);ifstream f(argv[2]);require(bool(f),"queries");vector<pair<I,int>>qs;I p;int q;while(f>>p>>q){require(p<=s.ops&&q>=0&&q<s.nq,"query bounds");qs.emplace_back(p,q);}require(f.eof()&&is_sorted(qs.begin(),qs.end()),"query order");
 vector<bool> fixed(s.nq,false);W off=104;for(int z=0;z<(int)u32(s.p+28);z++){W len=u64(s.p+off+8);require(u64(s.p+off)==0&&len>=8,"register framing");const char*p=s.p+off+16;I sl=u32(p),nv=u32(p+4);require(8+W(sl)+4*W(nv)==len,"register size");for(I j=0;j<nv;j++){I w=u32(p+8+sl+4*j);if(w>>31)fixed.at(w&0x7fffffffu)=true;}off+=16+len;}
 Constraints m(s.nq,fixed);vector<int>bits(s.nb,-1),guards{1};size_t j=0;
 auto probe=[&](I i){while(j<qs.size()&&qs[j].first==i){int q=qs[j++].second;auto w=m.witness(q);cout<<i<<' '<<q<<' '<<(w.empty()?"REFUSED":"AFFINE")<<' '<<m.active.count()<<' '<<w.size();for(int a:w)cout<<' '<<a;cout<<'\n';}};
 for(I i=0;i<s.ops;i++){
   probe(i);W bo=s.ofs[8],co=s.ofs[9];auto e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,guard=e.op&128?u32(s.sec[9]+co):-1;int g=guard<0?guards.back():both(guards.back(),bits[guard]);
   if(e.op==129){guards.push_back(g);continue;}if(e.op==1){require(guards.size()>1,"guard stack");guards.pop_back();continue;}
   if(g==0)continue;
   if(e.base==64||e.base==65){int v=e.base==65;bits[cl]=g==1?v:bits[cl]==v?v:-1;continue;}
   if(e.base==66){bits[cl]=g==1&&bits[cl]!=-1?1-bits[cl]:-1;continue;}
   if(e.base==80){bits[cl]=-1;if(g==1)m.reset(e.q[0]);else m.clear(e.q[0]);continue;}
   if(e.base==17||e.base==33||e.base==49){int t=e.q[e.k-1];if(g!=1)m.clear(t);else if(e.base==17)m.toggle(t,s.nq);else if(e.base==33)m.toggle(t,e.q[0]);else m.ccx(e.q[0],e.q[1],t);}
   else if(e.base==34||e.base==50){int a=e.q[e.k-2],b=e.q[e.k-1];if(e.base==34&&g==1)swap(m.col[a],m.col[b]);else if(e.base==50&&g==1&&m.constant(e.q[0])==1)swap(m.col[a],m.col[b]);else if(e.base!=50||m.constant(e.q[0])!=0){m.clear(a);m.clear(b);}}
 }
 s.finish();probe(s.ops);require(j==qs.size()&&guards.size()==1,"unvisited query/guard");
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
