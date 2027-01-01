// R2 local mutation search on literal existing rank-one terms; no change to field semantics.
#include <array>
#include <vector>
#include <algorithm>
#include <random>
#include <cmath>
#include <cassert>
#include <fstream>
#include <iostream>
#include <chrono>
using M=std::array<int,12>;using G=std::pair<int,int>;using GS=std::vector<G>;
int term[42][3];std::mt19937_64 rng(202612311109);
int pc(int x){return __builtin_popcount(unsigned(x));}
M id(){M a;for(int i=0;i<12;i++)a[i]=1<<i;return a;}
void gate(M& m,GS&g,int src,int dst){assert(src!=dst);m[dst]^=m[src];g.emplace_back(src,dst);}
GS gaussian(M m,const std::array<int,12>&order){GS g;bool done[12]={};for(int k:order){if(!(m[k]>>k&1)){int p=-1;for(int i:order)if(i!=k&&!done[i]&&(m[i]>>k&1)){p=i;break;}assert(p>=0);gate(m,g,p,k);gate(m,g,k,p);gate(m,g,p,k);}for(int j=0;j<12;j++)if(j!=k&&m[j]>>k&1)gate(m,g,k,j);done[k]=true;}assert(m==id());return g;}
GS restore(M m,int trials){std::array<int,12>o;for(int i=0;i<12;i++)o[i]=i;GS best=gaussian(m,o);std::reverse(o.begin(),o.end());GS z=gaussian(m,o);if(z.size()<best.size())best=z;for(int t=0;t<trials;t++){std::shuffle(o.begin(),o.end(),rng);GS z=gaussian(m,o);if(z.size()<best.size())best=z;}
 M n=m;GS pre;for(int z=0;z<80;z++){int a=-1,b=-1,bestdelta=0;for(int i=0;i<12;i++)for(int j=0;j<12;j++)if(i!=j){int d=pc(n[j]^(1<<j))-pc(n[j]^n[i]^(1<<j));if(d>bestdelta){bestdelta=d;a=i;b=j;}}if(a<0)break;gate(n,pre,a,b);}GS tail=gaussian(n,o);if(pre.size()+tail.size()<best.size()){pre.insert(pre.end(),tail.begin(),tail.end());best=pre;}return best;}
int fm(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&4096)a^=0x1053;}return z;}
GS charts[12];void init_charts(){std::array<int,12>o;for(int i=0;i<12;i++)o[i]=i;for(int k=0;k<12;k++){M rows={};for(int i=0;i<12;i++){int v=1<<i;for(int j=0;j<k;j++)v=fm(v,v);for(int j=0;j<12;j++)if(v>>j&1)rows[j]|=1<<i;}charts[k]=gaussian(rows,o);std::reverse(charts[k].begin(),charts[k].end());}}
struct Plan{int total=99999,active=0,cleanup=0,depth=99999;std::array<int,3> chart={0,0,0};std::array<int,42> order;std::array<std::array<int,42>,3> pivot;std::array<GS,3> end;}; // pivot indexed by term ID
bool better(const Plan&a,const Plan&b){return a.total<b.total||(a.total==b.total&&a.depth<b.depth);}
void operation(int last[36],int a,int b,int c=-1){int d=1+std::max(last[a],last[b]);if(c>=0)d=std::max(d,last[c]+1);last[a]=last[b]=d;if(c>=0)last[c]=d;}
void eval(Plan& P){int co[3][42];M rows[3]={id(),id(),id()};bool used[42]={};for(int k=0;k<3;k++)for(int j=0;j<42;j++)co[k][j]=term[j][k];P.active=P.cleanup=0;int last[36]={};
 for(int k=0;k<3;k++)for(auto g:charts[P.chart[k]]){rows[k][g.second]^=rows[k][g.first];for(int j=0;j<42;j++)if(co[k][j]>>g.second&1)co[k][j]^=1<<g.first;P.active++;operation(last,k*12+g.first,k*12+g.second);}
 for(int t=0;t<42;t++){int j=P.order[t];assert(!used[j]);used[j]=true;int activep[3];
  for(int k=0;k<3;k++){int c=co[k][j];assert(c);int p=P.pivot[k][j];if(p<0||p>=12||!(c>>p&1)){int best=99999;for(int a=0;a<12;a++)if(c>>a&1){int d=c^(1<<a),score=0;for(int q=0;q<42;q++)if(!used[q]&&(co[k][q]>>a&1))score+=pc(co[k][q]^d)-pc(co[k][q]);score+=pc(term[j][k]^(1<<a))-pc(rows[k][a]^(1<<a));if(score<best){best=score;p=a;}}}
   assert(c>>p&1);P.pivot[k][j]=p;activep[k]=k*12+p;P.active+=pc(c)-1;rows[k][p]=term[j][k];int d=c^(1<<p);
   for(int a=0;a<12;a++)if(d>>a&1)operation(last,k*12+a,k*12+p);
   for(int q=0;q<42;q++)if(co[k][q]>>p&1)co[k][q]^=d;assert(co[k][j]==(1<<p));}
  operation(last,activep[0],activep[1],activep[2]);}
 for(int k=0;k<3;k++){P.end[k]=restore(rows[k],4);P.cleanup+=P.end[k].size();for(auto g:P.end[k])operation(last,k*12+g.first,k*12+g.second);}
 P.total=P.active+P.cleanup;P.depth=*std::max_element(last,last+36);}
