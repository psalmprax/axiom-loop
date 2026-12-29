// Independent row-major verifier of supplied current-coordinate equations.
// Tracks exact affine equalities; no relation search or candidate emission.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
struct Rows{
 using B=bitset<1024>;int n;vector<B> rows;vector<int> live;
 Rows(int n_,const vector<bool>&fixed):n(n_),rows(1024){for(int q=0;q<n;q++)if(!fixed[q])reset(q);}
 void clear(int t){auto it=find_if(live.begin(),live.end(),[&](int i){return rows[i][t];});if(it==live.end())return;
   int p=*it;B v=rows[p];for(int i:live)if(i!=p&&rows[i][t])rows[i]^=v;rows[p].reset();live.erase(it);
 }
 void reset(int t){clear(t);int i=0;while(rows[i].any())i++;require(i<1024,"rank limit");rows[i].set(t);live.insert(lower_bound(live.begin(),live.end(),i),i);}
 void toggle(int t,int c){for(int i:live)if(rows[i][t])rows[i].flip(c);}
 void swap_cols(int a,int b){for(int i:live)if(rows[i][a]!=rows[i][b]){rows[i].flip(a);rows[i].flip(b);}}
 int constant(int t)const{for(int i:live)if(rows[i][t]&&rows[i].count()==size_t(1+rows[i][n]))return rows[i][n];return -1;}
 int relation(int a,int b)const{for(int i:live)if(rows[i][a]&&rows[i][b]&&rows[i].count()==size_t(2+rows[i][n]))return rows[i][n];return -1;}
 void ccx(int a,int b,int t){
   if(none_of(live.begin(),live.end(),[&](int i){return rows[i][t];}))return;
   int x=constant(a),y=constant(b);if(x==0||y==0)return;if(x==1){toggle(t,b);return;}if(y==1){toggle(t,a);return;}
   int eq=relation(a,b);if(eq==1)return;if(eq==0){toggle(t,a);return;}clear(t);
 }
 bool contains(B v)const{
   // Independent Gaussian membership; does not rely on proposal row identity.
   vector<B> pivot(n+1);for(int i:live){B a=rows[i];for(int j=n;j>=0;j--)if(a[j]){if(pivot[j].any())a^=pivot[j];else{pivot[j]=a;break;}}}
   for(int j=n;j>=0;j--)if(v[j]){if(pivot[j].none())return false;v^=pivot[j];}return v.none();
 }
};
int both(int x,int y){if(x==0||y==0)return 0;return x==1&&y==1?1:-1;}
int main(int argc,char**argv){try{
 require(argc==3,"SOURCE EQUATIONS");Source s(argv[1]);ifstream f(argv[2]);require(bool(f),"equations");struct Q{I p;int q;Rows::B row;};vector<Q> qs;I p;int q,k;
 while(f>>p>>q>>k){require(p<=s.ops&&q>=0&&q<s.nq&&k>=1&&k<=s.nq+1,"query bounds");Q r{p,q,{}};for(int j=0;j<k;j++){int w;require(bool(f>>w)&&w>=0&&w<=s.nq&&!r.row[w],"equation support");r.row.set(w);}require(r.row[q],"target absent");qs.push_back(r);}
 require(f.eof()&&is_sorted(qs.begin(),qs.end(),[](auto&a,auto&b){return tie(a.p,a.q)<tie(b.p,b.q);}),"query order");
 vector<bool> fixed(s.nq,false);W off=104;for(int z=0;z<(int)u32(s.p+28);z++){W len=u64(s.p+off+8);require(u64(s.p+off)==0&&len>=8,"register framing");const char*p=s.p+off+16;I sl=u32(p),nv=u32(p+4);require(8+W(sl)+4*W(nv)==len,"register size");for(I j=0;j<nv;j++){I w=u32(p+8+sl+4*j);if(w>>31)fixed.at(w&0x7fffffffu)=true;}off+=16+len;}
 Rows m(s.nq,fixed);vector<int>bits(s.nb,-1),guards{1};size_t j=0;
 auto probe=[&](I i){while(j<qs.size()&&qs[j].p==i){const auto&r=qs[j++];require(guards.size()==1,"nonzero proof guard scope");bool ok=m.contains(r.row);cout<<i<<' '<<r.q<<' '<<ok<<' '<<r.row.count()<<'\n';require(ok,"equation not in exact affine row span");}};
 for(I i=0;i<s.ops;i++){
   probe(i);W bo=s.ofs[8],co=s.ofs[9];auto e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,guard=e.op&128?u32(s.sec[9]+co):-1;int g=guard<0?guards.back():both(guards.back(),bits[guard]);
   if(e.op==129){guards.push_back(g);continue;}if(e.op==1){require(guards.size()>1,"guard stack");guards.pop_back();continue;}
   if(g==0)continue;
   if(e.base==64||e.base==65){int v=e.base==65;bits[cl]=g==1?v:bits[cl]==v?v:-1;continue;}
   if(e.base==66){bits[cl]=g==1&&bits[cl]!=-1?1-bits[cl]:-1;continue;}
   if(e.base==80){bits[cl]=-1;if(g==1)m.reset(e.q[0]);else m.clear(e.q[0]);continue;}
   if(e.base==17||e.base==33||e.base==49){int t=e.q[e.k-1];if(g!=1)m.clear(t);else if(e.base==17)m.toggle(t,s.nq);else if(e.base==33)m.toggle(t,e.q[0]);else m.ccx(e.q[0],e.q[1],t);}
   else if(e.base==34||e.base==50){int a=e.q[e.k-2],b=e.q[e.k-1];if(e.base==34&&g==1)m.swap_cols(a,b);else if(e.base==50&&g==1&&m.constant(e.q[0])==1)m.swap_cols(a,b);else if(e.base!=50||m.constant(e.q[0])!=0){m.clear(a);m.clear(b);}}
 }
 s.finish();probe(s.ops);require(j==qs.size()&&guards.size()==1,"unvisited query/guard");
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
