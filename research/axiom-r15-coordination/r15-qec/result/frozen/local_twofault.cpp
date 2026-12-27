#include <bits/stdc++.h>
using namespace std;
struct Sig {uint64_t x,z,f;};
int main(){
 int w,ax,n; if(!(cin>>w>>ax>>n))return 1;
 vector<vector<Sig>> L(n);
 for(int i=0;i<n;++i){int b;cin>>b;for(int j=0;j<b;++j){Sig s;cin>>s.x>>s.z>>s.f;L[i].push_back(s);}}
 uint64_t full=(1ULL<<w)-1; auto weight=[&](uint64_t x,uint64_t z){int a=__builtin_popcountll(x|z),b=__builtin_popcountll((ax?x:x^full)|(ax?z^full:z));return min(a,b);};
 uint64_t total1=0,bad1=0,flag1=0,total2=0,bad2=0,flag2=0;int max1=0,max2=0;array<uint64_t,65> hist1{},hist2{};array<long long,4>wit={-1,-1,-1,-1};
 for(int i=0;i<n;++i)for(int a=0;a<(int)L[i].size();++a){auto u=L[i][a];++total1;if(u.f)++flag1;else{int k=weight(u.x,u.z);++hist1[k];max1=max(max1,k);bad1+=k>1;}}
 for(int i=0;i<n;++i)for(int j=i+1;j<n;++j)for(int a=0;a<(int)L[i].size();++a)for(int b=0;b<(int)L[j].size();++b){
 auto u=L[i][a],v=L[j][b];++total2;if(u.f^v.f){++flag2;continue;}
 int k=weight(u.x^v.x,u.z^v.z);++hist2[k];max2=max(max2,k);if(k>2){++bad2;if(wit[0]<0)wit={i,a,j,b};}
 }
 cout<<total1<<" "<<flag1<<" "<<bad1<<" "<<max1<<"\n"<<total2<<" "<<flag2<<" "<<bad2<<" "<<max2<<"\n";
 for(auto x:hist1)cout<<x<<" ";cout<<"\n";for(auto x:hist2)cout<<x<<" ";cout<<"\n";
 for(auto x:wit)cout<<x<<" ";cout<<"\n";
}
