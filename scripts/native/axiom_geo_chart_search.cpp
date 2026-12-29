// AXIOM-GEO: exact semantic regeneration of nonlinear coordinates.
// Truth tables cover the complete <=6-bit input domain. A new product is
// admitted only if it represents the desired function modulo the existing
// affine span. The program never treats a sampled agreement as equivalence.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
#include <unordered_set>
using namespace std;
using W=uint64_t;
struct Basis {
 array<W,64> row{},mask{};
 int rank=0;
 pair<W,W> reduce(W x,W m=0)const{for(int j=63;j>=0;j--)if((x>>j&1)&&row[j]){x^=row[j];m^=mask[j];}return {x,m};}
 bool add(W x,W m=0){auto [r,v]=reduce(x,m);if(!r)return false;int h=63-__builtin_clzll(r);row[h]=r;mask[h]=v;rank++;return true;}
};
struct LUT {W a[8][256];explicit LUT(const Basis&b){for(int i=0;i<8;i++)for(int j=0;j<256;j++)a[i][j]=b.reduce(W(j)<<(8*i)).first;} W r(W x)const{return a[0][x&255]^a[1][x>>8&255]^a[2][x>>16&255]^a[3][x>>24&255]^a[4][x>>32&255]^a[5][x>>40&255]^a[6][x>>48&255]^a[7][x>>56&255];}};
W combine(const vector<W>&v,W m){W z=0;while(m){int i=__builtin_ctzll(m);if(i>=int(v.size()))throw runtime_error("mask");z^=v[i];m&=m-1;}return z;}
Basis basis(const vector<W>&v){Basis b;for(size_t i=0;i<v.size();i++)b.add(v[i],W(1)<<i);return b;}
struct Gate{W a,b;};
struct Landmark{W f,a,b;};
struct State{vector<W>v;vector<Gate>g;};
struct Stats{W lefts=0,kernels=0,direct=0,dependent=0,refused=0,searches=0;};
struct Found{bool ok=false;W a=0,b=0;};
bool contains(const Basis&b,const vector<W>&targets){for(W t:targets)if(b.reduce(t).first)return false;return true;}
// Exact solve for a right parity with a * right = desired modulo span(V).
Found factor(const State&s,const Landmark&t,int exhaustive,int random_cap,mt19937_64&rng,Stats&st){
 Basis B=basis(s.v);W target=B.reduce(t.f).first;if(!target)return {true,0,0};
 auto [xa,ma]=B.reduce(t.a);auto [xb,mb]=B.reduce(t.b);
 if(!xa&&!xb&&(t.a&t.b)==t.f){st.direct++;return {true,ma,mb};}
 LUT L(B);int d=s.v.size();W all=(W(1)<<d)-1;
 vector<W> tries;unordered_set<W> seen;
 auto add=[&](W a){a&=~W(1);if(a&&seen.insert(a).second)tries.push_back(a);};
 if(!xa)add(ma);if(!xb)add(mb);
 for(int j=1;j<d;j++)add(W(1)<<j);
 for(int j=1;j<d;j++)for(int k=j+1;k<d;k++)add((W(1)<<j)|(W(1)<<k));
 if(d<=exhaustive){for(W m=2;m<=all;m+=2)add(m);}
 else for(int i=0;i<random_cap;i++)add(rng()&all);
 st.searches++;
 for(W ma:tries){
  st.lefts++;W a=combine(s.v,ma);Basis P;
  for(int j=0;j<d;j++)P.add(L.r(a&s.v[j]),W(1)<<j);
  auto [rem,mb]=P.reduce(target);
  if(!rem&&mb){W actual=a&combine(s.v,mb);if(B.reduce(actual^t.f).first)throw runtime_error("factor certificate");st.kernels++;return {true,ma,mb};}
 }
 st.refused++;return {};
}
bool add_coord(State&s,const Landmark&t,int exhaustive,int cap,mt19937_64&rng,Stats&st){
 Basis B=basis(s.v);if(!B.reduce(t.f).first){st.dependent++;return true;}
 auto p=factor(s,t,exhaustive,cap,rng,st);if(!p.ok)return false;
 W z=combine(s.v,p.a)&combine(s.v,p.b);
 if(B.reduce(z^t.f).first||!B.reduce(z).first)throw runtime_error("bad coordinate");
 s.v.push_back(z);s.g.push_back({p.a,p.b});return true;
}
bool outputs(const State&s,const vector<W>&target,vector<W>&m){
 Basis B=basis(s.v);m.clear();for(W t:target){auto [r,z]=B.reduce(t);if(r)return false;m.push_back(z);if(combine(s.v,z)!=t)throw runtime_error("output proof");}return true;
}
int main(int argc,char**argv){try{
 if(argc!=7)throw runtime_error("INPUT OUT EXACT_DIM RANDOM_CAP SEED MAX_OMIT");
 ifstream f(argv[1]);ofstream o(argv[2]);int n,ng,no;
 if(!(f>>n>>ng>>no)||n<1||n>6||ng<0||ng>40||no<1||no>16)throw runtime_error("header");
 State initial;W one=n==6?~W(0):(W(1)<<(1<<n))-1;initial.v.push_back(one);
 for(int j=0;j<n;j++){W x=0;for(int a=0;a<(1<<n);a++)if(a>>j&1)x|=W(1)<<a;initial.v.push_back(x);}
 State orig=initial;vector<Landmark> land;
 for(int i=0;i<ng;i++){W a,b;if(!(f>>a>>b))throw runtime_error("gate");W x=combine(orig.v,a),y=combine(orig.v,b),z=x&y;orig.g.push_back({a,b});orig.v.push_back(z);land.push_back({z,x,y});}
 vector<W>target(no);for(W&t:target){if(!(f>>t)||t&~one)throw runtime_error("target");}
 vector<W> m;if(!outputs(orig,target,m))throw runtime_error("invalid seed");
 int exact=stoi(argv[3]),cap=stoi(argv[4]),maxomit=stoi(argv[6]);if(exact<1||exact>22||cap<0||maxomit<0||maxomit>2)throw runtime_error("budget");
 mt19937_64 rng(stoull(argv[5]));Stats st;State best=orig;int attempts=0,wins=0;
 auto try_one=[&](int a,int b,int policy){
  State s=initial;vector<bool>done(ng);if(a>=0)done[a]=true;if(b>=0)done[b]=true;
  int lim=ng-(a>=0)-(b>=0);attempts++;
  while(int(s.g.size())<lim && s.g.size()<best.g.size()){
   if(outputs(s,target,m))break;
   bool progress=false;
   // Rule grammar: direct output coordinate, then original semantic landmarks
   // in chronological / reverse order. Geometry is re-synthesized modulo V.
   if(policy&1)for(W t:target){if(basis(s.v).reduce(t).first&&add_coord(s,{t,0,0},exact,cap,rng,st)){progress=true;break;}}
   if(progress)continue;
   for(int k=0;k<ng;k++){
    int i=(policy&2)?ng-1-k:k;if(done[i])continue;
    if(add_coord(s,land[i],exact,cap,rng,st)){done[i]=true;progress=true;break;}
   }
   if(!progress)break;
  }
  if(outputs(s,target,m)&&s.g.size()<best.g.size()){best=s;wins++;cerr<<"improvement "<<best.g.size()<<" omit "<<a<<" "<<b<<" policy "<<policy<<"\n";}
 };
 // First run direct-target-first without excluding any landmark, then
 // all single exclusions. Paired exclusions are optional, not silently cheap.
 try_one(-1,-1,1);
 if(maxomit>=1)for(int a=0;a<ng;a++){try_one(a,-1,0);try_one(a,-1,1);}
 if(maxomit>=2)for(int a=0;a<ng;a++)for(int b=a+1;b<ng;b++)try_one(a,b,0);
 if(!outputs(best,target,m))throw runtime_error("bad output");
 o<<n<<" "<<best.g.size()<<" "<<m.size()<<"\n";for(auto g:best.g)o<<g.a<<" "<<g.b<<"\n";for(size_t j=0;j<m.size();j++)o<<(j?" ":"")<<m[j];o<<"\n";
 cerr<<"attempts="<<attempts<<" improvements="<<wins<<" baseline="<<ng<<" final="<<best.g.size()<<" left_trials="<<st.lefts<<" kernels="<<st.kernels<<" direct="<<st.direct<<" dependent="<<st.dependent<<" refused="<<st.refused<<" factor_searches="<<st.searches<<"\n";
 return 0;
}catch(const exception&e){cerr<<e.what()<<"\n";return 1;}}
