#include<bits/stdc++.h>
using namespace std;using U=uint64_t;
struct Term{array<U,3> f;vector<U> c;};
int main(int argc,char**argv){
 ifstream in(argv[1]);ofstream out(argv[2]);int m,d;in>>m>>d;int n=d*(d-1)/2;vector<Term>T(m);vector<vector<int>> idx(d,vector<int>(d,-1));int ct=0;
 for(int i=0;i<d;i++)for(int j=i+1;j<d;j++)idx[i][j]=idx[j][i]=ct++;
 for(auto &t:T){in>>t.f[0]>>t.f[1]>>t.f[2];t.c.resize(n);for(int i=0;i<d;i++)if(t.f[0]>>i&1)for(int j=0;j<d;j++)if(j!=i&&(t.f[1]>>j&1))for(int k=0;k<d;k++)if(k!=i&&k!=j&&(t.f[2]>>k&1)){t.c[idx[i][j]]^=U(1)<<k;t.c[idx[i][k]]^=U(1)<<j;t.c[idx[j][k]]^=U(1)<<i;}}
 map<int,U> hist;U count=0,surv=0;array<U,64> piv{};
 auto rank=[&](auto &rows){piv.fill(0);int r=0;for(U x:rows)while(x){int k=63-__builtin_clzll(x);if(piv[k])x^=piv[k];else{piv[k]=x;r++;break;}}return r;};
 for(int a=0;a<m;a++)for(int b=a+1;b<m;b++)for(int c=b+1;c<m;c++)for(int e=c+1;e<m;e++)for(int f=e+1;f<m;f++)for(int g=f+1;g<m;g++){
  count++;array<U,18> forms{};for(int j=0;j<3;j++){forms[j]=T[a].f[j];forms[3+j]=T[b].f[j];forms[6+j]=T[c].f[j];forms[9+j]=T[e].f[j];forms[12+j]=T[f].f[j];forms[15+j]=T[g].f[j];}
  int rr=rank(forms);if(rr==18){hist[18]++;continue;} // independent terms => direct-sum 3D wedges
  piv.fill(0);int r=0;for(int i=0;i<n;i++){U x=T[a].c[i]^T[b].c[i]^T[c].c[i]^T[e].c[i]^T[f].c[i]^T[g].c[i];while(x){int k=63-__builtin_clzll(x);if(piv[k])x^=piv[k];else{piv[k]=x;r++;break;}}}
  hist[r]++;if(r<=15){out<<a<<" "<<b<<" "<<c<<" "<<e<<" "<<f<<" "<<g<<" "<<r<<"\n";surv++;}
 }
 cout<<"terms "<<m<<" subsets "<<count<<" survivors "<<surv<<"\n";for(auto [k,v]:hist)cout<<k<<" "<<v<<"\n";
}
