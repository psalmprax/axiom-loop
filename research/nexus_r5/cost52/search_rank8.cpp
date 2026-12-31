#include <bits/stdc++.h>
using namespace std;using U=uint32_t;using I=uint64_t;
struct Space{
 int n; vector<array<int,3>> triples; vector<array<U,3>> planes;vector<I> masks;unordered_map<I,array<U,3>> map;
 Space(int n):n(n){
  for(int a=0;a<n;a++)for(int b=a+1;b<n;b++)for(int c=b+1;c<n;c++)triples.push_back({a,b,c});
  for(auto p:triples){vector<pair<int,int>> free;
   for(int i=0;i<3;i++)for(int j=p[i]+1;j<n;j++)if(j!=p[0]&&j!=p[1]&&j!=p[2])free.push_back({i,j});
   for(U s=0;s<(1u<<free.size());s++){array<U,3> v{1u<<p[0],1u<<p[1],1u<<p[2]};for(U k=0;k<free.size();k++)if(s>>k&1)v[free[k].first]|=1u<<free[k].second;I t=wedge(v[0],v[1],v[2]);assert(t&&map.emplace(t,v).second);planes.push_back(v);masks.push_back(t);}
  }
 }
 I wedge(U a,U b,U c){
  I out=0;for(int k=0;k<triples.size();k++){auto [x,y,z]=triples[k];U s=((a>>x)&(b>>y)&(c>>z))^((a>>x)&(b>>z)&(c>>y))^((a>>y)&(b>>x)&(c>>z))^((a>>y)&(b>>z)&(c>>x))^((a>>z)&(b>>x)&(c>>y))^((a>>z)&(b>>y)&(c>>x));if(s&1)out|=1ull<<k;}return out;
 }
 vector<U> support(I t){
  U cols[64]{}; // pair contractions, each vector in ambient supporting space.
  while(t){int k=__builtin_ctzll(t);t&=t-1;auto [a,b,c]=triples[k];cols[a*n+b]^=1u<<c;cols[a*n+c]^=1u<<b;cols[b*n+c]^=1u<<a;}
  U piv[16]{};vector<U>B;
  for(int k=0;k<n*n;k++){U w=cols[k];while(w){int j=31-__builtin_clz(w);if(piv[j])w^=piv[j];else{piv[j]=w;B.push_back(w);break;}}}
  return B;
 }
};
int main(int argc,char**argv){
 Space s8(8),s6(6);assert(s8.planes.size()==97155&&s6.planes.size()==1395);
 ifstream in(argv[1]);ofstream out(argv[2]);out<<"tensor\teligible_residual\tdecompositions\n";
 I T;int tested=0;I eligibleall=0,wins=0;
 while(in>>T){tested++;I eligible=0,win=0;
  for(int i=0;i<s8.masks.size();i++){I R=T^s8.masks[i];auto B=s8.support(R);if(B.size()>6)continue;eligible++;
   // Embed the support coordinate space into 6 arbitrary coordinates. Build
   // left inverse by high-pivot elimination of all elementary ambient vectors.
   U piv[8]{},ids[8]{};for(int j=0;j<B.size();j++){int p=31-__builtin_clz(B[j]);piv[p]=B[j];ids[p]=1u<<j;}
   U proj[8]{};for(int j=0;j<8;j++){U w=1u<<j,res=0;while(w){int p=31-__builtin_clz(w);if(piv[p]){w^=piv[p];res^=ids[p];}else w^=1u<<p;}proj[j]=res;}
   I r6=0,R0=R;while(R0){int k=__builtin_ctzll(R0);R0&=R0-1;auto [a,b,c]=s8.triples[k];r6^=s6.wedge(proj[a],proj[b],proj[c]);}
   bool good=r6==0||s6.map.count(r6);
   if(!good)for(I w:s6.masks)if(s6.map.count(r6^w)){good=true;break;}
   if(good){win++;out.flush();}
  }
  eligibleall+=eligible;wins+=win;out<<T<<"\t"<<eligible<<"\t"<<win<<"\n";out.flush();
 }
 cout<<"unique_signatures "<<tested<<" rank8_planes "<<s8.planes.size()<<" candidates "<<I(tested)*s8.planes.size()<<" low_support_residuals "<<eligibleall<<" decompositions "<<wins<<"\n";
}
