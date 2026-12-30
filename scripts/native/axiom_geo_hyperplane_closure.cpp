// Exact Boolean-function geometry: search codimension-one supports of the
// incumbent's truth-space, containing input and output subspaces.
// Relaxed closure uses sums of products; failure is a sound exclusion for
// all AND networks contained in that chart. Actual closure admits only a
// single product of two already available affine functions per gate.
#include <cstdint>
#include <array>
#include <vector>
#include <algorithm>
#include <iostream>
#include <fstream>
#include <random>
#include <map>
#include <tuple>
#include <unordered_map>
#include <functional>
#include <stdexcept>
using U=uint64_t;using V=std::vector<U>;
static int hi(U x){return 63-__builtin_clzll(x);}
static int pc(U x){return __builtin_popcountll(x);}
struct B{
 std::array<U,64> row{},mask{};int rank=0;
 std::pair<U,U> red(U v,U m=0)const{while(v){int k=hi(v);if(!row[k])break;v^=row[k];m^=mask[k];} // preserve missing pivots and continue below
   if(!v)return {0,m};U r=0;while(v){int k=hi(v);if(row[k]){v^=row[k];m^=mask[k];}else{r|=U(1)<<k;v^=U(1)<<k;}}return {r,m};}
 bool add(U v,U m=0){auto [r,c]=red(v,m);if(!r)return false;int k=hi(r);row[k]=r;mask[k]=c;rank++;return true;}
};
static B basis(const V& v){B b;for(size_t i=0;i<v.size();i++)b.add(v[i],U(1)<<i);return b;}
static U lin(const V& v,U m){U a=0;while(m){int i=__builtin_ctzll(m);m&=m-1;if(i>=int(v.size()))throw std::runtime_error("bad mask");a^=v[i];}return a;}
static V inputs(){V v{~U(0)};for(int j=0;j<6;j++){U a=0;for(int x=0;x<64;x++)if(x>>j&1)a|=U(1)<<x;v.push_back(a);}return v;}
struct Net{std::vector<std::pair<U,U>> gates;V out;};
static V values(const Net& n){V v=inputs();for(auto [a,b]:n.gates)v.push_back(lin(v,a)&lin(v,b));return v;}
static bool covers(const B& b,const V& t){for(U x:t)if(b.red(x).first)return false;return true;}
static V nullspace(const V& rows,int n){B b=basis(rows);V dirs;for(int j=0;j<n;j++)if(!b.row[j]){U v=U(1)<<j;for(int k=0;k<n;k++)if(b.row[k]&&(pc(b.row[k]&v)&1))v^=U(1)<<k;dirs.push_back(v);}return dirs;}
static V hyperplane(const V& base,U h){V H;int p=hi(h);for(int j=0;j<int(base.size());j++)if(j!=p)H.push_back(base[j]^((h>>j&1)?base[p]:0));return H;}
// Map truth values to quotient of fixed H; byte LUT saves repeated elimination.
struct Q{std::array<U,2048> lut{};Q(const B& b){for(int i=0;i<8;i++)for(int x=1;x<256;x++){int bit=__builtin_ctz((unsigned)x);lut[256*i+x]=lut[256*i+(x&(x-1))]^b.red(U(1)<<(8*i+bit)).first;}}U red(U x)const{U r=0;for(int i=0;i<8;i++)r^=lut[256*i+((x>>(8*i))&255)];return r;}};
// All pair products span the multiplication image. Eliminate their
// external quotient, tracking full truth values instead of coefficient masks.
static int relaxed(const Q& q, const V& t){V k=inputs();B b=basis(k);while(!covers(b,t)){
 B ext;V newv;int n=k.size();for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
 U p=k[i]&k[j];auto [r,m]=ext.red(q.red(p),p);
 if(r)ext.add(r,m);else if(b.add(m)){newv.push_back(m);}
 }
 if(newv.empty())return -b.rank;
 for(U w:newv)k.push_back(w);
 }return b.rank;}
