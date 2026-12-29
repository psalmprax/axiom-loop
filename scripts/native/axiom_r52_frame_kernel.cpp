#include <set>
// Exhaustive factor-kernel search over all rank-eight adjugate frames.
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
 if(argc!=5)return 1;ifstream f(argv[1]),t(argv[2]),old(argv[3]);ofstream o(argv[4]);array<W,6> target;for(W&x:target)if(!(t>>x))return 2;array<W,9> incumbent;for(W&x:incumbent)if(!(old>>x))return 2;
 int frame=0;W total=0,spaces=0;int maxrank=0;
 while(true){
  array<int,16> ab;if(!(f>>ab[0]))break;for(int j=1;j<16;j++)if(!(f>>ab[j]))return 2;
  array<W,16> s;for(auto&x:s)if(!(f>>x))return 2;
  Basis B,E,S;B.add(~W(0));for(W x:s)B.add(x);E=B;for(W x:target)E.add(x);int rank=E.rank-B.rank;if(rank!=6)return 3;Lut LB(B);
  Basis R;for(W x:incumbent)R.add(E.reduce(x));vector<W> rdirs;for(auto x:R.b)if(x)rdirs.push_back(x);if(rdirs.size()!=3)return 5;
  vector<W> rv(8);for(int m=1;m<8;m++)rv[m]=rv[m&(m-1)]^rdirs[__builtin_ctz(m)];
  set<array<W,3>> spans;
  for(int i=1;i<8;i++)for(int j=i+1;j<8;j++){array<W,3> a{rv[i],rv[j],rv[i^j]};sort(a.begin(),a.end());spans.insert(a);}
  vector<W> left(1<<16);for(int m=1;m<(1<<16);m++)left[m]=left[m&(m-1)]^s[__builtin_ctz(m)];
  vector<int> tries;for(int m=1;m<(1<<16);m++)if(__builtin_popcount(m)<=2||m<64)tries.push_back(m);
  for(auto span:spans){
   spaces++;Basis F=E;F.add(span[0]);F.add(span[1]);Lut LF(F);Basis S;vector<array<W,3>> chosen;
   for(int m:tries){
    total++;W a=left[m];array<W,64> b{};array<unsigned,64> mask{};
    for(int j=0;j<16;j++){
     W product=a&s[j],w=LF.r(product);unsigned u=1u<<j;
     while(w){int k=63-__builtin_clzll(w);if(!b[k]){b[k]=w;mask[k]=u;break;}w^=b[k];u^=mask[k];}
     if(w)continue;
     W z=a&left[u],r=LB.r(z);int before=S.rank;S.add(r);if(S.rank>before)chosen.push_back({W(m),W(u),z});
    }
    if(S.rank==8)break;
   }
   maxrank=max(maxrank,S.rank);
   if(S.rank==8){Basis V=B;for(auto p:chosen)V.add(p[2]);bool ok=true;for(W n:target)if(V.reduce(n))ok=false;
     if(ok){o<<"WIN "<<frame<<" "<<chosen.size();for(auto p:chosen)o<<" "<<p[0]<<" "<<p[1]<<" "<<p[2];o<<"\n";cerr<<"win frame="<<frame<<" spaces="<<spaces<<" tested="<<total<<"\n";return 0;}
   }
  }
  frame++;if(frame%100==0)cerr<<"progress "<<frame<<" total "<<total<<" maxrank "<<maxrank<<"\n";
 }
 cerr<<"frames="<<frame<<" spaces="<<spaces<<" tested="<<total<<" maxrank="<<maxrank<<"\n";
}
