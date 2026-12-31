// Use the actual frozen R1 native table reader and decoder unchanged.
#define main r1_bch_main
#include "../../qos-nexus-qec/rate-bound/bch_native.cpp"
#undef main
#include <map>
#include <sstream>
int main(int argc,char**argv){
 assert(argc==8);std::string dir=argv[1],profile=argv[2],basis=argv[3];U tiles=std::stoul(argv[4]);W threshold=std::stoull(argv[5]),seed=std::stoull(argv[6]),desired=std::stoull(argv[7]);assert(basis=="x"||basis=="z");
 std::map<std::pair<U,U>,Code>codes;std::vector<const Code*>levels;std::stringstream ss(profile);std::string x;
 while(std::getline(ss,x,',')){auto p=x.find(':');assert(p!=std::string::npos);U n=std::stoul(x.substr(0,p)),t=std::stoul(x.substr(p+1));auto key=std::make_pair(n,t);if(!codes.count(key))codes.emplace(key,load(dir,n,t));levels.push_back(&codes.at(key));}
 assert(!levels.empty()&&levels.size()<=6);W n=1,k=1;for(auto p:levels){assert(n<=UINT64_MAX/p->n&&k<=UINT64_MAX/p->k);n*=p->n;k*=p->k;}assert(n<=300000000&&desired<=k*tiles);
 std::mt19937_64 rng(seed);std::vector<LevelStats>stats(levels.size());W rawerrs=0,errs=0,unused=0,target=0;auto t0=std::chrono::steady_clock::now();
 for(U tile=0;tile<tiles;tile++){
  std::vector<uint8_t>state(n);for(auto&v:state){v=rng()<threshold;rawerrs+=v;}
  W kp=1;for(U i=0;i<levels.size();i++){state=decode(*levels[i],state,kp,basis=="x",stats[i]);kp*=levels[i]->k;}
  assert(state.size()==k);W want=std::min(k,desired-target);for(W i=0;i<k;i++){if(i<want)errs+=state[i];else unused+=state[i];}target+=want;
 }
 assert(target==desired);W elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t0).count();
 std::cout<<"{\"passed\":true,\"profile\":\""<<profile<<"\",\"basis\":\""<<basis<<"\",\"tiles\":"<<tiles<<",\"physical_data_bits_sampled\":"<<n*tiles<<",\"logical_capacity\":"<<k*tiles<<",\"target_logical_bits_read\":"<<target<<",\"sample_threshold_u64\":"<<threshold<<",\"seed\":"<<seed<<",\"raw_effective_errors\":"<<rawerrs<<",\"target_logical_errors\":"<<errs<<",\"unused_logical_errors\":"<<unused<<",\"elapsed_ns\":"<<elapsed<<",\"levels\":[";
 for(U i=0;i<stats.size();i++){auto s=stats[i];std::cout<<(i?",":"")<<"{\"n\":"<<levels[i]->n<<",\"t\":"<<levels[i]->t<<",\"decoded_coordinate_blocks\":"<<s.decoded<<",\"nonzero_input_blocks\":"<<s.nonzero<<",\"syndrome_lookup_misses\":"<<s.miss<<",\"logical_error_bits\":"<<s.logical_errors<<",\"output_bits\":"<<s.output_bits<<"}";}std::cout<<"],\"scope\":\"actual frozen R1 native CSS table lookup decoder reused on selected full-width R2 profile; every physical data bit sampled; fixed-duration destructive endpoint only; no coherent statevector or hardware claim\"}\n";
}
