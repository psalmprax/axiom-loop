/* AXIOM-NEXUS R4 exact elementary tensor plus/flip/reduction walk over GF(2).
   Explores outside the fixed rank-one pair span. No global optimum claimed. */
#include <array>
#include <vector>
#include <algorithm>
#include <random>
#include <cstdint>
#include <cassert>
#include <fstream>
#include <iostream>
#include <chrono>
#include <unordered_set>
using T=std::array<int,3>; using D=std::vector<T>; using Mat=std::array<int,144>;
std::mt19937_64 rng;
uint64_t hashd(D d){std::sort(d.begin(),d.end());uint64_t h=1469598103934665603ULL;for(auto t:d)for(int x:t){h^=x;h*=1099511628211ULL;}return h;}
Mat tensor(const D&d){Mat m={};for(auto t:d)for(int i=0;i<12;i++)if(t[0]>>i&1)for(int j=0;j<12;j++)if(t[1]>>j&1)m[i*12+j]^=t[2];return m;}
bool nonzero(T t){return t[0]&&t[1]&&t[2];}
void normalize(D&d){d.erase(std::remove_if(d.begin(),d.end(),[](T t){return !nonzero(t);}),d.end());}
// One exact matrix-rank reduction within a group sharing one factor.
// If a column is dependent, express it by the independent group columns,
// absorb its partner rows into their partners and remove the column.
bool reduce_group(D&d){
 for(int k=0;k<3;k++){
  int u=(k+1)%3,v=(k+2)%3;
  // n <= 45; groups are represented directly with bit masks.
  uint64_t groups[4096]={};
  for(unsigned i=0;i<d.size();i++)groups[d[i][k]]|=1ULL<<i;
  for(unsigned i=0;i<d.size();i++){
   uint64_t m=groups[d[i][k]];
   if(__builtin_popcountll(m)<2||__builtin_ctzll(m)!=i)continue;
   for(int orientation=0;orientation<2;orientation++){
    int a=orientation?u:v,b=orientation?v:u;int B[12]={};uint64_t tags[12]={};
    for(uint64_t left=m;left;left&=left-1){
     int q=__builtin_ctzll(left),x=d[q][a];uint64_t tag=1ULL<<q;
     while(x){int p=31-__builtin_clz(unsigned(x));if(!B[p]){B[p]=x;tags[p]=tag;break;}x^=B[p];tag^=tags[p];}
     if(!x){
      tag^=1ULL<<q;int w=d[q][b];assert(tag);
      for(;tag;tag&=tag-1){int h=__builtin_ctzll(tag);d[h][b]^=w;}
      d.erase(d.begin()+q);normalize(d);return true;
     }
    }
   }
  }
 }
 return false;
}
struct Pair{int k,i,j;};
std::vector<Pair> pairs(const D&d){
 std::vector<Pair>p; // group masks rebuilt by 3*n touched inserts, no O(n^2) search.
 for(int k=0;k<3;k++){
  uint64_t masks[4096]={};
  for(int i=0;i<(int)d.size();i++){
   auto&m=masks[d[i][k]];for(uint64_t z=m;z;z&=z-1)p.push_back({k,__builtin_ctzll(z),i});m|=1ULL<<i;
  }
 }
 return p;
}
void flip(D&d,Pair p,bool guided){
 int i=p.i,j=p.j,k=p.k,u=(k+1)%3,v=(k+2)%3;
 if(guided){
  int bi=i,bj=j,bu=u,bv=v,best=-999;
  for(int orient=0;orient<4;orient++){
   int a=i,b=j,c=u,e=v;if(orient&1)std::swap(a,b);if(orient&2)std::swap(c,e);
   int f=d[a][c]^d[b][c],w=d[b][e]^d[a][e],score=0;
   for(int z=0;z<(int)d.size();z++)if(z!=a&&z!=b){score+=int(d[z][c]==f)*2+int(d[z][e]==w)*2;}
   score-=__builtin_popcount(unsigned(f))+__builtin_popcount(unsigned(w));
   score+=__builtin_popcount(unsigned(d[a][c]))+__builtin_popcount(unsigned(d[b][e]));
   if(score>best){best=score;bi=a;bj=b;bu=c;bv=e;}
  }
  i=bi;j=bj;u=bu;v=bv;
 }else{if(rng()&1)std::swap(i,j);if(rng()&1)std::swap(u,v);}
 assert(d[i][k]==d[j][k]);d[i][u]^=d[j][u];d[j][v]^=d[i][v];normalize(d);
}
int weight(const D&d){int w=0;for(auto t:d)for(int x:t)w+=__builtin_popcount(unsigned(x));return w;}
void plus(D&d){
 int i=-1,j=-1,best=-1;unsigned n=d.size();bool targeted=rng()%4!=0;
 // Prefer sums already present in untouched factors, which connect local
 // plus triples to the rest of the decomposition. Some moves are unbiased.
 int tries=targeted?12:1;
 for(int h=0;h<tries;h++){int x=rng()%n,y=rng()%n;if(x==y)y=(y+1)%n;int score=0;
  if(targeted)for(int k=0;k<3;k++){int s=d[x][k]^d[y][k];if(!s){score-=2;continue;}for(unsigned z=0;z<n;z++)if(z!=(unsigned)x&&z!=(unsigned)y&&d[z][k]==s){score+=3;break;}}
  if(score>best||i<0){best=score;i=x;j=y;}
 }
 assert(i!=j);std::array<int,3>p={0,1,2};std::shuffle(p.begin(),p.end(),rng);int k=p[0],u=p[1],v=p[2];
 T a=d[i],b=d[j],r=a,s=a,t=b;r[k]^=b[k];s[k]=b[k];s[u]^=b[u];t[v]^=a[v];
 d[i]=r;d[j]=s;d.push_back(t);normalize(d);
}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);D base;for(int a,b,c;in>>a>>b>>c;)base.push_back({a,b,c});assert(base.size()==42);
 Mat expected=tensor(base);D best=base,d=base;int bestweight=weight(base),initialweight=bestweight;long long proxy_improvements=0;int cap=argc>4?atoi(argv[4]):44;int iters=argc>3?atoi(argv[3]):250000;
 rng.seed(argc>5?std::stoull(argv[5]):202612311801ULL);bool guided=argc>6&&atoi(argv[6]);
 std::vector<D>elite={base};std::unordered_set<uint64_t>hashes={hashd(base)};long long flips=0,pluses=0,reductions=0,checks=0,reset=0,rank42=0,lower=0,at43=0,at44=0,cap_refusals=0;int stale=0;
 auto start=std::chrono::steady_clock::now();
 for(int q=0;q<iters;q++){
  if(stale>2500||(q%20000==19999)){d=elite[rng()%elite.size()];stale=0;reset++;}
  auto ps=pairs(d);bool do_plus=ps.empty()||((int)d.size()<cap&&rng()%100<(d.size()<=42?25:5));
  if(do_plus){if((int)d.size()>=cap){d=elite[rng()%elite.size()];reset++;cap_refusals++;continue;}plus(d);pluses++;}
  else{auto p=ps[rng()%ps.size()];flip(d,p,guided&&rng()%100<55);flips++;}
  while(reduce_group(d))reductions++;
  assert((int)d.size()<=cap);
  if(d.size()==42)rank42++;if(d.size()==43)at43++;if(d.size()==44)at44++;
  if(d.size()<best.size()||(d.size()==best.size()&&weight(d)<bestweight)){
   assert(tensor(d)==expected);checks++;bool rankwin=d.size()<best.size();best=d;bestweight=weight(d);if(rankwin)lower++;else proxy_improvements++;
   if(!rankwin){std::cout<<"NEW PROXY WEIGHT "<<bestweight<<" rank "<<best.size()<<" step "<<q<<std::endl;}
   else
   std::cout<<"NEW RANK "<<best.size()<<" step "<<q<<std::endl;
   std::ofstream out(argv[2]);for(auto t:best)out<<t[0]<<" "<<t[1]<<" "<<t[2]<<"\n";
   // Continue to see whether further improvements exist.
  }
  if(d.size()<=42){
   auto h=hashd(d);
   if(hashes.insert(h).second){stale=0; if(elite.size()<128)elite.push_back(d);else if(rng()%5==0)elite[rng()%elite.size()]=d;}
   else stale++;
  }else stale++;
  if(q%4096==0){assert(tensor(d)==expected);checks++;}
 }
 assert(tensor(best)==expected);checks++;
 std::ofstream out(argv[2]);for(auto t:best)out<<t[0]<<" "<<t[1]<<" "<<t[2]<<"\n";
 std::cout<<"final rank "<<best.size()<<" attempted "<<iters<<" flips "<<flips<<" plus "<<pluses<<" reductions "<<reductions<<" tensor_checks "<<checks<<" resets "<<reset<<" cap_refusals "<<cap_refusals<<" rank42_visits "<<rank42<<" rank43_visits "<<at43<<" rank44_visits "<<at44<<" distinct_rank42_hashes "<<hashes.size()<<" rank_decreases "<<lower<<" initial_weight "<<initialweight<<" best_weight "<<bestweight<<" proxy_improvements "<<proxy_improvements<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
