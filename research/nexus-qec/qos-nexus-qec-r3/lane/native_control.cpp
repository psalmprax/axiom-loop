#define main original_main
#include "../../qos-nexus-qec-r2/extended/decode.cpp"
#undef main
int main(int argc,char**argv){
 assert(argc==2);Code c(argv[1]);assert(c.n==511&&c.t==15);
 std::vector<U>cw,err,co,expected;
 for(U i=0;i<c.n;++i)if(c.exp[i]<32)cw.push_back(i);
 auto synd=c.syn(cw);assert(cw.size()==31&&std::all_of(synd.begin(),synd.end(),[](U x){return x==0;}));
 err.assign(cw.begin(),cw.begin()+16);expected.assign(cw.begin()+16,cw.end());
 bool ok=c.repair(c.syn(err),co);assert(ok&&co==expected);
 std::mt19937_64 rng(2026123199);size_t misc=0,miss=0;
 for(U i=0;i<1000;++i){
  err.clear();while(err.size()<16){U j=rng()%c.n;if(std::find(err.begin(),err.end(),j)==err.end())err.push_back(j);}
  std::sort(err.begin(),err.end());ok=c.repair(c.syn(err),co);
  if(ok){assert(co.size()==15);for(U j:co)assert(!std::binary_search(err.begin(),err.end(),j));++misc;}
  else{assert(co.empty());++miss;}
 }
 std::cout<<"{\"passed\":true,\"actual_weight31_witness\":true,\"adverse_weight16_miscorrected_to_weight15\":true,\"fresh_uniform_weight16_controls\":1000,\"observed_miscorrections\":"<<misc<<",\"observed_misses\":"<<miss<<",\"scope\":\"finite controls only; no empirical probability bound\"}\n";
}
