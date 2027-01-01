#include <array>
#include <fstream>
#include <iostream>
#include <vector>
#include <cstdint>
using namespace std;
int mul(int a,int b){int x=0;for(int i=0;i<12;i++)if(b>>i&1)x^=a<<i;for(int i=22;i>=12;i--)if(x>>i&1)x^=0x1053<<(i-12);return x;}
int main(int argc,char**argv){if(argc!=2)return 2;ifstream f(argv[1]);vector<array<int,3>>t;array<int,3>r;while(f>>r[0]>>r[1]>>r[2])t.push_back(r);if(t.size()!=45)return 2;uint64_t n=0,e=0;for(int x=0;x<4096;x++){array<int,12>cols{};for(auto u:t)if(__builtin_parity(x&u[0]))for(int j=0;j<12;j++)if(u[1]>>j&1)cols[j]^=u[2];array<int,4096>v{};for(int y=1;y<4096;y++)v[y]=v[y&(y-1)]^cols[__builtin_ctz(y)];for(int y=0;y<4096;y++){n++;e+=v[y]!=mul(x,y);}}cout<<"pairs "<<n<<" mismatches "<<e<<"\n";return e!=0;}
