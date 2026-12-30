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
int term[42][3],oldorder[42];std::mt19937_64 rng(3012320609);
int pc(int x){return __builtin_popcount(unsigned(x));}
M id(){M a;for(int i=0;i<12;i++)a[i]=1<<i;return a;}
void gate(M& m,GS&g,int src,int dst){assert(src!=dst);m[dst]^=m[src];g.emplace_back(src,dst);}
GS gaussian(M m,const std::array<int,12>&order){
 GS g;bool done[12]={};
 for(int k:order){if(!(m[k]>>k&1)){
   int p=-1;for(int i:order)if(i!=k&&!done[i]&&(m[i]>>k&1)){p=i;break;} assert(p>=0);
   gate(m,g,p,k);gate(m,g,k,p);gate(m,g,p,k);
  }
  for(int j=0;j<12;j++)if(j!=k&&m[j]>>k&1)gate(m,g,k,j);
  done[k]=true;
 }
 assert(m==id());return g;
}
GS restore(M m,int trials){
 std::array<int,12> o;for(int i=0;i<12;i++)o[i]=i;
 GS best=gaussian(m,o);
 for(int t=0;t<trials;t++){std::shuffle(o.begin(),o.end(),rng);GS z=gaussian(m,o);if(z.size()<best.size())best=z;}
 // Greedy reducing row support then Gaussian; always exact because each step CNOT.
 M n=m;GS pre;
 for(int z=0;z<80;z++){
  int a=-1,b=-1,bestdelta=0;
  for(int i=0;i<12;i++)for(int j=0;j<12;j++)if(i!=j){int d=pc(n[j]^(1<<j))-pc(n[j]^n[i]^(1<<j));if(d>bestdelta){bestdelta=d;a=i;b=j;}}
  if(a<0)break;gate(n,pre,a,b);
 }
 GS tail=gaussian(n,o);if(pre.size()+tail.size()<best.size()){pre.insert(pre.end(),tail.begin(),tail.end());best=pre;}
 return best;
}
struct Plan{int total=99999;std::array<int,42> order;std::array<std::array<int,42>,3> pivot;std::array<GS,3> end;int active=0,cleanup=0;};
Plan trial(int trial,const Plan&old){
 int co[3][42];M rows[3]={id(),id(),id()};bool used[42]={};for(int k=0;k<3;k++)for(int j=0;j<42;j++)co[k][j]=term[j][k];
 Plan P;P.total=0;int mode=trial%8;
 double ordNoise=(trial%7)*.7,piNoise=((trial/7)%9)*1.5,pen=((trial/63)%6)*.5;
 auto noise=[&](double n){return std::generate_canonical<double,53>(rng)*n;};
 for(int t=0;t<42;t++){
  int j=-1;double bv=1e9;
  if(mode==0)j=oldorder[t];
  else if(mode==1&&old.total<99999)j=old.order[t];
  else {for(int i=0;i<42;i++)if(!used[i]){double z=pc(co[0][i])+pc(co[1][i])+pc(co[2][i])+noise(ordNoise);if(z<bv){bv=z;j=i;}}}
  assert(j>=0&&!used[j]);used[j]=true;P.order[t]=j;
  for(int k=0;k<3;k++){
   int c=co[k][j],p=-1;assert(c);double best=1e9;
   for(int a=0;a<12;a++)if(c>>a&1){
    int d=c^(1<<a),score=0;
    for(int q=0;q<42;q++)if(!used[q]&&(co[k][q]>>a&1))score+=pc(co[k][q]^d)-pc(co[k][q]);
    double z=score+pen*(pc(term[j][k]^(1<<a))-pc(rows[k][a]^(1<<a)))+noise(piNoise);
    if(z<best){best=z;p=a;}
   }
   P.pivot[k][t]=p;P.active+=pc(c)-1;rows[k][p]=term[j][k];int d=c^(1<<p);
   for(int q=0;q<42;q++)if(co[k][q]>>p&1)co[k][q]^=d;
   assert(co[k][j]==(1<<p));
  }
 }
 for(int k=0;k<3;k++){P.end[k]=restore(rows[k],6);P.cleanup+=P.end[k].size();}
 P.total=P.active+P.cleanup;return P;
}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);for(int i=0;i<42;i++)for(int k=0;k<3;k++)in>>term[i][k];for(int&i:oldorder)in>>i;
 Plan best;
 auto start=std::chrono::steady_clock::now();
 int trials=argc>3?atoi(argv[3]):30000;
 for(int i=0;i<trials;i++){Plan p=trial(i,best);if(p.total<best.total){best=p;std::cout<<"trial "<<i<<" best "<<best.total<<" active "<<best.active<<" cleanup "<<best.cleanup<<std::endl;}}
 std::ofstream out(argv[2]);out<<best.total<<" "<<best.active<<" "<<best.cleanup<<" "<<trials<<"\n";for(int i:best.order)out<<i<<" ";out<<"\n";
 for(auto&ax:best.pivot){for(int i:ax)out<<i<<" ";out<<"\n";}
 for(auto&g:best.end){out<<g.size();for(auto p:g)out<<" "<<p.first<<" "<<p.second;out<<"\n";}
 std::cout<<"final "<<best.total<<" trials "<<trials<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
