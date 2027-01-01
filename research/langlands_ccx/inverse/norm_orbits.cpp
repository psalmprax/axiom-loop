#include <array>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <vector>
using U=uint64_t;
struct B {
 U x[64]{},m[64]{}; int rank=0;
 std::pair<U,U> red(U a,U b=0) const {for(int k=63;k>=0;k--)if(x[k]&&(a>>k&1)){a^=x[k];b^=m[k];}return {a,b};}
 void add(U a,U b=0){auto [r,s]=red(a,b);if(r){int k=63-__builtin_clzll(r);x[k]=r;m[k]=s;rank++;}}
};
int main(int argc,char**argv){
 if(argc!=3)return 1; std::ifstream in(argv[1]);std::ofstream out(argv[2]);int count;in>>count;
 out<<"{\"orbit_results\":[";U total=0,totaltests=0;int hits=0;
 for(int ci=0;ci<count;ci++){
  int id,orbit;in>>std::dec>>id>>orbit;std::array<U,15> v{};std::array<U,2> norm{};for(auto &u:v)in>>std::hex>>u;for(auto &u:norm)in>>std::hex>>u;
  B base;for(auto u:v)base.add(u);if(base.rank!=15)return 2;
  U targets[]={base.red(norm[0]).first,base.red(norm[1]).first,base.red(norm[0]^norm[1]).first};
  if(!targets[0]||!targets[1]||!targets[2])return 3;
  std::array<U,1<<14> a{};for(int i=1;i<(1<<14);i++)a[i]=a[i&(i-1)]^v[1+__builtin_ctz(i)];
  int local=0;std::vector<std::array<U,3>> witness;
  for(int m=1;m<(1<<14);m++){
   B r;for(int j=1;j<15;j++)r.add(base.red(a[m]&v[j]).first,U(1)<<(j-1));
   for(int k=0;k<3;k++){auto [rr,b]=r.red(targets[k]);if(!rr){witness.push_back({U(k),U(m),b});local++;}}
  }
  total+=orbit*U((1<<14)-1);totaltests+=3*U((1<<14)-1);hits+=local;
  if(ci)out<<",";
  out<<"{\"orbit_id\":"<<id<<",\"orbit_size\":"<<orbit<<",\"first_factors\":"<<((1<<14)-1)<<",\"target_checks\":"<<(3*((1<<14)-1))<<",\"hits\":[";
  for(int j=0;j<(int)witness.size();j++){if(j)out<<",";out<<"["<<witness[j][0]<<","<<witness[j][1]<<","<<witness[j][2]<<"]";}
  out<<"]}";out.flush();std::cerr<<"orbit "<<id<<" size "<<orbit<<" hits "<<local<<"\n";
 }
 out<<"],\"actual_target_checks\":"<<totaltests<<",\"orbit_transport_first_factors\":"<<total<<",\"orbit_transport_target_checks\":"<<total*3<<",\"total_hits\":"<<hits<<"}\n";
}
