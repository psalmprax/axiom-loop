#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <cstdint>
using namespace std;
struct C{int tag,rhs,block,x;};vector<C> cs;array<int,10> dims;int costs[6][6],best;uint64_t leaves,ties,improvements;array<int,32> bestmap;
void rec(int start,int d,array<int,32> map,array<int,32> domain){if(d==5){leaves++;array<int,10>hit{};for(auto c:cs)if(map[c.tag]==c.rhs)hit[c.block]++;int cost=0;for(int j=0;j<10;j++){int k=31-__builtin_clz(hit[j]+1);if((1<<k)-1!=hit[j])abort();cost+=costs[dims[j]][dims[j]-k];}if(cost==best)ties++;if(cost<best){best=cost;bestmap=map;improvements++;cerr<<"best "<<best<<" leaf "<<leaves<<endl;}return;}for(int i=start;i<int(cs.size())-(5-d)+1;i++){auto c=cs[i];int x=c.tag;if(map[x]>=0)continue;auto nm=map,ns=domain;for(int j=0;j<(1<<d);j++){int u=domain[j];nm[u^x]=map[u]^c.rhs;ns[(1<<d)+j]=u^x;}rec(i+1,d+1,nm,ns);}}
int main(int argc,char**argv){if(argc!=4)return 2;ifstream f(argv[1]);ofstream o(argv[2]);int w,n,target=atoi(argv[3]);while(f>>w>>n){for(int&d:dims)f>>d;for(int d=1;d<=5;d++)for(int k=0;k<=d;k++)f>>costs[d][k];cs.clear();for(int i=0;i<n;i++){C c;f>>c.tag>>c.rhs>>c.block>>c.x;cs.push_back(c);}if(target&&w!=target)continue;array<int,32>map,domain{};map.fill(-1);map[0]=0;best=45;bestmap={};leaves=ties=improvements=0;rec(0,0,map,domain);cout<<"quintic "<<w<<" leaves "<<leaves<<" lower_minimum "<<best<<" improvements "<<improvements<<" ties "<<ties<<"\n";o<<w<<" "<<best<<"\n";for(int x:bestmap)o<<x<<" ";o<<"\n";}}
