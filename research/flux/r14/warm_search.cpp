#include <array>
#include <vector>
#include <algorithm>
#include <random>
#include <cassert>
#include <fstream>
#include <iostream>
using M=std::array<int,12>;using G=std::pair<int,int>;using GS=std::vector<G>;
using Row=std::array<int,42>;
struct Plan{int total=99999,active=0,cleanup=0;Row order;std::array<Row,3> pivot;std::array<GS,3> end;};
int terms[42][3];std::mt19937_64 rng(20270102);
int pc(int x){return __builtin_popcount(unsigned(x));}
M id(){M m;for(int i=0;i<12;i++)m[i]=1<<i;return m;}
void gate(M&m,GS&g,int a,int b){assert(a!=b);m[b]^=m[a];g.emplace_back(a,b);}
GS gaussian(M m,const std::array<int,12>&order){
 GS g;bool done[12]={};
 for(int k:order){if(!(m[k]>>k&1)){
  int p=-1;for(int i:order)if(i!=k&&!done[i]&&(m[i]>>k&1)){p=i;break;}
  assert(p>=0); // pivot by row addition, not a three-CX swap
  gate(m,g,p,k);
 }
 for(int j=0;j<12;j++)if(j!=k&&m[j]>>k&1)gate(m,g,k,j);
 done[k]=true;
 }
 assert(m==id());return g;
}
M transpose(M m){M t{};for(int i=0;i<12;i++)for(int j=0;j<12;j++)if(m[i]>>j&1)t[j]|=1<<i;return t;}
GS restore(M m,int tries){
 std::array<int,12> ord;for(int i=0;i<12;i++)ord[i]=i;
 GS best=gaussian(m,ord);
 for(int j=0;j<tries;j++){if(j)std::shuffle(ord.begin(),ord.end(),rng);
  for(int tr=0;tr<2;tr++){
   GS g=gaussian(tr?transpose(m):m,ord);
   if(tr){std::reverse(g.begin(),g.end());for(auto&x:g)std::swap(x.first,x.second);}
   if(g.size()<best.size())best=g;
  }
 }
 // Bidirectional matrix reduction, recording the two-sided factorization.
 // Row addition is left multiplication. Column addition is right
 // multiplication; restore its transposed elementary gate in reverse order.
 for(int trial=0;trial<std::min(tries,60);trial++){
  M v=m;GS left,right;
  for(int it=0;it<best.size();it++){
   int gain=0,ia=-1,ib=-1,isd=0;double bestscore=0;
   M vt=transpose(v);
   for(int side=0;side<2;side++){
    const M& u=side?vt:v;
    for(int a=0;a<12;a++)for(int b=0;b<12;b++)if(a!=b){
     int d=pc(u[b]^(1<<b))-pc(u[b]^u[a]^(1<<b));
     double score=d+(trial?std::generate_canonical<double,53>(rng)*.9:0);
     if(d>0&&score>bestscore){gain=d;bestscore=score;ia=a;ib=b;isd=side;}
    }
   }
   if(!gain)break;
   if(isd){vt[ib]^=vt[ia];v=transpose(vt);right.emplace_back(ib,ia);}
   else gate(v,left,ia,ib);
   if(v==id())break;
  }
  std::shuffle(ord.begin(),ord.end(),rng);GS tail=gaussian(v,ord);
  left.insert(left.end(),tail.begin(),tail.end());
  left.insert(left.end(),right.rbegin(),right.rend());
  M check=m;GS temp;for(auto[a,b]:left)gate(check,temp,a,b);assert(check==id());
  if(left.size()<best.size())best=left;
 }
 M check=m;GS temp;for(auto[a,b]:best)gate(check,temp,a,b);assert(check==id());
 return best;
}
Plan evaluate(Plan p,int clean,bool repair){
 int c[3][42];M m[3]={id(),id(),id()};bool used[42]={};p.active=p.cleanup=0;
 for(int k=0;k<3;k++)for(int j=0;j<42;j++)c[k][j]=terms[j][k];
 for(int t=0;t<42;t++){int j=p.order[t];assert(!used[j]);used[j]=true;
  for(int k=0;k<3;k++){
   int v=c[k][j],a=p.pivot[k][t];assert(v);
   if(a<0||!(v>>a&1)){assert(repair);int best=99999;a=-1;
    for(int q=0;q<12;q++)if(v>>q&1){int score=0,d=v^(1<<q);
     for(int i=0;i<42;i++)if(!used[i]&&(c[k][i]>>q&1))score+=pc(c[k][i]^d)-pc(c[k][i]);
     if(score<best){best=score;a=q;}
    }
   }
   p.pivot[k][t]=a;p.active+=pc(v)-1;m[k][a]=terms[j][k];int d=v^(1<<a);
   for(int i=0;i<42;i++)if(c[k][i]>>a&1)c[k][i]^=d;
  }
 }
 for(int k=0;k<3;k++){p.end[k]=restore(m[k],clean);p.cleanup+=p.end[k].size();}
 p.total=p.active+p.cleanup;return p;
}
void save(const Plan&p,const char*path,int trials){
 std::ofstream out(path);out<<p.total<<" "<<p.active<<" "<<p.cleanup<<" "<<trials<<"\n";
 for(int i:p.order)out<<i<<" ";out<<"\n";for(auto a:p.pivot){for(int i:a)out<<i<<" ";out<<"\n";}
 for(auto g:p.end){out<<g.size();for(auto[a,b]:g)out<<" "<<a<<" "<<b;out<<"\n";}
}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);for(int i=0;i<42;i++)for(int k=0;k<3;k++)in>>terms[i][k];
 Plan incumbent;int oldtrials;std::ifstream plan(argv[2]);plan>>incumbent.total>>incumbent.active>>incumbent.cleanup>>oldtrials;
 for(int&i:incumbent.order)plan>>i;for(auto&a:incumbent.pivot)for(int&i:a)plan>>i;
 for(auto&g:incumbent.end){int count;plan>>count;while(count--){int a,b;plan>>a>>b;g.emplace_back(a,b);}}
 Plan best=incumbent;
 Plan x=evaluate(incumbent,1000,false);if(x.total<best.total)best=x;
 std::cout<<"Warm start "<<incumbent.total<<" -> "<<best.total<<"\n";
 Plan current=best;int trials=argc>4?atoi(argv[4]):30000;
 for(int t=0;t<trials;t++){
  Plan p=current;
  if(t%11==0)p=best;
  int i=rng()%42,j=rng()%42,k=rng()%3,mode=rng()%5;
  if(mode<2){j=std::min(41,std::max(0,i+int(rng()%7)-3));std::swap(p.order[i],p.order[j]);for(auto&a:p.pivot)std::swap(a[i],a[j]);}
  else if(mode<4){p.pivot[k][i]=rng()%12;if(t%9==0)p.pivot[(k+1)%3][j]=rng()%12;}
  else{if(i>j)std::swap(i,j);if(j-i>8)j=i+8;std::reverse(p.order.begin()+i,p.order.begin()+j+1);for(auto&a:p.pivot)std::reverse(a.begin()+i,a.begin()+j+1);}
  p=evaluate(p,4,true);
  // compare with incumbent under exact same metric, all restoration charged.
  if(p.total<=current.total||(t%13==0&&p.total<=current.total+1))current=p;
  if(p.total<best.total){best=p;std::cout<<t<<" "<<best.total<<" "<<best.active<<" "<<best.cleanup<<"\n";}
  if(t%500==499)current=best;
 }
 x=evaluate(best,3000,false);if(x.total<best.total)best=x;
 save(best,argv[3],trials);std::cout<<"Final "<<best.total<<" "<<best.active<<" "<<best.cleanup<<"\n";
}
