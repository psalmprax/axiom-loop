/* AXIOM-NEXUS R3, parity-frame continuation.
   36 wires, 42 fixed rank-one products. Terminal frame factorization uses
   pivot injection (one row addition, not a three-gate swap), row/column
   two-sided factorization and deterministic scoring. */
#include <array>
#include <vector>
#include <algorithm>
#include <random>
#include <cmath>
#include <cassert>
#include <fstream>
#include <iostream>
#include <chrono>
#include <numeric>
using M=std::array<int,12>;using G=std::pair<int,int>;using GS=std::vector<G>;
int term[42][3]; std::mt19937_64 rng;
int pc(int x){return __builtin_popcount(unsigned(x));}
M id(){M a;for(int i=0;i<12;i++)a[i]=1<<i;return a;}
M transpose(const M&a){M b={};for(int i=0;i<12;i++)for(int j=0;j<12;j++)if(a[i]>>j&1)b[j]|=1<<i;return b;}
void gate(M& m,GS&g,int src,int dst){assert(src!=dst);m[dst]^=m[src];g.emplace_back(src,dst);}
int density(const M&m){int d=0;for(int j=0;j<12;j++)d+=pc(m[j]^(1<<j));return d;}
GS gaussian(M m,const std::array<int,12>&order,bool injection=true){GS g;bool done[12]={};for(int k:order){if(!(m[k]>>k&1)){int p=-1;for(int i:order)if(i!=k&&!done[i]&&(m[i]>>k&1)){p=i;break;}assert(p>=0);gate(m,g,p,k);if(!injection){gate(m,g,k,p);gate(m,g,p,k);}}for(int j=0;j<12;j++)if(j!=k&&m[j]>>k&1)gate(m,g,k,j);done[k]=true;}assert(m==id());return g;}
// Dynamic pivot order. Exact residual score only; no randomness in scoring.
GS dynamic(M m,bool mincost){GS g;bool done[12]={};for(int s=0;s<12;s++){
 int best=-1,bs=99999,bp=-1; M tm;GS tg;
 for(int k=0;k<12;k++)if(!done[k]){
  int p=-1; if(!(m[k]>>k&1)){int pd=999;for(int i=0;i<12;i++)if(i!=k&&!done[i]&&(m[i]>>k&1)){
   int q=pc(m[i]^m[k]^(1<<k));if(q<pd){pd=q;p=i;}
  }assert(p>=0);}
  M n=m;GS ng;if(p>=0)gate(n,ng,p,k);for(int j=0;j<12;j++)if(j!=k&&(n[j]>>k&1))gate(n,ng,k,j);
  int score=mincost?int(ng.size())*8+density(n):int(ng.size())+density(n);
  if(score<bs){bs=score;best=k;tm=n;tg=ng;}
 }
 assert(best>=0);m=tm;g.insert(g.end(),tg.begin(),tg.end());done[best]=true;
 }assert(m==id());return g;
}
// Two-sided greedy descent L A R -> residual; a column addition src->dst
// corresponds to row addition dst->src in the reverse chronological order.
GS twoway(M m,bool both,int scheme){
 GS left,right;int old=density(m);for(int s=0;s<100;s++){
  int val=0,bs=-1,bd=-1,bt=0;
  auto one=[&](const M& n,int tr){for(int i=0;i<12;i++)for(int j=0;j<12;j++)if(i!=j){int d=pc(n[j]^(1<<j))-pc(n[j]^n[i]^(1<<j));if(d>val){val=d;bs=i;bd=j;bt=tr;}}};
  one(m,0);if(both)one(transpose(m),1);if(val<=0)break;
  if(bt){for(int i=0;i<12;i++)if(m[i]>>bs&1)m[i]^=1<<bd;right.emplace_back(bd,bs);}
  else gate(m,left,bs,bd);
  assert(density(m)==old-val);old-=val;
 }
 std::array<int,12> o;std::iota(o.begin(),o.end(),0);if(scheme==1)std::reverse(o.begin(),o.end());
 GS tail=gaussian(m,o);left.insert(left.end(),tail.begin(),tail.end());left.insert(left.end(),right.rbegin(),right.rend());return left;
}
GS restore(M m,int variant){
 std::array<int,12>o;std::iota(o.begin(),o.end(),0);GS best=gaussian(m,o);auto tryg=[&](GS z){if(z.size()<best.size())best=std::move(z);};
 std::reverse(o.begin(),o.end());tryg(gaussian(m,o));
 // transpose elimination is equivalent to column elimination reversed.
 std::iota(o.begin(),o.end(),0);GS t=gaussian(transpose(m),o);std::reverse(t.begin(),t.end());for(auto&g:t)std::swap(g.first,g.second);tryg(t);
 std::reverse(o.begin(),o.end());t=gaussian(transpose(m),o);std::reverse(t.begin(),t.end());for(auto&g:t)std::swap(g.first,g.second);tryg(t);
 if(variant>0){tryg(twoway(m,false,0));tryg(twoway(m,true,0));tryg(twoway(m,true,1));}
 if(variant>1){tryg(dynamic(m,false));tryg(dynamic(m,true));t=dynamic(transpose(m),false);std::reverse(t.begin(),t.end());for(auto&g:t)std::swap(g.first,g.second);tryg(t);}
 M chk=m;for(auto [a,b]:best)chk[b]^=chk[a];assert(chk==id());return best;
}
struct Plan{int total=99999,active=0,cleanup=0,depth=99999;std::array<int,42> order;std::array<std::array<int,42>,3> pivot;std::array<std::array<int,42>,3> style={};std::array<GS,3> end;std::array<std::array<GS,42>,3> walk;};
bool better(const Plan&a,const Plan&b){return a.total<b.total||(a.total==b.total&&a.depth<b.depth);}
void operation(int last[36],int a,int b,int c=-1){int d=1+std::max(last[a],last[b]);if(c>=0)d=std::max(d,last[c]+1);last[a]=last[b]=d;if(c>=0)last[c]=d;}
void eval(Plan& P,int variant=0){int co[3][42];M rows[3]={id(),id(),id()};bool used[42]={};for(int k=0;k<3;k++)for(int j=0;j<42;j++)co[k][j]=term[j][k];P.active=P.cleanup=0;int last[36]={};
 for(int t=0;t<42;t++){int j=P.order[t];assert(!used[j]);used[j]=true;int activep[3];
  for(int k=0;k<3;k++){int c=co[k][j];assert(c);int p=P.pivot[k][j];if(p<0||p>=12||!(c>>p&1)){int best=99999;for(int a=0;a<12;a++)if(c>>a&1){int d=c^(1<<a),score=0;for(int q=0;q<42;q++)if(!used[q]&&(co[k][q]>>a&1))score+=pc(co[k][q]^d)-pc(co[k][q]);score+=pc(term[j][k]^(1<<a))-pc(rows[k][a]^(1<<a));if(score<best){best=score;p=a;}}}
   assert(c>>p&1);P.pivot[k][j]=p;activep[k]=k*12+p;P.active+=pc(c)-1;
   auto&w=P.walk[k][j];w.clear();int remain=c;
   auto apply=[&](int a,int b){assert(a!=b&&(remain>>a&1)&&(remain>>b&1)&&a!=p);w.emplace_back(a,b);rows[k][b]^=rows[k][a];for(int q=0;q<42;q++)if(co[k][q]>>b&1)co[k][q]^=1<<a;remain^=1<<a;operation(last,k*12+a,k*12+b);};
   int style=P.style[k][j];
   while(pc(remain)>1){
    int a=-1,b=-1;
    if(style==0){b=p;for(int u=0;u<12;u++)if(u!=p&&(remain>>u&1)){a=u;break;}}
    else if(style==1||style==2){ // right/left balanced by wire availability; root forced as final dest.
     int best=99999;for(int u=0;u<12;u++)if(u!=p&&(remain>>u&1))for(int v=0;v<12;v++)if(v!=u&&(remain>>v&1)){
      int scr=std::max(last[k*12+u],last[k*12+v])*4+(v==p?2:0)+(style==2?(v>u):0);
      if(scr<best){best=scr;a=u;b=v;}
     }
    }else if(style==3||style==4){ // optimize parity-coordinate population over remaining terms
     int best=99999;
     for(int u=0;u<12;u++)if(u!=p&&(remain>>u&1))for(int v=0;v<12;v++)if(v!=u&&(remain>>v&1)){
      int scr=0;for(int q=0;q<42;q++)if(!used[q]&&(co[k][q]>>v&1))scr+=(co[k][q]>>u&1)?-1:1;
      int dens=pc((rows[k][v]^rows[k][u])^(1<<v))-pc(rows[k][v]^(1<<v));scr=scr*3+dens+(style==4?std::max(last[k*12+u],last[k*12+v])/5:0);
      if(scr<best){best=scr;a=u;b=v;}
     }
    }else{ // reduce pending contributors from either end; rotate destination.
     b=-1;for(int q=0;q<12;q++){int u=style==5?q:11-q;if((remain>>u&1)&&u!=p){if(a<0)a=u;else{b=u;break;}}}if(b<0)b=p;
    }
    assert(a>=0&&b>=0);apply(a,b);
   }
   assert(remain==(1<<p)&&co[k][j]==(1<<p)&&rows[k][p]==term[j][k]);}
  operation(last,activep[0],activep[1],activep[2]);}
 for(int k=0;k<3;k++){P.end[k]=restore(rows[k],variant);P.cleanup+=P.end[k].size();for(auto g:P.end[k])operation(last,k*12+g.first,k*12+g.second);}
 P.total=P.active+P.cleanup;P.depth=*std::max_element(last,last+36);}
