// Rank-preserving GF(2) tensor flip/extension search; no optimality claim.
// Exact equality of final terms is checked by a separate field verifier.
#include <bits/stdc++.h>
using namespace std;using T=array<int,3>;
mt19937_64 rng;
int r(int n){return rng()%n;}
bool zero(T t){return !t[0]||!t[1]||!t[2];}
void reduce(vector<T>&v){
 for(int i=0;i<(int)v.size();i++)if(zero(v[i])){v[i]=v.back();v.pop_back();i--;}
 for(int i=0;i<(int)v.size();i++)for(int j=i+1;j<(int)v.size();j++){
  int a=-1,k=0;for(int z=0;z<3;z++)if(v[i][z]!=v[j][z]){k++;a=z;}
  if(k<=1){if(!k)v[i]={0,0,0};else v[i][a]^=v[j][a];v[j]=v.back();v.pop_back();if(zero(v[i])){v[i]=v.back();v.pop_back();}i=-1;break;}
 }
}
bool flip(vector<T>&v){
 vector<array<int,3>> choices;
 for(int i=0;i<(int)v.size();i++)for(int j=i+1;j<(int)v.size();j++)for(int a=0;a<3;a++)if(v[i][a]==v[j][a])choices.push_back({i,j,a});
 if(choices.empty())return false;
 auto [i,j,a]=choices[r(choices.size())];if(r(2))swap(i,j);int b=(a+1)%3,c=(a+2)%3;if(r(2))swap(b,c);
 // A⊗B⊗C + A⊗D⊗E = A⊗(B+D)⊗C + A⊗D⊗(E+C).
 v[i][b]^=v[j][b];v[j][c]^=v[i][c];reduce(v);return true;
}
void expand(vector<T>&v){
 int i=r(v.size()),j=r(v.size()-1);if(j>=i)j++;int a=r(3);T t=v[i];t[a]=v[j][a];
 if(t[a]==v[i][a]){a=(a+1)%3;t=v[i];t[a]=v[j][a];}
 if(t[a]==v[i][a])return;
 v[i][a]^=t[a];v.push_back(t);
 // Force a flip with the chosen shared factor before reduction, otherwise
 // a newly split pair simply collapses back to its starting point.
 int k=(int)v.size()-1,b=(a+1)%3,c=(a+2)%3;if(r(2))swap(b,c);
 if(r(2))swap(j,k);v[j][b]^=v[k][b];v[k][c]^=v[j][c];reduce(v);
}
int main(int argc,char**argv){
 if(argc!=5)return 1;ifstream f(argv[1]);int n;f>>n;vector<T>best(n);for(auto&t:best)f>>t[0]>>t[1]>>t[2];
 rng.seed(stoull(argv[2]));long iters=stol(argv[3]);vector<T>v=best;long flips=0,expands=0;int cap=stoi(argv[4]);
 for(long k=0;k<iters;k++){
  if(k%3000==0)v=best;
  bool expanded=(v.size()<best.size()+cap && (r(9)==0));
  if(expanded){expand(v);expands++;}
  else if(flip(v))flips++;
  else if(v.size()<best.size()+cap){expand(v);expands++;}
  else v=best;
  if(v.size()<best.size()){best=v;cerr<<"improve "<<k<<" "<<best.size()<<endl;}
 }
 cout<<best.size()<<" "<<iters<<" "<<flips<<" "<<expands<<"\n";for(auto t:best)cout<<t[0]<<" "<<t[1]<<" "<<t[2]<<"\n";
}
