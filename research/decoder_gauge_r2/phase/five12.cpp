#include<bits/stdc++.h>
using namespace std;using U=uint64_t;
struct Term{array<U,3> f;vector<U> c;};
int main(int argc,char**argv){
 ifstream in(argv[1]),ss(argv[2]);int m,d;in>>m>>d;int n=d*(d-1)/2;vector<Term>T(m);vector<vector<int>> idx(d,vector<int>(d,-1));int ct=0;
 for(int i=0;i<d;i++)for(int j=i+1;j<d;j++)idx[i][j]=idx[j][i]=ct++;
 for(auto &t:T){in>>t.f[0]>>t.f[1]>>t.f[2];t.c.resize(n);for(int i=0;i<d;i++)if(t.f[0]>>i&1)for(int j=0;j<d;j++)if(j!=i&&(t.f[1]>>j&1))for(int k=0;k<d;k++)if(k!=i&&k!=j&&(t.f[2]>>k&1)){t.c[idx[i][j]]^=U(1)<<k;t.c[idx[i][k]]^=U(1)<<j;t.c[idx[j][k]]^=U(1)<<i;}}
 int a,b,c,e,f,r;map<int,int> hist;int cases=0;
 while(ss>>a>>b>>c>>e>>f>>r){
  if(r!=12)continue;cases++;
  vector<U> vs(n);for(int i=0;i<n;i++)vs[i]=T[a].c[i]^T[b].c[i]^T[c].c[i]^T[e].c[i]^T[f].c[i];
  array<U,64> piv{};vector<int> inds;
  for(U x:vs)while(x){int k=63-__builtin_clzll(x);if(piv[k])x^=piv[k];else{piv[k]=x;inds.push_back(k);break;}}
  assert(inds.size()==12);
  uint16_t M[12][12]{};for(int i=0;i<12;i++)for(int j=i+1;j<12;j++)for(int k=j+1;k<12;k++)if(vs[idx[inds[i]][inds[j]]]>>inds[k]&1){
   M[i][j]^=1<<k;M[i][k]^=1<<j;M[j][i]^=1<<k;M[j][k]^=1<<i;M[k][i]^=1<<j;M[k][j]^=1<<i;
  }
  int n2=0,prev=0;uint16_t A[12]{};
  for(int t=1;t<4096;t++){
   int x=t^(t>>1),k=__builtin_ctz(x^prev);prev=x;U p[12]{};int rk=0;for(int i=0;i<12;i++) A[i]^=M[k][i];
   for(U x:A)while(x){int j=63-__builtin_clzll(x);if(p[j])x^=p[j];else{p[j]=x;rk++;break;}if(rk>2)break;}
   if(rk==2)n2++;
  }
  hist[n2]++;
  if(n2==28)cout<<"POSSIBLE "<<a<<" "<<b<<" "<<c<<" "<<e<<" "<<f<<"\n";
 }
 cout<<"n "<<cases<<" rank2 histogram\n";for(auto [k,v]:hist)cout<<k<<" "<<v<<"\n";
}
