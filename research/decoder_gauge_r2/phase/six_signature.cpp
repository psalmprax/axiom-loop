#include<bits/stdc++.h>
using namespace std;using U=uint64_t;
int main(int argc,char**argv){
 ifstream in(argv[1]);int id,r,n,d;map<tuple<int,int,int>,int> hist;int caseid=0;
 while(in>>id>>r>>n>>d){
  int nc=d*(d-1)/2;vector<vector<int>> idx(d,vector<int>(d,-1));int ct=0;
  for(int i=0;i<d;i++)for(int j=i+1;j<d;j++)idx[i][j]=idx[j][i]=ct++;
  vector<U> vs(nc);
  for(int t=0;t<6;t++){U a,b,c;in>>a>>b>>c;for(int i=0;i<d;i++)if(a>>i&1)for(int j=0;j<d;j++)if(j!=i&&(b>>j&1))for(int k=0;k<d;k++)if(k!=i&&k!=j&&(c>>k&1)){vs[idx[i][j]]^=U(1)<<k;vs[idx[i][k]]^=U(1)<<j;vs[idx[j][k]]^=U(1)<<i;}}
  array<U,64> piv{};vector<int> inds;
  for(U x:vs)while(x){int k=63-__builtin_clzll(x);if(piv[k])x^=piv[k];else{piv[k]=x;inds.push_back(k);break;}}
  assert((int)inds.size()==r);
  uint32_t M[18][18]{};for(int i=0;i<r;i++)for(int j=i+1;j<r;j++)for(int k=j+1;k<r;k++)if(vs[idx[inds[i]][inds[j]]]>>inds[k]&1){
   M[i][j]^=1<<k;M[i][k]^=1<<j;M[j][i]^=1<<k;M[j][k]^=1<<i;M[k][i]^=1<<j;M[k][j]^=1<<i;
  }
  int n2=0,prev=0;uint32_t A[18]{};map<int,int> h;
  for(int t=1;t<(1<<r);t++){
   int x=t^(t>>1),k=__builtin_ctz(x^prev);prev=x;U p[18]{};int rk=0;for(int i=0;i<r;i++) A[i]^=M[k][i];
   for(int i=0;i<r;i++){U x=A[i];while(x){int j=63-__builtin_clzll(x);if(p[j])x^=p[j];else{p[j]=x;rk++;break;}}}
   h[rk]++;if(rk==2)n2++;
  }
  hist[{id,r,n2}]+=n;
  cout<<"case "<<caseid++<<" chart "<<id<<" support "<<r<<" count "<<n<<" rank2 "<<n2<<" histogram";for(auto [k,v]:h)cout<<" "<<k<<":"<<v;cout<<"\n";
 }
 for(auto [k,v]:hist){auto [id,r,n2]=k;cout<<"TOTAL "<<id<<" "<<r<<" "<<n2<<" "<<v<<"\n";}
}
