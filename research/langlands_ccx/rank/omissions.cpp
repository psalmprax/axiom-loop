#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <cstdint>
using namespace std;
vector<pair<int,int>> labels;int k,id,maxomit;uint64_t leaves;
void rec(int start,int d,array<int,32> map,array<int,32> span,int n){if(d==k){leaves++;int hits=0;for(auto[t,v]:labels)hits+=map[t]==v;if(hits>maxomit)maxomit=hits;return;}for(int i=start;i<int(labels.size())-(k-d)+1;i++){auto[t,v]=labels[i];if(map[t]!=-1)continue;auto nm=map,ns=span;for(int j=0;j<n;j++){int u=span[j];nm[u^t]=map[u]^v;ns[n+j]=u^t;}rec(i+1,d+1,nm,ns,n*2);}}
int main(int argc,char**argv){if(argc!=2)return 2;ifstream f(argv[1]);int n;while(f>>id>>k>>n){labels.clear();for(int i=0;i<n;i++){int t,v;f>>t>>v;labels.emplace_back(t,v);}array<int,32>m,s{};m.fill(-1);m[0]=0;maxomit=0;leaves=0;rec(0,0,m,s,1);cout<<id<<" dimension "<<k<<" leaves "<<leaves<<" max_omissions "<<maxomit<<"\n";}}
