// AXIOM-GEO bridge discovery: synthesize new coordinates outside the
// incumbent chart. A bridge is ranked by how many exact target directions
// become products after extending the chart. No sample fingerprints.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>
using namespace std;using W=uint64_t;
struct B {array<W,64> r{},m{};int rank=0;
 pair<W,W> reduce(W v,W u=0)const{for(int j=63;j>=0;j--)if(v>>j&1&&r[j]){v^=r[j];u^=m[j];}return {v,u};}
 bool add(W x,W u=0){auto[v,w]=reduce(x,u);if(!v)return false;int h=63-__builtin_clzll(v);r[h]=v;m[h]=w;rank++;return true;}
};
struct L {W a[8][256];L(const B&b){for(int i=0;i<8;i++)for(int x=0;x<256;x++)a[i][x]=b.reduce(W(x)<<(8*i)).first;} W r(W x)const{return a[0][x&255]^a[1][x>>8&255]^a[2][x>>16&255]^a[3][x>>24&255]^a[4][x>>32&255]^a[5][x>>40&255]^a[6][x>>48&255]^a[7][x>>56&255];}};
W combine(const vector<W>&v,W m){W z=0;while(m){int i=__builtin_ctzll(m);if(i>=int(v.size()))throw runtime_error("mask");z^=v[i];m&=m-1;}return z;}
B basis(const vector<W>&v){B b;for(size_t i=0;i<v.size();i++)b.add(v[i],W(1)<<i);return b;}
struct G{W a,b,z;};
struct Bridge{G g;W outside;int gain;};
struct State{vector<W>v;vector<G>g;};
bool check(State&s,const vector<W>&t,vector<W>&out){B b=basis(s.v);out.clear();for(W x:t){auto[r,m]=b.reduce(x);if(r)return false;out.push_back(m);}return true;}
int main(int argc,char**argv){try{
 if(argc!=8)throw runtime_error("INPUT OUT PREFIX RANDOM_RIGHT TOP SEED EXACT_LEFT_DIM");
 ifstream f(argv[1]);ofstream o(argv[2]);int n,ng,no;if(!(f>>n>>ng>>no)||n<1||n>6||ng<1||ng>40||no<1||no>16)throw runtime_error("header");
 State original;W one=n==6?~W(0):(W(1)<<(1<<n))-1;original.v.push_back(one);
 for(int j=0;j<n;j++){W x=0;for(int a=0;a<(1<<n);a++)if(a>>j&1)x|=W(1)<<a;original.v.push_back(x);}
 for(int i=0;i<ng;i++){W a,b;if(!(f>>a>>b))throw runtime_error("gate");W z=combine(original.v,a)&combine(original.v,b);original.v.push_back(z);original.g.push_back({a,b,z});}
 vector<W> target(no);for(W&t:target)if(!(f>>t))throw runtime_error("target");
 vector<W> outs;if(!check(original,target,outs))throw runtime_error("invalid seed");
 int prefix=stoi(argv[3]),random_right=stoi(argv[4]),top=stoi(argv[5]),exact_dim=stoi(argv[7]);mt19937_64 rng(stoull(argv[6]));
 if(prefix<0||prefix>=ng||random_right<0||top<1||top>200||exact_dim>22)throw runtime_error("bounds");
 State base=original;base.g.resize(prefix);base.v.resize(n+1+prefix);int d=base.v.size();W all=(W(1)<<d)-1;
 B V=basis(base.v),E=V;for(W t:target)E.add(t);int missing=E.rank-V.rank;
 L LV(V),LE(E);vector<W> left,right;
 for(int i=1;i<d;i++){left.push_back(W(1)<<i);for(int j=i+1;j<d;j++)left.push_back((W(1)<<i)|(W(1)<<j));}
 right=left;for(int i=0;i<random_right;i++){W m=rng()&all&~W(1);if(m)right.push_back(m);}
 sort(right.begin(),right.end());right.erase(unique(right.begin(),right.end()),right.end());
 unordered_set<W> seen;vector<Bridge>bs;W tested=0;int maxgain=0;
 for(W a:left){W av=combine(base.v,a);for(W b:right){
  tested++;W z=av&combine(base.v,b),r=LV.r(z);if(!r||!seen.insert(r).second)continue;
  W outside=LE.r(z);if(!outside)continue;
  int p=63-__builtin_clzll(outside),q=63-__builtin_clzll(r);
  B kernel,gain;
  // Quotient by V + target + bridge, then measure the target gain of
  // all independent right-factor kernel directions using bridge as left.
  for(int j=0;j<d;j++){
   W w=z&base.v[j],x=LE.r(w);if(x>>p&1)x^=outside;
   auto [u,m]=kernel.reduce(x,W(1)<<j);
   if(u){kernel.add(u,m);continue;}
   W prod=z&combine(base.v,m),v=LV.r(prod);if(v>>q&1)v^=r;gain.add(v);
  }
  maxgain=max(maxgain,gain.rank);
  bs.push_back({{a,b,z},outside,gain.rank});
 }}
 sort(bs.begin(),bs.end(),[](auto&a,auto&b){if(a.gain!=b.gain)return a.gain>b.gain;
 int ca=__builtin_popcountll(a.g.a)+__builtin_popcountll(a.g.b),cb=__builtin_popcountll(b.g.a)+__builtin_popcountll(b.g.b);
 if(ca!=cb)return ca<cb;return a.g.z<b.g.z;});if(int(bs.size())>top)bs.resize(top);
 int best=ng;State bests=original;W completion_trials=0,left_trials=0;int bestgain=0;
 auto complete=[&](vector<int> bridges){
  State s=base;B B0=V;
  for(int i:bridges){auto z=bs[i].g;if(!B0.add(z.z,W(1)<<s.v.size()))return;s.g.push_back(z);s.v.push_back(z.z);}
  if(int(s.g.size())>=best)return;
  vector<W> m;if(check(s,target,m)){best=s.g.size();bests=s;return;}
  B C=basis(s.v),F=C;for(W t:target)F.add(t);L LC(C),LF(F);B gain;vector<G> chosen;
  int k=s.v.size();W mask=(W(1)<<k)-1;
  vector<W> tries;unordered_set<W> unique;
  auto add=[&](W a){a&=~W(1);if(a&&unique.insert(a).second)tries.push_back(a);};
  for(int j=k-1;j>0;j--)add(W(1)<<j);
  for(int a=k-1;a>0;a--)for(int b=a-1;b>0;b--)add((W(1)<<a)|(W(1)<<b));
  if(k<=exact_dim){for(W a=2;a<=mask;a+=2)add(a);}
  else for(int i=0;i<random_right;i++)add(rng()&mask);
  completion_trials++;
  for(W a:tries){left_trials++;W av=combine(s.v,a);B ker;
   for(int j=0;j<k;j++){
    W z=av&s.v[j],v=LF.r(z);auto [r,m]=ker.reduce(v,W(1)<<j);
    if(r){ker.add(r,m);continue;}
    W val=av&combine(s.v,m),u=LC.r(val);
    if(gain.add(u))chosen.push_back({a,m,val});
   }
   if(gain.rank==F.rank-C.rank)break;
  }
  bestgain=max(bestgain,gain.rank);
  for(auto g:chosen){s.g.push_back(g);s.v.push_back(g.z);}
  if(check(s,target,m)&&int(s.g.size())<best){best=s.g.size();bests=s;cerr<<"improvement "<<best<<" bridges "<<bridges.size()<<" gain "<<gain.rank<<"\n";}
 };
 for(int i=0;i<int(bs.size());i++)complete({i});
 if(prefix+2+missing<best)for(int i=0;i<int(bs.size());i++)for(int j=i+1;j<int(bs.size());j++)if(bs[i].outside!=bs[j].outside)complete({i,j});
 if(!check(bests,target,outs))throw runtime_error("bad output");
 o<<n<<" "<<bests.g.size()<<" "<<outs.size()<<"\n";for(auto g:bests.g)o<<g.a<<" "<<g.b<<"\n";for(size_t j=0;j<outs.size();j++)o<<(j?" ":"")<<outs[j];o<<"\n";
 cerr<<"prefix="<<prefix<<" target_rank="<<missing<<" factor_products="<<tested<<" distinct_extensions="<<seen.size()<<" bridge_gain_max="<<maxgain<<" retained_bridges="<<bs.size()<<" completion_tests="<<completion_trials<<" completion_lefts="<<left_trials<<" completed_target_rank_max="<<bestgain<<" baseline="<<ng<<" final="<<best<<"\n";
 return 0;
}catch(const exception&e){cerr<<e.what()<<"\n";return 1;}}
