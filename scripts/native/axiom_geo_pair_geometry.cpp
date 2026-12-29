// Discover low-dimensional nonlinear charts across arbitrary intervening
// reversible affine gates. The active coordinates are control covectors plus
// enough dual directions to faithfully capture all nonlinear translations.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
#include <deque>
#include <map>
#include <set>
using B=bitset<128>;
int pivot(B v){for(int i=127;i>=0;i--)if(v[i])return i;return -1;}
struct Basis{array<B,128> r{},m{};int rank=0;
 pair<B,B> reduce(B x,B y={})const{for(int j=127;j>=0;j--)if(x[j]&&r[j].any()){x^=r[j];y^=m[j];}return {x,y};}
 bool add(B x,B y={}){auto [v,w]=reduce(x,y);int k=pivot(v);if(k<0)return false;r[k]=v;m[k]=w;rank++;return true;}
};
struct R{I pos;Event e;};
struct N{int op;array<B,3> rows{};array<bool,3> c{};B dir;};
bool allowed(Event e){return e.op==e.base&&(e.base==17||e.base==33||e.base==34||e.base==49||e.base==48);}
bool cost(Event e){return e.base==49||e.base==48;}
int main(int argc,char**argv){try{
 require(argc==5,"SOURCE OUTPUT GROUP MAXSPAN");int group=stoi(argv[3]),maxspan=stoi(argv[4]);require(group>=2&&group<=6&&maxspan>=2,"group");
 Source s(argv[1]);ofstream o(argv[2]);deque<R> w;int count=0;W windows=0,large=0,too_many=0,eligible=0,potential=0;map<int,W> hist;map<array<int,3>,W> spectrum;
 auto inspect=[&](){
  windows++;vector<int>ids;for(auto&r:w)for(int j=0;j<r.e.k;j++)ids.push_back(r.e.q[j]);sort(ids.begin(),ids.end());ids.erase(unique(ids.begin(),ids.end()),ids.end());int d=ids.size();if(d>128){large++;return;}
  auto ix=[&](int q){return int(lower_bound(ids.begin(),ids.end(),q)-ids.begin());};vector<B>L(d),Li(d);vector<bool> c(d);for(int i=0;i<d;i++){L[i].set(i);Li[i].set(i);}
  vector<N> ops;vector<B>A,V;Basis rows,dirs;
  auto push=[&](B row){B mask;mask.set(A.size());if(rows.add(row,mask))A.push_back(row);};
  for(auto&r:w){
   auto e=r.e;int a=ix(e.q[0]),b=e.k>1?ix(e.q[1]):-1,t=e.k>2?ix(e.q[2]):-1;
   if(e.base==17)c[a]=!c[a];
   else if(e.base==33){L[b]^=L[a];c[b]=bool(c[b])^bool(c[a]);Li[a]^=Li[b];}
   else if(e.base==34){swap(L[a],L[b]);swap(Li[a],Li[b]);bool h=c[a];c[a]=c[b];c[b]=h;}
   else {
    N n{};n.op=e.base;int k=e.base==49?2:3;
    for(int j=0;j<k;j++){int q=ix(e.q[j]);n.rows[j]=L[q];n.c[j]=c[q];push(L[q]);}
    if(e.base==49){n.dir=Li[t];if(dirs.add(n.dir))V.push_back(n.dir);}
    ops.push_back(n);
   }
   if(A.size()>6){too_many++;hist[int(A.size())]++;return;}
  }
  // Restriction of A to translation subspace must have full rank.
  auto image=[&](B a){B z;for(size_t j=0;j<V.size();j++)if((a&V[j]).count()%2)z.set(j);return z;};
  Basis images;for(auto&a:A)images.add(image(a));
  for(int j=0;j<d&&images.rank<dirs.rank;j++){B a;a.set(j);if(images.add(image(a)))push(a);}
  require(images.rank==dirs.rank,"chart fails to separate translation");
  int n=A.size();hist[n]++;if(n>6)return;eligible++;
  vector<int> p(1<<n);W phase=0;
  for(unsigned x=0;x<p.size();x++){
   unsigned state=x;bool sign=false;
   for(auto&z:ops){bool ctrl=true;int k=z.op==49?2:3;
    for(int j=0;j<k;j++){auto [v,m]=rows.reduce(z.rows[j]);require(v.none(),"missing control");ctrl&=(m.to_ullong()&state?__builtin_parityll(m.to_ullong()&state):0)^z.c[j];}
    if(ctrl){if(z.op==48)sign=!sign;else for(int j=0;j<n;j++)if((A[j]&z.dir).count()%2)state^=1u<<j;}
   }
   p[x]=state;if(sign)phase|=W(1)<<x;
  }
  set<int> seen(p.begin(),p.end());require(seen.size()==p.size(),"nonpermutation");
  // Exact ANF coefficients of the complete effective truth table.
  auto anf=[&](W table){for(int j=0;j<n;j++)for(int x=0;x<(1<<n);x++)if(x>>j&1)if(table>>(x^(1<<j))&1)table^=W(1)<<x;return table;};
  int pd=0,phd=0;Basis nonlin;for(int j=0;j<n;j++){W table=0;for(int x=0;x<(1<<n);x++)if(p[x]>>j&1)table|=W(1)<<x;W a=anf(table),non=0;for(int i=0;i<(1<<n);i++)if(a>>i&1){int deg=__builtin_popcount(i);pd=max(pd,deg);if(deg>=2)non|=W(1)<<i;}nonlin.add(B(non));}
  W pa=anf(phase);for(int i=0;i<(1<<n);i++)if(pa>>i&1)phd=max(phd,__builtin_popcount(i));
  spectrum[{nonlin.rank,pd,phd}]++;
  // For a two-costed window a one-gate normal form must either have
  // affine permutation + decomposable cubic phase, or rank-one quadratic
  // permutation + Clifford phase. Every other case is a safe refusal.
  if(group==2&&!((nonlin.rank==0&&phd<=3)||(nonlin.rank<=1&&pd<=2&&phd<=2)))return;
  if(group==3&&!((nonlin.rank==0&&phd<=3)||(nonlin.rank<=2&&pd<=2&&phd<=2)||(nonlin.rank<=1&&pd<=2&&phd<=3)))return;
  if(group>=4&&!((nonlin.rank==0&&phd<=3)||(nonlin.rank<=3&&pd<=2&&phd<=2)||(n==3)))return;
  potential++;
  o<<w.front().pos<<" "<<w.back().pos+1<<" "<<group<<" "<<n<<" "<<d;for(int q:ids)o<<" "<<q;
  for(auto a:A)o<<" "<<a; o<<" "<<V.size();for(auto v:V)o<<" "<<v;o<<" "<<phase;for(auto a:p)o<<" "<<a;o<<"\n";
 };
 for(I i=0;i<s.ops;i++){
  auto e=s.next(i);if(!allowed(e)){w.clear();count=0;continue;}
  if(w.empty()&&!cost(e))continue;
  w.push_back({i,e});count+=cost(e);
  while(!w.empty()&&w.back().pos-w.front().pos>=I(maxspan)){count-=cost(w.front().e);w.pop_front();while(!w.empty()&&!cost(w.front().e))w.pop_front();}
  if(count==group){inspect();count--;w.pop_front();while(!w.empty()&&!cost(w.front().e))w.pop_front();}
 }
 s.finish();cerr<<"windows="<<windows<<" too_large="<<large<<" too_many_controls="<<too_many<<" eligible="<<eligible<<" potential="<<potential<<" ranks";for(auto[k,v]:hist)cerr<<" "<<k<<":"<<v;cerr<<"\n";for(auto[k,v]:spectrum)cerr<<"spectrum "<<k[0]<<" "<<k[1]<<" "<<k[2]<<" "<<v<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