struct Attempt{Net net;int rank;U probes;bool complete;bool exact_stall;};
static Attempt actual(const Q& q,const V& target,U seed,U cap,const Net* prefer=nullptr){
 V k=inputs();B b=basis(k);Net n;U probes=0;std::mt19937_64 rng(seed);
 while(!covers(b,target)){
  if(prefer){
   V pv=values(*prefer);bool admitted=false;
   for(size_t i=0;i<prefer->gates.size();i++){
    auto [a,c]=prefer->gates[i];U x=lin(pv,a),y=lin(pv,c),z=x&y;
    if(q.red(z)||!b.red(z).first)continue;
    auto ax=b.red(x),by=b.red(y);
    if(ax.first||by.first)continue;
    n.gates.emplace_back(ax.second,by.second);b.add(z,U(1)<<k.size());k.push_back(z);admitted=true;break;
   }
   if(admitted)continue;
  }
  int d=k.size();U max=(U(1)<<(d-1))-1;bool found=false;
  // Constant complements change product only by an available affine term.
  // Hence enumerate left masks without the constant bit.
  auto probe=[&](U lm){
   probes++;U a=lin(k,lm);B ext;V candidates;
   for(int j=1;j<d;j++){
   U p=a&k[j];auto [r,m]=ext.red(q.red(p),U(1)<<j);
   if(r){ext.add(r,m);continue;}
   U y=a&lin(k,m);if(q.red(y))throw std::runtime_error("kernel error");
   if(b.add(y,U(1)<<k.size())){k.push_back(y);n.gates.emplace_back(lm,m);found=true;}
   }
   return found;
  };
  U local=0;bool exhaustive=max<=cap;
  if(exhaustive){for(U m=1;m<=max&&!found;m++){local++;probe(m<<1);}}
  else{
   for(int i=1;i<d&&!found;i++){local++;probe(U(1)<<i);}
   for(int i=1;i<d&&!found;i++)for(int j=i+1;j<d&&!found;j++){local++;probe((U(1)<<i)|(U(1)<<j));}
   for(int i=1;i<d&&!found;i++)for(int j=i+1;j<d&&!found;j++)for(int l=j+1;l<d&&!found;l++){local++;probe((U(1)<<i)|(U(1)<<j)|(U(1)<<l));}
   while(local<cap&&!found){local++;probe((1+rng()%max)<<1);}
  }
  if(!found)return {n,b.rank,probes,false,exhaustive};
 }
 for(U x:target)n.out.push_back(b.red(x).second);
 return {n,b.rank,probes,true,false};
}
static int frontier(const Net& z){
 int n=z.gates.size();U all=(U(1)<<n)-1;std::unordered_map<U,int> mem;
 std::function<int(U)> solve=[&](U mask)->int{
  if(mask==all)return 0;
  auto it=mem.find(mask);if(it!=mem.end())return it->second;
  int best=n;
  for(int i=0;i<n;i++)if(!(mask>>i&1)&&!(((z.gates[i].first|z.gates[i].second)>>7)&~mask)){
   U u=mask|(U(1)<<i);B b;
   for(int j=0;j<n;j++)if(!(u>>j&1)){b.add((z.gates[j].first>>7)&u);b.add((z.gates[j].second>>7)&u);}
   best=std::min(best,std::max(b.rank,solve(u)));
  }
  mem[mask]=best;return best;
 };return solve(0);
}
static U parity_cost(const Net& n){U z=0;for(auto [a,b]:n.gates)z+=4*(pc(a)+pc(b));for(U m:n.out)z+=pc(m);return z;}
static void emit(std::ostream& f,const Net& n){f<<"{\"gates\":[";for(size_t i=0;i<n.gates.size();i++){if(i)f<<",";f<<"["<<n.gates[i].first<<","<<n.gates[i].second<<"]";}f<<"],\"output_masks\":[";for(size_t i=0;i<n.out.size();i++){if(i)f<<",";f<<n.out[i];}f<<"]}";}
int main(int argc,char**argv){try{
 if(argc!=5&&argc!=6)throw std::runtime_error("source output cap candidate-limit [portfolio]");
 std::ifstream in(argv[1]);int n,o;
 if(!(in>>n>>o)||n<1||n>30||o<1||o>64)throw std::runtime_error("invalid source size");
 Net root;for(int i=0;i<n;i++){U a,b;if(!(in>>a>>b)||a>>(7+i)||b>>(7+i))throw std::runtime_error("noncausal source");root.gates.emplace_back(a,b);}
 for(int i=0;i<o;i++){U m;if(!(in>>m)||m>>(7+n))throw std::runtime_error("bad output mask");root.out.push_back(m);}
 V v=values(root),t;for(U m:root.out)t.push_back(lin(v,m));
 if(basis(v).rank!=int(v.size()))throw std::runtime_error("dependent source");
 V constraints=root.out;for(int i=0;i<7;i++)constraints.push_back(U(1)<<i);
 V dirs=nullspace(constraints,v.size());V hs;for(U m=1;m<(U(1)<<dirs.size());m++){U h=lin(dirs,m);for(U c:constraints)if(pc(h&c)&1)throw std::runtime_error("not orthogonal");hs.push_back(h);}
 std::vector<std::pair<U,int>> survivors;std::map<int,int> histogram;
 for(U h:hs){Q q(basis(hyperplane(v,h)));int r=relaxed(q,t);histogram[r]++;if(r>0)survivors.emplace_back(h,r);}
 std::cerr<<"all "<<hs.size()<<" relaxed survivors "<<survivors.size()<<"\n";
 // Deterministic: smaller relaxed closure first, then sparse functional.
 std::sort(survivors.begin(),survivors.end(),[](auto a,auto b){return std::tuple(a.second,pc(a.first),a.first)<std::tuple(b.second,pc(b.first),b.first);});
 U cap=std::stoull(argv[3]),limit=std::stoull(argv[4]),probes=0;int tested=0,stalls=0;Net best=root;bool width=argc==6&&(std::string(argv[5])=="width"||std::string(argv[5])=="widthprefer");int bestfront=width?frontier(root):0;
 std::ofstream f(argv[2]);f<<"{\"baseline_and\":"<<n<<",\"source_rank\":"<<v.size()<<",\"hyperplanes\":"<<hs.size()<<",\"relaxed_survivors\":"<<survivors.size()<<",\"relaxed_histogram\":{";
 bool first=true;for(auto [k,count]:histogram){if(!first)f<<",";first=false;f<<"\""<<k<<"\":"<<count;}f<<"},\"cap\":"<<cap<<",\"actual\":[";
 for(auto [h,rel]:survivors){if(U(tested)>=limit)break;Q q(basis(hyperplane(v,h)));auto a=actual(q,t,83001+h,cap,argc==6&&(std::string(argv[5])=="prefer"||std::string(argv[5])=="widthprefer")?&root:nullptr);probes+=a.probes;
 if(tested++)f<<",";f<<"{\"h\":"<<h<<",\"relaxed_rank\":"<<rel<<",\"actual_rank\":"<<a.rank<<",\"probes\":"<<a.probes<<",\"complete\":"<<(a.complete?"true":"false")<<",\"exact_stall\":"<<(a.exact_stall?"true":"false");if(width&&a.complete){f<<",\"frontier\":"<<frontier(a.net)<<",\"network\":";emit(f,a.net);}f<<"}";f.flush();
 if(a.exact_stall)stalls++;
 if(a.complete){
 V av=values(a.net);for(int j=0;j<o;j++)if(lin(av,a.net.out[j])!=t[j])throw std::runtime_error("bad result");
 int newfront=width?frontier(a.net):0;
 if(std::tuple(a.net.gates.size(),newfront,parity_cost(a.net))<std::tuple(best.gates.size(),bestfront,parity_cost(best))){best=a.net;bestfront=newfront;std::cerr<<"improved "<<best.gates.size()<<" parity "<<parity_cost(best)<<" h "<<h<<"\n";if(argc==5)break;}
 }
 if(tested%100==0)std::cerr<<"tested "<<tested<<" probes "<<probes<<"\n";
 }
 f<<"],\"actual_tested\":"<<tested<<",\"exact_stalls\":"<<stalls<<",\"probes\":"<<probes<<",\"final_and\":"<<best.gates.size()<<",\"final\":";emit(f,best);f<<"}\n";
 return 0; }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
