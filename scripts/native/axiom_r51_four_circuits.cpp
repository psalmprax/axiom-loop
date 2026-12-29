// Enumerate exact four-element dependencies in the 36-bit quotient of the
// symmetric GF4096 field tensor. Pair records pack 36+12+12 bits exactly.
#include <algorithm>
#include <iostream>
#include <vector>
#include <array>
#include <cstdint>
using U=uint64_t;
int main(){std::vector<U> v;U x;while(std::cin>>x)v.push_back(x);int n=v.size();if(n>4096)return 1;std::vector<U> pairs;pairs.reserve(U(n)*(n-1)/2);for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){U k=v[i]^v[j];if(k>>36)return 2;pairs.push_back((k<<24)|(U(i)<<12)|j);}std::sort(pairs.begin(),pairs.end());U count=0;for(size_t a=0;a<pairs.size();){size_t b=a+1;while(b<pairs.size()&&(pairs[a]>>24)==(pairs[b]>>24))b++;for(size_t i=a;i<b;i++)for(size_t j=i+1;j<b;j++){std::array<int,4> ids={int(pairs[i]>>12&4095),int(pairs[i]&4095),int(pairs[j]>>12&4095),int(pairs[j]&4095)};if(ids[0]==ids[2]||ids[0]==ids[3]||ids[1]==ids[2]||ids[1]==ids[3])continue;if(ids[0]>ids[2]||ids[1]>ids[2])continue; // first pairing is two smallest indices; emit once
 if(v[ids[0]]^v[ids[1]]^v[ids[2]]^v[ids[3]])return 3;std::cout<<ids[0]<<' '<<ids[1]<<' '<<ids[2]<<' '<<ids[3]<<'\n';count++;}a=b;}std::cerr<<"pair_records "<<pairs.size()<<" four_circuits "<<count<<"\n";}
