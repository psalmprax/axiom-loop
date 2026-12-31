#define main replay_main
#include "erasure_replay.cpp"
#undef main
#include <stdexcept>
int main(int argc,char**argv){
 assert(argc>=2);std::mt19937_64 rng(2027010499);U tests=0,clean=0,adverse=0,accepted_adverse=0,refused_malformed=0;
 for(int ix=1;ix<argc;ix++){
  Code c(argv[ix]);assert(c.t<64);
  for(I s=0;s<=2*c.t;s++)for(I j=0;j<7;j++){
   std::vector<I>flag,err,co;
   while(flag.size()<s){I x=rng()%c.n;if(std::find(flag.begin(),flag.end(),x)==flag.end())flag.push_back(x);}
   std::sort(flag.begin(),flag.end());for(I x:flag){if(rng()&1)err.push_back(x);else clean++;}
   I unknown=(2*c.t-s)/2,want=err.size()+unknown;
   while(err.size()<want){I x=rng()%c.n;if(!std::binary_search(flag.begin(),flag.end(),x)&&std::find(err.begin(),err.end(),x)==err.end())err.push_back(x);}
   std::sort(err.begin(),err.end());assert(erased(c,c.synd(err),flag,co)&&co==err);tests++;
   I x;do{x=rng()%c.n;}while(std::binary_search(flag.begin(),flag.end(),x)||std::binary_search(err.begin(),err.end(),x));
   err.push_back(x);std::sort(err.begin(),err.end());
   if(erased(c,c.synd(err),flag,co)){
    assert(c.synd(co)==c.synd(err));I u=0;for(I y:co)u+=!std::binary_search(flag.begin(),flag.end(),y);
    assert(2*u+s<=2*c.t&&co!=err);accepted_adverse++;
   }else assert(co.empty());
   adverse++;
  }
  std::vector<I>co;assert(!erased(c,c.synd({}),{1,1},co)&&co.empty());refused_malformed++;
  assert(!erased(c,c.synd({}),{c.n},co)&&co.empty());refused_malformed++;
  std::vector<I>flag(2*c.t+1);for(I i=0;i<flag.size();i++)flag[i]=i;
  assert(!erased(c,c.synd({}),flag,co)&&co.empty());refused_malformed++;
 }
 std::cout<<"{\"passed\":true,\"valid_boundary_controls\":"<<tests<<",\"clean_flag_occurrences\":"<<clean<<",\"over_budget_controls\":"<<adverse<<",\"accepted_over_budget_inputs_with_legal_alternate_repair\":"<<accepted_adverse<<",\"malformed_controls_rejected\":"<<refused_malformed<<"}\n";
}
