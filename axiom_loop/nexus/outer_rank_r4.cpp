/* R4 projective tensor rank walk over GF(4), degree-six outer multiplication.
   A normalized rank-one term stores three projective factors and scalar.
   All plus/flip/matrix-column-reduction identities are field-exact. */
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
using T=std::array<int,4>;using D=std::vector<T>;using Mat=std::array<int,36>;
std::mt19937_64 rng;
constexpr int L=0x55555555,H=0xAAAAAAAA;
int sc(int a,int c){if(!c)return 0;if(c==1)return a;int lo=a&L,hi=(a>>1)&L;int q=hi|((lo^hi)<<1);return c==2?q:q^a;}
uint64_t scl(uint64_t a,int c){if(!c)return 0;if(c==1)return a;auto lo=a&0x5555555555555555ULL,hi=(a>>1)&0x5555555555555555ULL;auto q=hi|((lo^hi)<<1);return c==2?q:q^a;}
int fm(int a,int b){return sc(a,b);}
int inv(int x){assert(x);return x==1?1:x^1;}
int coeff(int x,int i){return (x>>(2*i))&3;}
bool norm(T& t){
 if(!t[0]||!t[1]||!t[2]||!t[3])return false;
 for(int k=0;k<3;k++){
  int p=__builtin_ctz(unsigned(t[k]))/2,c=coeff(t[k],p);assert(c);
  t[k]=sc(t[k],inv(c));t[3]=fm(t[3],c);
 }
 return true;
}
void normalize(D&d){d.erase(std::remove_if(d.begin(),d.end(),[](T&t){return !norm(t);}),d.end());}
uint64_t hashd(D d){std::sort(d.begin(),d.end());uint64_t h=1469598103934665603ULL;for(auto t:d)for(int x:t){h^=x;h*=1099511628211ULL;}return h;}
Mat tensor(const D&d){Mat m={};for(auto t:d)for(int i=0;i<6;i++)for(int j=0;j<6;j++)m[i*6+j]^=sc(t[2],fm(fm(coeff(t[0],i),coeff(t[1],j)),t[3]));return m;}
bool reduce_group(D&d){
 for(int k=0;k<3;k++){
  int u=(k+1)%3,v=(k+2)%3;uint64_t groups[4096]={};
  for(unsigned i=0;i<d.size();i++)groups[d[i][k]]|=1ULL<<i;
  for(unsigned i=0;i<d.size();i++){
   uint64_t m=groups[d[i][k]];if(__builtin_popcountll(m)<2||__builtin_ctzll(m)!=i)continue;
   for(int orientation=0;orientation<2;orientation++){
    int a=orientation?u:v,b=orientation?v:u;int B[6]={};uint64_t tags[6]={};
    for(uint64_t left=m;left;left&=left-1){
     int q=__builtin_ctzll(left),x=d[q][a];uint64_t tag=1ULL<<(2*q);
     while(x){
      int p=(31-__builtin_clz(unsigned(x)))/2,c=coeff(x,p);
      if(!B[p]){B[p]=sc(x,inv(c));tags[p]=scl(tag,inv(c));break;}
      x^=sc(B[p],c);tag^=scl(tags[p],c);
     }
     if(!x){
      assert(((tag>>(2*q))&3)==1);tag^=1ULL<<(2*q);int w=sc(d[q][b],d[q][3]);assert(tag);
      for(int h=0;h<(int)d.size();h++){
       int c=(tag>>(2*h))&3;
       if(c){d[h][b]=sc(d[h][b],d[h][3])^sc(w,c);d[h][3]=1;}
      }
      d.erase(d.begin()+q);normalize(d);return true;
     }
    }
   }
  }
 }
 return false;
}
struct Pair{int k,i,j;};
std::vector<Pair> pairs(const D&d){std::vector<Pair>p;for(int k=0;k<3;k++){uint64_t masks[4096]={};for(int i=0;i<(int)d.size();i++){auto&m=masks[d[i][k]];for(uint64_t z=m;z;z&=z-1)p.push_back({k,__builtin_ctzll(z),i});m|=1ULL<<i;}}return p;}
void flip(D&d,Pair p,bool guided){
 int k=p.k,i=p.i,j=p.j,u=(k+1)%3,v=(k+2)%3;
 if(rng()&1)std::swap(i,j);if(rng()&1)std::swap(u,v);assert(d[i][k]==d[j][k]);
 T a=d[i],b=d[j];a[v]=sc(a[v],a[3]);a[3]=1;b[v]=sc(b[v],b[3]);b[3]=1;
 int c=1+rng()%3;
 if(guided){
  int best=-999,bestc=c;
  for(int q=1;q<=3;q++){T aa=a,bb=b;aa[u]^=sc(bb[u],q);bb[v]^=sc(aa[v],q);if(!norm(aa)||!norm(bb)){bestc=q;break;}int score=0;for(int z=0;z<(int)d.size();z++)if(z!=i&&z!=j){score+=int(d[z][u]==aa[u])*2+int(d[z][v]==bb[v])*2;}if(score>best){best=score;bestc=q;}}
  c=bestc;
 }
 a[u]^=sc(b[u],c);b[v]^=sc(a[v],c);d[i]=a;d[j]=b;normalize(d);
}
void plus(D&d,bool guided){
 int i=-1,j=-1,best=-999;unsigned n=d.size();int tries=guided?8:1;T a={},b={};std::array<int,3>p={0,1,2};
 for(int h=0;h<tries;h++){int x=rng()%n,y=rng()%n;if(x==y)y=(y+1)%n;T A=d[x],B=d[y];std::array<int,3>order={0,1,2};std::shuffle(order.begin(),order.end(),rng);
  int k=order[0],u=order[1],v=order[2];int t=1+rng()%3,s=1+rng()%3,r=1+rng()%3,w=1+rng()%3;
  A[k]=sc(A[k],t);A[u]=sc(A[u],s);A[v]=sc(A[v],fm(A[3],inv(fm(t,s))));A[3]=1;
  B[k]=sc(B[k],r);B[u]=sc(B[u],w);B[v]=sc(B[v],fm(B[3],inv(fm(r,w))));B[3]=1;
  int score=0;if(guided)for(int q=0;q<3;q++){int z=A[q]^B[q];if(!z){score-=2;continue;}int c=coeff(z,__builtin_ctz(unsigned(z))/2);z=sc(z,inv(c));for(unsigned h=0;h<n;h++)if(h!=(unsigned)x&&h!=(unsigned)y&&d[h][q]==z){score+=3;break;}}
  if(score>best||i<0){best=score;i=x;j=y;a=A;b=B;p=order;}
 }
 assert(i!=j);int k=p[0],u=p[1],v=p[2];T r=a,s=a,t=b;r[k]^=b[k];s[k]=b[k];s[u]^=b[u];t[v]^=a[v];
 d[i]=r;d[j]=s;d.push_back(t);normalize(d);
}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);D base;for(int a,b,c,w;in>>a>>b>>c>>w;)base.push_back({a,b,c,w});assert(base.size()==14);normalize(base);
 Mat expected=tensor(base);D best=base,d=base;int cap=argc>4?atoi(argv[4]):16;int iters=argc>3?atoi(argv[3]):2000000;bool guided=argc>6&&atoi(argv[6]);
 rng.seed(argc>5?std::stoull(argv[5]):202612311993ULL);
 std::vector<D>elite={base};std::unordered_set<uint64_t>hashes={hashd(base)};long long flips=0,pluses=0,reductions=0,checks=0,reset=0,rank14=0,lower=0,cap_refusals=0;std::array<long long,32>rankvisits={};int stale=0;
 auto start=std::chrono::steady_clock::now();
 for(int q=0;q<iters;q++){
  if(stale>1000||(q%10000==9999)){d=elite[rng()%elite.size()];stale=0;reset++;}
  auto ps=pairs(d);bool do_plus=ps.empty()||((int)d.size()<cap&&rng()%100<(d.size()<=14?30:8));
  if(do_plus){if((int)d.size()>=cap){d=elite[rng()%elite.size()];reset++;cap_refusals++;continue;}plus(d,guided&&rng()%4!=0);pluses++;}
  else{auto p=ps[rng()%ps.size()];flip(d,p,guided&&rng()%100<55);flips++;}
  while(reduce_group(d))reductions++;
  assert((int)d.size()<=cap);rankvisits[d.size()]++;
  if(d.size()<best.size()){
   assert(tensor(d)==expected);checks++;best=d;lower++;
   std::cout<<"NEW OUTER RANK "<<best.size()<<" step "<<q<<std::endl;
   std::ofstream out(argv[2]);for(auto t:best)out<<t[0]<<" "<<t[1]<<" "<<t[2]<<" "<<t[3]<<"\n";
  }
  if(d.size()<=14){auto h=hashd(d);if(hashes.insert(h).second){stale=0;if(elite.size()<128)elite.push_back(d);else if(rng()%5==0)elite[rng()%elite.size()]=d;}else stale++;}else stale++;
  if(q%4096==0){assert(tensor(d)==expected);checks++;}
 }
 assert(tensor(best)==expected);checks++;std::ofstream out(argv[2]);for(auto t:best)out<<t[0]<<" "<<t[1]<<" "<<t[2]<<" "<<t[3]<<"\n";
 std::cout<<"final rank "<<best.size()<<" attempted "<<iters<<" flips "<<flips<<" plus "<<pluses<<" reductions "<<reductions<<" tensor_checks "<<checks<<" resets "<<reset<<" cap_refusals "<<cap_refusals<<" low_rank_hashes "<<hashes.size()<<" rank_decreases "<<lower<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
 for(int i=0;i<32;i++)if(rankvisits[i])std::cout<<"visits "<<i<<" "<<rankvisits[i]<<"\n";
}
