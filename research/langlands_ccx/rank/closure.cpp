#include <array>
#include <vector>
#include <iostream>
#include <cstdint>
#include <algorithm>
#include <fstream>
using namespace std;using U=__uint128_t;
int hi(U v){auto top=uint64_t(v>>64);return top?127-__builtin_clzll(top):63-__builtin_clzll(uint64_t(v));}
struct B{array<U,78>b{};int n=0;bool add(U x){while(x){int h=hi(x);if(b[h])x^=b[h];else{b[h]=x;++n;return 1;}}return 0;}U rem(U x)const{for(int j=77;j>=0;j--)if((x>>j&1)&&b[j])x^=b[j];return x;}bool has(U x)const{while(x){int h=hi(x);if(!b[h])return false;x^=b[h];}return true;}};
U read(istream&f){uint64_t a,b;f>>a>>b;return(U(a)<<64)|b;}
vector<U> v,q,uniq,ts;uint64_t nodes,hits,feasible,cap_count;int d,rmax;vector<int> best; int curid;
void rec(int i,int p,B span,int rank){if(rank==p){nodes++;B actual;vector<int> chosen;for(int j=0;j<int(v.size());j++)if(span.has(q[j])){if(actual.add(v[j]))chosen.push_back(j);}
 if(actual.n<p+d)return;hits++;for(U t:ts)if(!actual.has(t))return;feasible++;if(int(chosen.size())!=p+d)abort();if(best.empty())best=chosen;cerr<<curid;for(int j=0;j<int(v.size());j++)if(span.has(q[j]))cerr<<" "<<j;cerr<<"\n";return;}for(int k=i;k<int(uniq.size())-(p-rank)+1;k++){B n=span;if(!n.add(uniq[k]))continue;rec(k+1,p,n,rank+1);}}
int main(int argc,char**argv){if(argc!=2)return 2;ifstream f(argv[1]);int id,n,m,cap;while(f>>id>>n>>m>>cap){curid=id;v.clear();q.clear();uniq.clear();ts.clear();best.clear();B target;for(int i=0;i<m;i++){auto a=read(f);target.add(a);ts.push_back(a);}d=target.n;for(int i=0;i<n;i++){auto a=read(f);v.push_back(a);auto z=target.rem(a);q.push_back(z);if(z)uniq.push_back(z);}sort(uniq.begin(),uniq.end());uniq.erase(unique(uniq.begin(),uniq.end()),uniq.end());nodes=hits=feasible=0;int first=-1;for(int p=0;p<=cap-d;p++){rec(0,p,B{},0);if(feasible){first=p+d;break;}}cout<<id<<" targetrank "<<d<<" cap "<<cap<<" nodes "<<nodes<<" closures "<<hits<<" feasible "<<feasible<<" min "<<first<<" unique "<<uniq.size();if(first>=0){cout<<" basis";for(int i:best)cout<<" "<<i;}cout<<"\n";}}
