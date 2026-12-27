#include <cstdint>
#include <vector>
#include <array>
#include <iostream>
#include <unordered_map>
#include <unordered_set>
#include <algorithm>
using U=uint64_t;
std::array<uint32_t,64> cols;
struct Entry { uint32_t sig;U m;};
std::vector<Entry> rows;
std::unordered_map<uint32_t,U> lookup;
void gen(unsigned at,unsigned k,uint32_t s,U m){
 if(!k){rows.push_back({s,m});if(!lookup.emplace(s,m).second)std::abort();return;}
 for(unsigned j=at;j+k<=64;j++)gen(j+1,k-1,s^cols[j],m|(1ull<<j));
}
int main(int argc,char** argv){
 unsigned radius=argc==2?std::stoi(argv[1]):4;if(radius!=4&&radius!=5)return 2;
 std::array<U,32> h;for(auto &a:h)if(!(std::cin>>a))return 1;
 for(unsigned j=0;j<64;j++)for(unsigned i=0;i<32;i++)cols[j]|=uint32_t((h[i]>>j)&1)<<i;
 lookup.reserve(radius==4?700000:8400000);rows.reserve(radius==4?700000:8400000);
 for(unsigned i=0;i<=radius;i++)gen(0,i,0,0);
 std::cerr<<"patterns "<<rows.size()<<std::endl;
 unsigned count;std::cin>>count;
 for(unsigned i=0;i<count;i++){
  uint32_t target;unsigned wanted;std::cin>>target>>wanted;
  std::unordered_set<U> chosen;U hits=0;
  for(auto a:rows){auto it=lookup.find(a.sig^target);if(it==lookup.end())continue;U m=a.m^it->second;unsigned w=__builtin_popcountll(m);if(w==wanted){hits++;if(chosen.size()<256)chosen.insert(m);}}
  std::vector<U> v(chosen.begin(),chosen.end());std::sort(v.begin(),v.end());
  std::cout<<target<<" "<<wanted<<" "<<hits<<" "<<v.size();for(U m:v)std::cout<<" "<<m;std::cout<<std::endl;
 }
}
