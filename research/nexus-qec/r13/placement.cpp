// Fast bounded integer QAP search with directed calibration-aware unary costs.
#include <cstdint>
#include <vector>
#include <random>
#include <cmath>
#include <algorithm>
#include <limits>
using I=int64_t;
extern "C" I place(int n,int m,int e,const int* edge,const I* cost,const I* unary,const int* start,int* out,int steps,uint64_t seed){
 std::vector<std::vector<std::pair<int,int>>> adj(n);for(int k=0;k<e;k++){int a=edge[k*3],b=edge[k*3+1],w=edge[k*3+2];adj[a].push_back({b,w});adj[b].push_back({a,w});}
 std::vector<int> p(start,start+n),rev(m,-1);
 auto score=[&](){I r=0;for(int i=0;i<n;i++)r+=unary[i*m+p[i]];for(int k=0;k<e;k++)r+=edge[3*k+2]*cost[p[edge[3*k]]*m+p[edge[3*k+1]]];return r;};
 for(int i=0;i<n;i++)rev[p[i]]=i;I v=score(),best=v;std::copy(p.begin(),p.end(),out);
 std::mt19937_64 rng(seed);
 for(int s=0;s<steps;s++){int i=rng()%n,b=rng()%m,a=p[i];if(a==b)continue;int j=rev[b];
 I delta=unary[i*m+b]-unary[i*m+a];
 for(auto [k,w]:adj[i])if(k!=j)delta+=w*(cost[b*m+p[k]]-cost[a*m+p[k]]);
 if(j>=0){delta+=unary[j*m+a]-unary[j*m+b];for(auto [k,w]:adj[j])if(k!=i)delta+=w*(cost[a*m+p[k]]-cost[b*m+p[k]]);}
 double t=std::max(1.,double(best)/std::max(1,e)*.45*std::pow(1.-double(s)/steps,2));
 if(delta<=0||std::generate_canonical<double,53>(rng)<std::exp(-double(delta)/t)){
  if(j>=0){p[j]=a;rev[a]=j;}else rev[a]=-1;p[i]=b;rev[b]=i;v+=delta;
  if(v<best){if(score()!=v)return -1;best=v;std::copy(p.begin(),p.end(),out);}
 }
 }
 return best;
}