void mutate(Plan&P){int kind=rng()%9,i=rng()%42,j=rng()%42;if(kind>=7){P.chart[rng()%3]=rng()%12;return;}if(kind==0||kind==1){j=std::min(41,std::max(0,i+int(rng()%9)-4));std::swap(P.order[i],P.order[j]);}else if(kind==2){int a=P.order[i];if(i<j)std::move(P.order.begin()+i+1,P.order.begin()+j+1,P.order.begin()+i);else if(i>j)std::move_backward(P.order.begin()+j,P.order.begin()+i,P.order.begin()+i+1);P.order[j]=a;}else if(kind==3){if(i>j)std::swap(i,j);if(j-i>8)j=i+8;std::reverse(P.order.begin()+i,P.order.begin()+j+1);}else{int k=rng()%3;P.pivot[k][P.order[i]]=rng()%12;if(kind==6)P.pivot[rng()%3][P.order[j]]=-1;}}
int main(int argc,char**argv){init_charts();std::ifstream in(argv[1]);for(int i=0;i<42;i++)for(int k=0;k<3;k++)in>>term[i][k];std::ifstream seed(argv[2]);Plan best;int a,b,c,tr;seed>>a>>b>>c>>tr;for(int&i:best.order)seed>>i;for(int k=0;k<3;k++)for(int t=0;t<42;t++){int p;seed>>p;best.pivot[k][best.order[t]]=p;}eval(best);Plan current=best;int original=best.total;int trials=argc>4?atoi(argv[4]):20000;auto start=std::chrono::steady_clock::now();std::cout<<"seed "<<best.total<<" depth "<<best.depth<<"\n";
 int nonzero=0,best_nonzero=99999;for(int i=0;i<trials;i++){Plan p=(rng()%5==0)?best:current;int n=1+(rng()%5==0)+(rng()%10==0);for(int j=0;j<n;j++)mutate(p);eval(p);if(p.chart[0]||p.chart[1]||p.chart[2]){nonzero++;best_nonzero=std::min(best_nonzero,p.total);}if(better(p,best)){best=p;std::cout<<"trial "<<i<<" best "<<best.total<<" depth "<<best.depth<<"\n";}double temp=.3+2.7*(1.-double(i%2000)/2000.);double delta=p.total-current.total+.015*(p.depth-current.depth);if(delta<=0||std::generate_canonical<double,53>(rng)<std::exp(-delta/temp))current=p;if(i%2000==1999)current=best;}
 std::ofstream out(argv[3]);out<<best.total<<" "<<best.active<<" "<<best.cleanup<<" "<<trials<<"\n";for(int i:best.order)out<<i<<" ";out<<"\n";for(int k=0;k<3;k++){for(int i:best.order)out<<best.pivot[k][i]<<" ";out<<"\n";}for(auto&g:best.end){out<<g.size();for(auto p:g)out<<" "<<p.first<<" "<<p.second;out<<"\n";}
 out<<best.chart[0]<<" "<<best.chart[1]<<" "<<best.chart[2]<<"\n";for(int k=0;k<3;k++){auto&g=charts[best.chart[k]];out<<g.size();for(auto p:g)out<<" "<<p.first<<" "<<p.second;out<<"\n";}
 std::cout<<"nonidentity_attempts "<<nonzero<<" best_nonidentity "<<best_nonzero<<"\n";std::cout<<"charts "<<best.chart[0]<<" "<<best.chart[1]<<" "<<best.chart[2]<<"\n";std::cout<<"final "<<best.total<<" depth "<<best.depth<<" trials "<<trials<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;}
