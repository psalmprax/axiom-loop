// Actual frozen R2 native algebraic BCH decoder and level operation reused.
#define main r2_extended_main
#include "../../qos-nexus-qec-r2/extended/decode.cpp"
#undef main
int main(int argc,char**argv){
 assert(argc>=9);std::string dir=argv[1],mode=argv[2],basis=argv[3];W tiles=std::stoull(argv[4]),threshold=std::stoull(argv[5]),seed=std::stoull(argv[6]),want=std::stoull(argv[7]);assert(basis=="x"||basis=="z");
 std::vector<Code>cs;for(int i=8;i<argc;i++)cs.emplace_back(dir+"/"+argv[i]+"-decoder.txt");W n=1,k=1;for(auto&c:cs){assert(n<=UINT64_MAX/c.n&&k<=UINT64_MAX/c.k);n*=c.n;k*=c.k;}std::mt19937_64 rng(seed);
 if(mode=="test"){
  W corrected=0,adverse=0;std::vector<std::pair<W,W>>per;
  for(auto&c:cs){W a=0,b=0;for(U w=0;w<=c.t+2;w++)for(U it=0;it<300;it++){std::vector<U>e,co;while(e.size()<w){U q=rng()%c.n;if(std::find(e.begin(),e.end(),q)==e.end())e.push_back(q);}std::sort(e.begin(),e.end());bool ok=c.repair(c.syn(e),co);if(w<=c.t){assert(ok&&e==co);++a;}else{assert(!ok||co!=e);++b;}}per.emplace_back(a,b);corrected+=a;adverse+=b;}
  std::cout<<"{\"passed\":true,\"seed\":"<<seed<<",\"actual_correctable_cases\":"<<corrected<<",\"over_capacity_controls\":"<<adverse<<",\"components\":[";
  for(U i=0;i<cs.size();i++)std::cout<<(i?",":"")<<"{\"n\":"<<cs[i].n<<",\"t\":"<<cs[i].t<<",\"corrected\":"<<per[i].first<<",\"adverse\":"<<per[i].second<<"}";std::cout<<"]}\n";return 0;
 }
 assert(mode=="run"&&want<=tiles*k&&n<=200000000);std::vector<Stats>st(cs.size());W raw=0,errs=0,padded=0,target=0;auto begin=std::chrono::steady_clock::now();
 for(W b=0;b<tiles;b++){std::vector<uint8_t>a(n);for(auto&v:a){v=rng()<threshold;raw+=v;}W lane=1;for(U i=0;i<cs.size();++i){a=level(cs[i],a,lane,basis=="x",st[i]);lane*=cs[i].k;}assert(a.size()==k);W count=std::min(want-target,k);for(W j=0;j<k;j++){if(j<count)errs+=a[j];else padded+=a[j];}target+=count;}
 assert(target==want);auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();std::cout<<"{\"passed\":true,\"basis\":\""<<basis<<"\",\"tiles\":"<<tiles<<",\"data_samples\":"<<n*tiles<<",\"logical_capacity\":"<<k*tiles<<",\"target_read\":"<<target<<",\"threshold_u64\":"<<threshold<<",\"seed\":"<<seed<<",\"raw_errors\":"<<raw<<",\"target_errors\":"<<errs<<",\"padding_errors\":"<<padded<<",\"elapsed_ns\":"<<elapsed<<",\"levels\":[";for(U i=0;i<st.size();++i){auto s=st[i];std::cout<<(i?",":"")<<"{\"n\":"<<cs[i].n<<",\"k\":"<<cs[i].k<<",\"t\":"<<cs[i].t<<",\"blocks\":"<<s.blocks<<",\"nonzero\":"<<s.nonzero<<",\"miss\":"<<s.miss<<",\"logical_error_bits\":"<<s.errors<<",\"output\":"<<s.output<<"}";}std::cout<<"]}\n";
}
