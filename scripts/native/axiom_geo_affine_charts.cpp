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
 Source s(argv[1]);ofstream o(argv[2]);deque<R> w;int count=0;W windows=0,large=0,too_many=0,eligible=0;map<int,W> hist;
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
   if(A.size()>4){too_many++;hist[int(A.size())]++;return;}
  }
  // Restriction of A to translation subspace must have full rank.
  auto image=[&](B a){B z;for(size_t j=0;j<V.size();j++)if((a&V[j]).count()%2)z.set(j);return z;};
  Basis images;for(auto&a:A)images.add(image(a));
  for(int j=0;j<d&&images.rank<dirs.rank;j++){B a;a.set(j);if(images.add(image(a)))push(a);}
  require(images.rank==dirs.rank,"chart fails to separate translation");
  int n=A.size();hist[n]++;if(n>4)return;eligible++;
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
 s.finish();cerr<<"windows="<<windows<<" too_large="<<large<<" too_many_controls="<<too_many<<" eligible="<<eligible<<" ranks";for(auto[k,v]:hist)cerr<<" "<<k<<":"<<v;cerr<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
