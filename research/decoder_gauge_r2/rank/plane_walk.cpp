#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <random>
#include <algorithm>
#include <unordered_set>
#include <cstdint>
using namespace std;
using T=pair<int,int>;
struct State{array<int,4096>c{};vector<int>a;void set(int x,int v){if(c[x]&&!v){auto it=find(a.begin(),a.end(),x);*it=a.back();a.pop_back();}else if(!c[x]&&v)a.push_back(x);c[x]=v;}};
struct Move{array<int,7>v;int val,delta;};
uint64_t rng=1234987243;uint64_t rnd(){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
uint64_t stamp(const State&s){uint64_t x=0;for(int a:s.a){uint64_t h=(a*4096+s.c[a]);h^=h>>16;h*=0x9e3779b97f4a7c15ULL;h^=h>>31;x^=h;}return x;}
int mul(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&4096)a^=0x1053;}return z;}
bool verify(const State&s){for(int i=0;i<12;i++)for(int j=0;j<12;j++){int z=0;for(int a:s.a)if((a>>i&1)&&(a>>j&1))z^=s.c[a];if(z!=mul(1<<i,1<<j))return false;}return true;}
vector<Move> moves(const State&s,int cap,uint64_t &probes){vector<Move> out;vector<uint64_t>seen;int n=s.a.size();for(int i=0;i<n;i++)for(int j=i+1;j<n;j++)for(int k=j+1;k<n;k++){int a=s.a[i],b=s.a[j],c=s.a[k];if((a^b)==c)continue;int m=s.c[a^b]!=0;m+=(s.c[a^c]!=0)+(s.c[b^c]!=0)+(s.c[a^b^c]!=0);probes++;if(m<2)continue;array<int,7>v{a,b,c,a^b,a^c,b^c,a^b^c};sort(v.begin(),v.end());uint64_t key=uint64_t(v[0])|(uint64_t(v[1])<<12)|(uint64_t(v[3])<<24);if(find(seen.begin(),seen.end(),key)!=seen.end())continue;seen.push_back(key);int empty=0;for(int x:v)empty+=!s.c[x];for(int c:v)if(s.c[c]){int z=s.c[c];bool dup=false;int count=0;for(int d:v){if(d<c&&s.c[d]==z)dup=true;count+=s.c[d]==z;}if(dup)continue;int delta=empty-count;if(n+delta<=cap)out.push_back({v,z,delta});}}return out;}
int main(int argc,char**argv){if(argc!=5)return 2;ifstream f(argv[1]);ofstream o(argv[2]);int cap=atoi(argv[3]),steps=atoi(argv[4]);int n;vector<State>seeds;while(f>>n){State s;for(int i=0;i<n;i++){int a,b,c;f>>a>>b>>c;if(a!=b||s.c[a])abort();s.set(a,c);}if(!verify(s))abort();seeds.push_back(s);}uint64_t probes=0,proposals=0,actual=0,strict=0,neutral=0,up=0;int best=42;for(int trial=0;trial<steps;trial++){State s=seeds[trial%seeds.size()];unordered_set<uint64_t>old;old.insert(stamp(s));for(int i=0;i<250;i++){auto mv=moves(s,cap,probes);proposals+=mv.size();if(mv.empty())break;int minD=9;vector<int>choice;for(int j=0;j<int(mv.size());j++)minD=min(minD,mv[j].delta);for(int j=0;j<int(mv.size());j++)if(mv[j].delta==minD||((rnd()&63)==0))choice.push_back(j);bool succ=false;for(int k=0;k<32&&!choice.empty();k++){int z=rnd()%choice.size();int j=choice[z];choice[z]=choice.back();choice.pop_back();auto m=mv[j];State t=s;for(int x:m.v)t.set(x,t.c[x]^m.val);auto h=stamp(t);if(old.count(h))continue;old.insert(h);succ=true;s=std::move(t);actual++;strict+=m.delta<0;neutral+=m.delta==0;up+=m.delta>0;break;}if(!succ)break;if(s.a.size()<best){best=s.a.size();if(!verify(s))abort();o<<best<<"\n";for(int a:s.a)o<<a<<" "<<a<<" "<<s.c[a]<<"\n";o.flush();cout<<"best "<<best<<" trial "<<trial<<" iter "<<i<<endl;return 0;}}if(trial%100==0)cerr<<trial<<" actual "<<actual<<" proposals "<<proposals<<" probes "<<probes<<endl;}cout<<"best "<<best<<" seeds "<<seeds.size()<<" trials "<<steps<<" actual "<<actual<<" proposals "<<proposals<<" probes "<<probes<<" strict "<<strict<<" neutral "<<neutral<<" uphill "<<up<<"\n";}
