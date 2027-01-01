/* R5 exact gate-order geometry: local reordering along commuting corridors
   and commuting blocks. Gate identities and count never change; objective
   is measured wire dependency depth with critical-path slack tie-breaker. */
#include <array>
#include <vector>
#include <algorithm>
#include <random>
#include <cstdint>
#include <cmath>
#include <cassert>
#include <fstream>
#include <iostream>
#include <chrono>
#include <numeric>
using U=uint64_t;
struct G{int op,a,b,c,id;U ctl,tgt;};
using Seq=std::vector<G>;
struct Cost{int depth,sumlast,critical;};
std::mt19937_64 rng;
bool commute(const G&a,const G&b){return !(a.tgt&b.ctl)&&!(b.tgt&a.ctl);}
Cost eval(const Seq&s){int last[36]={};for(auto g:s){int d=1+std::max(last[g.a],last[g.b]);if(g.op)d=std::max(d,last[g.c]+1);last[g.a]=last[g.b]=d;if(g.op)last[g.c]=d;}int depth=*std::max_element(last,last+36);int total=std::accumulate(last,last+36,0);int crit=0;for(int z:last)crit+=z==depth;return {depth,total,crit};}
bool better(Cost a,Cost b){if(a.depth!=b.depth)return a.depth<b.depth;if(a.sumlast!=b.sumlast)return a.sumlast<b.sumlast;return a.critical<b.critical;}
int wire_lower(const Seq&s){int w[36]={};for(auto g:s){w[g.a]++;w[g.b]++;if(g.op)w[g.c]++;}return *std::max_element(w,w+36);}
bool move_one(Seq&s){int n=s.size(),i=rng()%n,l=i,r=i;int cap=1+rng()%80;
 while(l>0&&i-l<cap&&commute(s[i],s[l-1]))l--;
 while(r+1<n&&r-i<cap&&commute(s[i],s[r+1]))r++;
 if(l==r)return false;int j=l+rng()%(r-l+1);if(i==j)j=(j==r?l:r);
 if(i<j)std::rotate(s.begin()+i,s.begin()+i+1,s.begin()+j+1);
 else std::rotate(s.begin()+j,s.begin()+i,s.begin()+i+1);return true;}
bool block_move(Seq&s){
 int n=s.size(),i=rng()%n,k=2+rng()%6;if(i+k>=n)return false;int r=i+k;int cap=1+rng()%40;
 while(r<n&&r-i-k<cap){bool ok=true;for(int j=i;j<i+k;j++)if(!commute(s[j],s[r])){ok=false;break;}if(!ok)break;r++;}
 if(r==i+k)return false;int j=i+k+1+rng()%(r-i-k);std::rotate(s.begin()+i,s.begin()+i+k,s.begin()+j);return true;
}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);Seq base;int op,a,b,c;while(in>>op>>a>>b>>c){assert(a>=0&&a<36&&b>=0&&b<36&&a!=b);if(op)assert(c>=0&&c<36&&c!=a&&c!=b);base.push_back({op,a,b,c,int(base.size()),(1ULL<<a)|(op?(1ULL<<b):0),op?(1ULL<<c):(1ULL<<b)});}
 int trials=argc>3?atoi(argv[3]):300000;rng.seed(argc>4?std::stoull(argv[4]):202612312412ULL);
 Seq best=base,cur=base;Cost bestc=eval(best),cc=bestc;int orig=bestc.depth,attempts=0,accepted=0,changed=0,wins=0;
 auto start=std::chrono::steady_clock::now();for(int i=0;i<trials;i++){
  Seq next=(rng()%13==0)?best:cur;bool ok=false;int moves=1+(rng()%7==0)+(rng()%20==0);
  for(int j=0;j<moves;j++)ok|=(rng()%5==0)?block_move(next):move_one(next);attempts++;
  if(!ok)continue;changed++;Cost c=eval(next);
  if(better(c,bestc)){best=next;bestc=c;wins++;if(c.depth<orig){std::cout<<"trial "<<i<<" depth "<<c.depth<<" sumlast "<<c.sumlast<<"\n";orig=c.depth;}}
  double delta=c.depth-cc.depth+.0008*(c.sumlast-cc.sumlast)+.0001*(c.critical-cc.critical);
  double temp=.08+1.6*(1.-double(i%5000)/5000.);
  if(delta<=0||std::generate_canonical<double,53>(rng)<std::exp(-delta/temp)){cur=std::move(next);cc=c;accepted++;}
  if(i%5000==4999){cur=best;cc=bestc;}
 }
 // Independently certify the multiset and all noncommuting pair orders.
 std::vector<int>pos(base.size(),-1);for(int j=0;j<(int)best.size();j++){int i=best[j].id;assert(pos[i]<0);pos[i]=j;}
 long long checked=0;for(int i=0;i<(int)base.size();i++)for(int j=i+1;j<(int)base.size();j++)if(!commute(base[i],base[j])){assert(pos[i]<pos[j]);checked++;}
 std::ofstream out(argv[2]);for(auto g:best)out<<g.op<<" "<<g.a<<" "<<g.b<<" "<<g.c<<"\n";
 std::cout<<"initial_depth "<<eval(base).depth<<" final_depth "<<bestc.depth<<" wire_lower_bound "<<wire_lower(base)<<" trials "<<attempts<<" changed "<<changed<<" accepted "<<accepted<<" wins "<<wins<<" noncommuting_edges_checked "<<checked<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