void mutate(Plan&P){int kind=rng()%14,i=rng()%42,j=rng()%42;if(kind>=10){int k=rng()%3;P.style[k][P.order[i]]=rng()%7;if(kind==13)P.style[rng()%3][P.order[j]]=rng()%7;return;}if(kind==0||kind==1){j=std::min(41,std::max(0,i+int(rng()%9)-4));std::swap(P.order[i],P.order[j]);}
 else if(kind==2){int a=P.order[i];if(i<j)std::move(P.order.begin()+i+1,P.order.begin()+j+1,P.order.begin()+i);else if(i>j)std::move_backward(P.order.begin()+j,P.order.begin()+i,P.order.begin()+i+1);P.order[j]=a;}
 else if(kind==3){if(i>j)std::swap(i,j);if(j-i>8)j=i+8;std::reverse(P.order.begin()+i,P.order.begin()+j+1);}
 else if(kind==7){if(i>j)std::swap(i,j);int k=std::min(j+1,i+1+int(rng()%6));std::rotate(P.order.begin()+i,P.order.begin()+k,P.order.begin()+j+1);}
 else if(kind==8){int k=rng()%3;for(int q=0;q<5;q++)P.pivot[k][P.order[(i+q)%42]]=-1;}
 else if(kind==9){int k=rng()%3;P.pivot[k][P.order[i]]=P.pivot[k][P.order[j]];P.pivot[k][P.order[j]]=-1;}
 else{int k=rng()%3;P.pivot[k][P.order[i]]=rng()%12;if(kind==6)P.pivot[rng()%3][P.order[j]]=-1;}}
