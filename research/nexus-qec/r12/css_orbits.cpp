// R12 exact systematic CSS orbit-cover traversal. No claim of unique isomorphism classes.
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <tuple>
#include <vector>
using U=uint64_t; using V=uint16_t;
struct Bits {U a=0,b=0;void set(unsigned x){if(x<64)a|=1ull<<x;else b|=1ull<<(x-64);}bool has(unsigned x) const{return x<64?(a>>x)&1:(b>>(x-64))&1;}};
struct Candidate {U rank;int edges,degree,dx,dz;std::vector<V>x,z;};
int R,K,N,T,B,initialCuts; U nodes=0,completed=0,zRejected=0,prunedX=0,prunedZ=0,valid=0,good4=0,good5=0; 
std::array<V,6>A; std::vector<std::vector<std::pair<int,int>>> choices; std::map<std::tuple<int,int,int,int>,std::vector<Candidate>> best;
std::map<std::pair<int,int>,U> distances; std::map<std::pair<int,int>,U> geometry;
bool stopAtLimit=false; U leafLimit=0;
int pc(unsigned x){return std::popcount(x);}
std::vector<V> minbasis(const std::vector<V>& rows) {
 std::array<V,13> pivot{}; std::array<std::vector<V>,14> groups; std::vector<V>s{0},out;
 for(V v:rows){size_t m=s.size();for(size_t i=0;i<m;i++)s.push_back(s[i]^v);}
 for(size_t i=1;i<s.size();i++)groups[pc(s[i])].push_back(s[i]);
 for(int w=1;w<=N;++w){auto&g=groups[w];std::sort(g.begin(),g.end());for(V v:g){
 V u=v;while(u){int j=std::bit_width(unsigned(u))-1;if(!pivot[j]){pivot[j]=u;out.push_back(v);break;}u^=pivot[j];}if(int(out.size())==R)return out;}}
 throw std::runtime_error("rank");
}
int distance(const std::vector<int>& cols,int target) {
 // Minimum support to reach target in F2^(R+1). BFS may reuse a generator,
 // but no shortest nonzero path repeats one (two uses cancel).
 Bits singles;singles.set(0);for(int x:cols)singles.set(x);
 if(singles.has(target))return 1;
 Bits pair=singles;
 for(int x:cols)for(int y:cols)pair.set(x^y);
 if(pair.has(target))return 2;
 for(int x:cols)if(pair.has(target^x))return 3;
 for(int x=0;x<(1<<(R+1));x++)if(pair.has(x)&&pair.has(x^target))return 4;
 std::vector<int>d(1<<(R+1),-1),q{0};d[0]=0;
 for(size_t i=0;i<q.size();i++)for(int x:cols){int w=q[i]^x;if(d[w]<0){d[w]=d[q[i]]+1;if(w==target)return d[w];q.push_back(w);}}
 throw std::runtime_error("logical unreachable");
}
void keep(Candidate c) {
 // Keep up to four deterministic representatives per exact resource/distance bin.
 auto key=std::tuple(c.edges,c.degree,c.dx,c.dz);
 auto&v=best[key];auto it=std::lower_bound(v.begin(),v.end(),c.rank,[](auto&a,U r){return a.rank<r;});
 if(it==v.end()&&v.size()>=4)return;
 if(it!=v.end()&&it->rank==c.rank)return;
 v.insert(it,std::move(c));if(v.size()>4)v.pop_back();
}
void leaf() {
 completed++;
 if(leafLimit && completed>leafLimit){stopAtLimit=true;return;}
 std::vector<int>xc,zc;
 for(int i=0;i<R;i++){xc.push_back(A[i]);zc.push_back(1<<i);}
 for(int j=0;j<=R;j++){xc.push_back(1<<j);int v=((T>>j)&1)<<R;for(int i=0;i<R;i++)v|=((A[i]>>j)&1)<<i;zc.push_back(v);}
 // For Z, logical label is high bit. Equal syndrome/different label
 // (including zero) implies a weight<=2 nontrivial logical.
 Bits s; s.set(0);
 for(int u:zc){if(s.has(u^(1<<R))){zRejected++;return;}s.set(u);}
 valid++;
 int dx=distance(xc,T),dz=distance(zc,1<<R);
 if(dx<3||dz<3)throw std::runtime_error("screen disagreement");
 distances[{dx,dz}]++;if(std::min(dx,dz)>=4)good4++;if(std::min(dx,dz)>=5)good5++;
 std::vector<V>x,z;U rank=U(B)<<(R*(R+1));
 for(int i=0;i<R;i++){rank|=U(A[i])<<(i*(R+1));x.push_back((1<<i)|(A[i]<<R));}
 for(int i=0;i<R;i++){int row=(1<<i)|(((B>>i)&1)<<R);V first=0;for(int j=0;j<R;j++)first|=(pc(row&A[j])&1)<<j;z.push_back(first|(row<<R));}
 x=minbasis(x);z=minbasis(z);
 int e=0,degree=0;std::array<int,13>ds{};
 for(auto&rows:{x,z})for(V v:rows){e+=pc(v);degree=std::max(degree,pc(v));for(int i=0;i<N;i++)ds[i]+=(v>>i)&1;}
 degree=std::max(degree,*std::max_element(ds.begin(),ds.end()));
 geometry[{e,degree}]++;
 keep(Candidate{rank,e,degree,dx,dz,x,z});
}
bool possibleZ(int depth) {
 // Each t-labelled free column must have Hx syndrome weight>=2;
 // otherwise it equals the zero word or a left coordinate with label 0.
 int rem=R-depth;
 for(int j=0;j<=R;j++)if(T>>j&1){int w=0;for(int i=0;i<depth;i++)w+=(A[i]>>j)&1;if(w+rem<2)return false;}
 return true;
}
void dfs(int i,int low,int cuts,Bits forbidden) {
 if(stopAtLimit)return;
 nodes++;
 if(i==R){leaf();return;}
 for(auto [row,newcuts]:choices[cuts]){
  if(row<low)continue;
  if(forbidden.has(row)){prunedX++;continue;}
  A[i]=row;
  if(!possibleZ(i+1)){prunedZ++;continue;}
  Bits nxt=forbidden;nxt.set(row^T);
  dfs(i+1,row,newcuts,nxt);
  if(stopAtLimit)return;
 }
}
void array_out(std::vector<V>v){std::cout<<"[";for(size_t i=0;i<v.size();i++){if(i)std::cout<<",";std::cout<<v[i];}std::cout<<"]";}
int main(int argc,char**argv){
 if(argc<4||argc>5)return 2;R=std::atoi(argv[1]);K=std::atoi(argv[2]);int first=std::atoi(argv[3]);if(argc==5)leafLimit=std::stoull(argv[4]);if(R<3||R>6||K<2||K>R||first<0||first>=(1<<(R+1)))return 2;
 N=2*R+1;B=(1<<K)-1;T=B|(1<<R);initialCuts=K<R?1<<(K-1):0;choices.resize(1<<(R-1));
 for(int cut=0;cut<int(choices.size());cut++)for(int row=0;row<(1<<(R+1));row++){
  int ncut=cut;bool ok=true;
  for(int j=0;j<R-1;j++)if(!(cut>>j&1)){int a=row>>j&1,b=row>>(j+1)&1;if(!a&&b){ok=false;break;}if(a!=b)ncut|=1<<j;}
  if(ok)choices[cut].push_back({row,ncut});
 }
 Bits forbidden;forbidden.set(T);for(int j=0;j<=R;j++)forbidden.set(T^(1<<j));
 auto begin=std::chrono::steady_clock::now();bool legal=false;
 for(auto [row,cut]:choices[initialCuts])if(row==first&&!forbidden.has(row)){
  legal=true;A[0]=first;forbidden.set(first^T);
  if(possibleZ(1))dfs(1,first,cut,forbidden);
 }
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
 std::cout<<"{\"r\":"<<R<<",\"k\":"<<K<<",\"first\":"<<first<<",\"legal\":"<<(legal?"true":"false")<<",\"complete\":"<<(!stopAtLimit?"true":"false")<<",\"nodes\":"<<nodes<<",\"leaves\":"<<(completed-(stopAtLimit?1:0))<<",\"pruned_x_prefix\":"<<prunedX<<",\"pruned_z_prefix\":"<<prunedZ<<",\"z_rejected\":"<<zRejected<<",\"valid\":"<<valid<<",\"min_distance_4\":"<<good4<<",\"min_distance_5\":"<<good5<<",\"seconds\":"<<sec<<",\"distances\":[";
 bool comma=false;for(auto [k,v]:distances){if(comma)std::cout<<",";comma=true;std::cout<<"["<<k.first<<","<<k.second<<","<<v<<"]";}std::cout<<"],\"geometry\":[";comma=false;for(auto[k,v]:geometry){if(comma)std::cout<<",";comma=true;std::cout<<"["<<k.first<<","<<k.second<<","<<v<<"]";}
 std::cout<<"],\"candidates\":[";comma=false;for(auto&[key,cs]:best)for(auto&c:cs){if(comma)std::cout<<",";comma=true;std::cout<<"{\"n\":"<<N<<",\"rank\":"<<c.rank<<",\"edges\":"<<c.edges<<",\"degree\":"<<c.degree<<",\"dx\":"<<c.dx<<",\"dz\":"<<c.dz<<",\"sx\":";array_out(c.x);std::cout<<",\"sz\":";array_out(c.z);std::cout<<"}";}std::cout<<"]}\n";
}
