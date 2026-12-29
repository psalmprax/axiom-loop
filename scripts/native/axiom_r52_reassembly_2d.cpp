#include <unordered_map>
#include <unordered_set>
// Reassembly target span over all rank-eight adjugate frames.
// Each truth table has exactly 64 bits, one per input. No probabilistic equality.
#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <cstdint>
#include <algorithm>
using namespace std;using W=uint64_t;
struct Basis{array<W,64>b{};int rank=0;
 W reduce(W x)const{for(int j=63;j>=0;j--)if((x>>j&1)&&b[j])x^=b[j];return x;}
 void add(W x){x=reduce(x);if(x){b[63-__builtin_clzll(x)]=x;rank++;}}
};
struct Lut{W v[8][256];Lut(const Basis&b){for(int k=0;k<8;k++)for(int i=0;i<256;i++)v[k][i]=b.reduce(W(i)<<(8*k));}W r(W x)const{return v[0][x&255]^v[1][x>>8&255]^v[2][x>>16&255]^v[3][x>>24&255]^v[4][x>>32&255]^v[5][x>>40&255]^v[6][x>>48&255]^v[7][x>>56&255];}};


struct Prod{W r,z;unsigned m,j;};
int main(int argc,char**argv){
 if(argc!=4)return 1;ifstream f(argv[1]),t(argv[2]);ofstream o(argv[3]);array<W,6> target;for(W&x:target)if(!(t>>x))return 2;
 int frame=0;W total=0,visited=0,passed=0;int maxrank=0,maxclass=0;
 while(true){
  array<int,16> ab;if(!(f>>ab[0]))break;for(int j=1;j<16;j++)if(!(f>>ab[j]))return 2;
  array<W,14> s;array<W,2> norm;for(auto&x:s)if(!(f>>x))return 2;for(auto&x:norm)if(!(f>>x))return 2;
  Basis B,E;B.add(~W(0));for(W x:s)B.add(x);for(W x:norm)B.add(x);E=B;for(W x:target)E.add(x);int rank=E.rank-B.rank;if(rank!=6)return 3;Lut LB(B),LE(E);
  vector<W> left(1<<14);for(int m=1;m<(1<<14);m++)left[m]=left[m&(m-1)]^s[__builtin_ctz(m)];
  unordered_map<W,vector<Prod>> cls;cls.reserve(50000);
  for(unsigned m=1;m<(1<<14);m++){for(unsigned j=1;j<=3;j++){
    total++;W z=left[m]&((j&1?norm[0]:0)^(j&2?norm[1]:0)),r=LB.r(z),u=LE.r(z);if(!r)continue;
    auto&v=cls[u];bool has=false;for(auto&p:v)if(p.r==r){has=true;break;}if(!has)v.push_back({r,z,m,j});
  }}
  if(cls.count(0)&&!cls[0].empty())return 5;vector<W> multi;
  for(auto&[u,v]:cls){maxclass=max(maxclass,int(v.size()));if(v.size()>1)multi.push_back(u);}
  // All two-dimensional residual spaces need at least eight independent
  // products, hence >=8 distinct products across three nonzero classes.
  // Maximum class size 3 implies at least two classes of multiplicity >1.
  if(maxclass>3){cerr<<"unexpected maxclass "<<maxclass<<" need general enumeration\n";return 6;}
  sort(multi.begin(),multi.end());
  for(size_t a=0;a<multi.size();a++)for(size_t b=a+1;b<multi.size();b++){
    W r=multi[a],s0=multi[b],z=r^s0;
    // duplicates are harmless but avoid if smaller two classes are multi
    auto iz=cls.find(z);if(iz==cls.end())continue;
    auto&v=cls[r];auto&w=cls[s0];auto&x=iz->second;
    if(v.size()+w.size()+x.size()<8)continue;
    visited++;if(x.size()>1 && z<s0)continue;passed++;
    Basis Q;vector<Prod> chosen;
    for(auto refs:{&v,&w,&x})for(auto&p:*refs){int prev=Q.rank;Q.add(p.r);if(Q.rank>prev)chosen.push_back(p);}
    maxrank=max(maxrank,Q.rank);
    if(Q.rank!=8)continue;
    Basis F=B;for(auto&p:chosen)F.add(p.z);bool ok=true;for(W t:target)if(F.reduce(t))ok=false;
    if(ok){
      o<<"WIN "<<frame<<" "<<chosen.size();for(auto&p:chosen)o<<" "<<p.m<<" "<<p.j<<" "<<p.z;o<<"\n";
      cerr<<"winner "<<frame<<" tested "<<total<<" visited "<<visited<<" passed "<<passed<<"\n";return 0;
    }
  }
  frame++;if(frame%100==0)cerr<<"progress "<<frame<<" products "<<total<<" spans "<<passed<<" maxrank "<<maxrank<<" maxclass "<<maxclass<<"\n";
 }
 cerr<<"frames="<<frame<<" products="<<total<<" visited="<<visited<<" spans="<<passed<<" maxrank="<<maxrank<<" maxclass="<<maxclass<<"\n";
}
