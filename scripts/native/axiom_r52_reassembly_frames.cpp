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

int main(int argc,char**argv){
 if(argc!=4)return 1;ifstream f(argv[1]),t(argv[2]);ofstream o(argv[3]);array<W,6> target;for(W&x:target)if(!(t>>x))return 2;
 int frame=0;W total=0;int maxrank=0;
 while(true){
  array<int,16> ab;if(!(f>>ab[0]))break;for(int j=1;j<16;j++)if(!(f>>ab[j]))return 2;
  array<W,14> s;array<W,2> norm;for(auto&x:s)if(!(f>>x))return 2;for(auto&x:norm)if(!(f>>x))return 2;
  Basis B,E,S;B.add(~W(0));for(W x:s)B.add(x);for(W x:norm)B.add(x);E=B;for(W x:target)E.add(x);int rank=E.rank-B.rank;if(rank!=6)return 3;Lut LB(B),LE(E);
  vector<W> left(1<<14);for(int m=1;m<(1<<14);m++)left[m]=left[m&(m-1)]^s[__builtin_ctz(m)];
  vector<array<W,3>> chosen;
  for(int m=1;m<(1<<14);m++){
   total++;W a=left[m];for(int j=1;j<=3;j++){
    W r=(j&1?norm[0]:0)^(j&2?norm[1]:0);W z=a&r;
    if(LE.r(z))continue;
    int before=S.rank;S.add(LB.r(z));if(S.rank>before)chosen.push_back({W(m),W(j),z});
   }
   if(S.rank==rank)break;
  }
  maxrank=max(maxrank,S.rank);
  if(S.rank){o<<frame<<" "<<S.rank;for(auto x:chosen)o<<" "<<x[0]<<" "<<x[1]<<" "<<x[2];o<<"\n";}
  if(S.rank==rank){Basis V=B;for(auto x:chosen)V.add(x[2]);for(W n:target)if(V.reduce(n))return 4;}
  frame++;if(frame%100==0)cerr<<"progress "<<frame<<" total "<<total<<" maxrank "<<maxrank<<"\n";
 }
 cerr<<"frames="<<frame<<" tested_lefts="<<total<<" tested_products="<<total*3<<" maxrank="<<maxrank<<"\n";
}
