// R9: reuse exact R8 truth-space routines, but search different constructive
// bases of an admitted hyperplane. Each step is an actual product of already
// available affine factors; no assumption that a smaller frontier follows.
#define main r8_legacy_main
#include "axiom_geo_hyperplane_closure.cpp"
#undef main
static int consuming_frontier(const Net& z){
 int n=z.gates.size();U all=(U(1)<<n)-1;std::unordered_map<U,int> mem;
 auto rank=[&](U mask){U m=(mask<<7)|126ULL;B b;for(U o:z.out)b.add(o&m);
  for(int j=0;j<n;j++)if(!(mask>>j&1)){b.add(z.gates[j].first&m);b.add(z.gates[j].second&m);}return b.rank;};
 std::function<int(U)> solve=[&](U mask)->int{
  if(mask==all)return rank(mask);
  auto it=mem.find(mask);if(it!=mem.end())return it->second;
  int best=n+6;
  for(int i=0;i<n;i++)if(!(mask>>i&1)&&!(((z.gates[i].first|z.gates[i].second)>>7)&~mask)){
   U u=mask|(U(1)<<i);best=std::min(best,std::max(rank(mask),solve(u)));
  }
  mem[mask]=best;return best;
 };return solve(0);
}
static Net readnet(const std::string& path){
 std::ifstream in(path);int n,o;if(!(in>>n>>o)||n<1||n>30||o<1||o>64)throw std::runtime_error("bad net");
 Net z;for(int i=0;i<n;i++){U a,b;if(!(in>>a>>b)||a>>(7+i)||b>>(7+i))throw std::runtime_error("bad gates");z.gates.emplace_back(a,b);}
 for(int i=0;i<o;i++){U m;if(!(in>>m)||m>>(7+n))throw std::runtime_error("bad output");z.out.push_back(m);}return z;
}
static std::vector<std::pair<U,U>> factors(const Net& z){
 V v=values(z);std::vector<std::pair<U,U>> out;
 for(auto [a,b]:z.gates)out.emplace_back(lin(v,a),lin(v,b));return out;
}
static Net generate(const B& H,const V& target,const std::vector<std::pair<U,U>>& pool,U seed,int policy){
 std::mt19937_64 rng(seed);V k=inputs();B b=basis(k);Net out;
 while(!covers(b,target)){
  std::vector<std::tuple<int,U,U,U>> viable;
  for(auto [x,y]:pool){U z=x&y;if(H.red(z).first||!b.red(z).first)continue;
   auto [r,a]=b.red(x);auto [s,c]=b.red(y);if(r||s)continue;
   viable.emplace_back(pc(a)+pc(c),a,c,z);
  }
  if(viable.empty())throw std::runtime_error("guided closure stalled");
  std::shuffle(viable.begin(),viable.end(),rng);
  if(policy)std::stable_sort(viable.begin(),viable.end(),[](auto a,auto b){return std::get<0>(a)<std::get<0>(b);});
  size_t limit=policy==1?1:policy==2?std::min(size_t(3),viable.size()):viable.size();
  auto [cost,a,c,z]=viable[rng()%limit];
  out.gates.emplace_back(a,c);b.add(z,U(1)<<k.size());k.push_back(z);
 }
 for(U x:target)out.out.push_back(b.red(x).second);
 return out;
}
int main(int argc,char**argv){try{
 if(argc<5)throw std::runtime_error("SOURCE OUTPUT TRIALS GUIDE...");
 Net root=readnet(argv[1]);V v=values(root),target;for(U m:root.out)target.push_back(lin(v,m));
 U trials=std::stoull(argv[3]);std::vector<Net> guides;std::vector<std::pair<U,U>> pool=factors(root);
 for(int i=4;i<argc;i++){auto z=readnet(argv[i]);auto f=factors(z);pool.insert(pool.end(),f.begin(),f.end());guides.push_back(z);}
 std::sort(pool.begin(),pool.end());pool.erase(std::unique(pool.begin(),pool.end()),pool.end());
 std::ofstream f(argv[2]);f<<"{\"pool\":"<<pool.size()<<",\"trials_per_chart\":"<<trials<<",\"charts\":[";
 bool first=true;int bestfront=100;U total=0;Net best=root;
 for(size_t g=0;g<guides.size();g++){
  Net guide=guides[g];B H=basis(values(guide));if(!covers(H,target))throw std::runtime_error("guide not equivalent");
  auto gp=factors(guide);for(auto p:gp)if(std::find(pool.begin(),pool.end(),p)==pool.end())throw std::runtime_error("lost guide");
  std::map<int,int> hist;Net local=guide;int lf=consuming_frontier(guide);std::vector<std::pair<U,Net>> low;
  for(U i=0;i<trials;i++){
   Net a=generate(H,target,pool,930000+g*100000+i,i%3);
   int p=consuming_frontier(a);hist[p]++;total++;if(p<=12)low.emplace_back(i,a);
   V av=values(a);for(size_t j=0;j<a.out.size();j++)if(lin(av,a.out[j])!=target[j])throw std::runtime_error("invalid network");
   if(std::tuple(a.gates.size(),p,parity_cost(a))<std::tuple(local.gates.size(),lf,parity_cost(local))){local=a;lf=p;std::cerr<<"guide "<<g<<" new "<<a.gates.size()<<" frontier "<<p<<" parity "<<parity_cost(a)<<" trial "<<i<<"\n";}
   if(std::tuple(a.gates.size(),p,parity_cost(a))<std::tuple(best.gates.size(),bestfront,parity_cost(best))){best=a;bestfront=p;}
  }
  if(!first)f<<",";first=false;f<<"{\"guide\":"<<g<<",\"old_frontier\":"<<consuming_frontier(guide)<<",\"best_frontier\":"<<lf<<",\"histogram\":{";
  bool comma=false;for(auto [k,c]:hist){if(comma)f<<",";comma=true;f<<"\""<<k<<"\":"<<c;}
  f<<"},\"best\":";emit(f,local);f<<",\"low_frontier\":[";bool lc=false;for(auto& [i,a]:low){if(lc)f<<",";lc=true;f<<"{\"trial\":"<<i<<",\"network\":";emit(f,a);f<<"}";}f<<"]}";f.flush();
 }
 f<<"],\"total\":"<<total<<",\"best_frontier\":"<<bestfront<<",\"best\":";emit(f,best);f<<"}\n";
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