void save(const Plan&best,const char*outp,int trials){std::ofstream out(outp);out<<best.total<<" "<<best.active<<" "<<best.cleanup<<" "<<trials<<"\n";for(int i:best.order)out<<i<<" ";out<<"\n";for(int k=0;k<3;k++){for(int i:best.order)out<<best.pivot[k][i]<<" ";out<<"\n";}for(auto&g:best.end){out<<g.size();for(auto p:g)out<<" "<<p.first<<" "<<p.second;out<<"\n";}for(int k=0;k<3;k++)for(int j:best.order){auto&g=best.walk[k][j];out<<g.size();for(auto p:g)out<<" "<<p.first<<" "<<p.second;out<<"\n";}}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);for(int i=0;i<42;i++)for(int k=0;k<3;k++)in>>term[i][k];std::ifstream seed(argv[2]);Plan base;int a,b,c,tr;seed>>a>>b>>c>>tr;for(int&i:base.order)seed>>i;for(int k=0;k<3;k++)for(int t=0;t<42;t++){int p;seed>>p;base.pivot[k][base.order[t]]=p;}
 int trials=argc>4?atoi(argv[4]):100000; unsigned long long ran=argc>5?std::stoull(argv[5]):202612311315ULL; rng.seed(ran);
 auto start=std::chrono::steady_clock::now();Plan current=base;eval(current,1);Plan best=current,bestExact=current;eval(bestExact,2);
 std::cout<<"seed "<<best.total<<" depth "<<best.depth<<" exact "<<bestExact.total<<" depth "<<bestExact.depth<<std::endl;
 for(int i=0;i<trials;i++){Plan p=(rng()%7==0)?best:current;int n=1+(rng()%5==0)+(rng()%20==0);for(int j=0;j<n;j++)mutate(p);eval(p,1);
  if(better(p,best)){best=p;Plan exact=p;eval(exact,2);if(better(exact,bestExact))bestExact=exact;std::cout<<"trial "<<i<<" cheap "<<best.total<<" depth "<<best.depth<<" best "<<bestExact.total<<" depth "<<bestExact.depth<<std::endl;}
  if(p.total<=best.total+4&&i%13==0){Plan exact=p;eval(exact,2);if(better(exact,bestExact)){bestExact=exact;std::cout<<"trial "<<i<<" cleanup "<<bestExact.total<<" depth "<<bestExact.depth<<std::endl;}}
  double temp=.18+2.5*(1.-double(i%3500)/3500.);double delta=p.total-current.total+.03*(p.depth-current.depth);if(delta<=0||std::generate_canonical<double,53>(rng)<std::exp(-delta/temp))current=p;
  if(i%3500==3499){current=best;if((i/3500)%4==3){current=bestExact;eval(current,1);}}
 }
 save(bestExact,argv[3],trials);
 std::cout<<"final "<<bestExact.total<<" depth "<<bestExact.depth<<" trials "<<trials<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
