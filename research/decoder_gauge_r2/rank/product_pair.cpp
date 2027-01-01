#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <cstdint>
#include <algorithm>
using namespace std;
using U=uint32_t;
int mul8(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&8)a^=11;}return z;}
int mul6(int a,int b){return mul8(a&7,b&7)|(mul8(a>>3,b>>3)<<3);}
int hi(U v){return 31-__builtin_clz(v);}
struct B{array<U,21>b{};int n=0;bool add(U x){while(x){int h=hi(x);if(b[h])x^=b[h];else{b[h]=x;++n;return 1;}}return 0;}U rem(U x)const{for(int j=20;j>=0;j--)if((x>>j&1)&&b[j])x^=b[j];return x;}bool has(U x)const{while(x){int h=hi(x);if(!b[h])return false;x^=b[h];}return true;}};
U mat(int x){U z=0;int t=0;for(int i=0;i<6;i++)for(int j=i;j<6;j++,t++)if((x>>i&1)&&(x>>j&1))z|=1u<<t;return z;}
B target;vector<U> v,q,uniq;vector<int> idx[1<<21];uint64_t nodes,hits,feasible;vector<int> best;
void rec(int i,int p,B span,int rank,array<U,32> elems){if(rank==p){nodes++;int count=0;for(int j=0;j<(1<<p);j++)count+=idx[elems[j]].size();if(count<p+6)return;B actual;vector<int>chosen;for(int j=0;j<(1<<p);j++)for(int k:idx[elems[j]])if(actual.add(v[k]))chosen.push_back(k+1);if(actual.n<p+6)return;hits++;for(U t:target.b)if(t&&!actual.has(t))return;feasible++;if(best.empty())best=chosen;return;}for(int k=i;k<int(uniq.size())-(p-rank)+1;k++){B n=span;if(!n.add(uniq[k]))continue;auto next=elems;for(int j=0;j<(1<<rank);j++)next[(1<<rank)+j]=elems[j]^uniq[k];rec(k+1,p,n,rank+1,next);}}
int main(int argc,char**argv){if(argc!=2)return 2;for(int k=0;k<6;k++){U m=0;int t=0;for(int i=0;i<6;i++)for(int j=i;j<6;j++,t++)if(mul6(1<<i,1<<j)>>k&1)m|=1u<<t;target.add(m);}if(target.n!=6)abort();for(int a=1;a<64;a++){auto m=mat(a),r=target.rem(m);v.push_back(m);q.push_back(r);idx[r].push_back(a-1);if(r)uniq.push_back(r);}sort(uniq.begin(),uniq.end());uniq.erase(unique(uniq.begin(),uniq.end()),uniq.end());cout<<"targetrank "<<target.n<<" masks "<<v.size()<<" distinct_residuals "<<uniq.size()<<"\n";for(int p=0;p<=5;p++){nodes=hits=feasible=0;rec(0,p,B{},0,array<U,32>{});cout<<"extra "<<p<<" independent_bases "<<nodes<<" closures "<<hits<<" feasible "<<feasible<<"\n";if(feasible){ofstream o(argv[1]);for(int a:best)o<<a<<"\n";break;}}}
