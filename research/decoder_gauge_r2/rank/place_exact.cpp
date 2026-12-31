#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <cstdint>
using namespace std;
array<int,64> rhs,block;int best,bestpartial;uint64_t leaves,better,ties;array<int,64> bestmap;
void rec(int start,int d,array<int,64> map,array<int,64> domain){if(d==6){leaves++;array<int,9>hit{};for(int x=1;x<64;x++)if(map[x]==rhs[x])hit[block[x]]++;int saving=0;for(int c:hit){if(c==7)saving+=6;else if(c==3||c==1||c==0)saving+=c;else abort();}int cost=54-saving;int partial=0;for(int z:hit)partial+=z==1||z==3;if(cost==best){ties++;if(partial>bestpartial){bestpartial=partial;bestmap=map;}}if(cost<best){best=cost;bestpartial=partial;bestmap=map;better++;cerr<<"best "<<best<<" leaf "<<leaves<<endl;}return;}for(int x=start;x<=63-(6-d)+1;x++){if(map[x]>=0)continue;auto nm=map,ns=domain;for(int j=0;j<(1<<d);j++){int u=domain[j];nm[u^x]=map[u]^rhs[x];ns[(1<<d)+j]=u^x;}rec(x+1,d+1,nm,ns);}}
int main(int argc,char**argv){if(argc!=3)return 2;ifstream f(argv[1]);ofstream o(argv[2]);int w;while(f>>w){for(int i=1;i<64;i++){int a,b,j;f>>a>>b>>j;if(a!=i)abort();rhs[a]=b;block[a]=j;}if(w!=2&&w!=18)continue;array<int,64>map,domain{};map.fill(-1);map[0]=0;best=42;bestpartial=0;bestmap={};leaves=better=ties=0;rec(1,0,map,domain);cout<<"generator "<<w<<" leaves "<<leaves<<" minimum "<<best<<" improvements "<<better<<" tied "<<ties<<" max_partial "<<bestpartial<<"\n";o<<w<<" "<<best<<"\n";for(int x:bestmap)o<<x<<" ";o<<"\n";}}
