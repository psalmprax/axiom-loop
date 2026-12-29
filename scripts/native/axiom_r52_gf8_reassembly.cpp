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
 if(argc!=3)return 1;ifstream f(argv[1]);ofstream o(argv[2]);
 array<W,15>s;array<W,6> target,rd;for(W&x:s)if(!(f>>x))return 2;for(W&x:target)if(!(f>>x))return 2;for(W&x:rd)if(!(f>>x))return 2;
 Basis B,E;B.add(~W(0));for(W x:s)B.add(x);E=B;for(W x:target)E.add(x);if(E.rank-B.rank!=6)return 3;Lut LB(B);
 vector<W> left(1<<15);for(int m=1;m<(1<<15);m++)left[m]=left[m&(m-1)]^s[__builtin_ctz(m)];
 vector<W> res(64);for(int m=1;m<64;m++)res[m]=res[m&(m-1)]^rd[__builtin_ctz(m)];
 set<vector<int>> frames;
 for(int a=1;a<64;a++)for(int b=a+1;b<64;b++){
   vector<int> v;for(int m=1;m<64;m++)if(!__builtin_parity(a&m)&&!__builtin_parity(b&m))v.push_back(m);
   if(v.size()!=15)return 4;frames.insert(v);
 }
 if(frames.size()!=651)return 5;W tested=0;int frame=0,maxrank=0;
 for(auto&vs:frames){
   Basis F=E;for(int m:vs)F.add(res[m]);if(F.rank-E.rank!=4)return 6;Lut LF(F);Basis S;vector<array<W,3>> chosen;
   for(int m=1;m<(1<<15);m++){
    tested++;W a=left[m];array<W,64> b{};array<unsigned,64> mask{};
    for(int j=0;j<15;j++){
      W product=a&s[j],w=LF.r(product);unsigned u=1u<<j;
      while(w){int k=63-__builtin_clzll(w);if(!b[k]){b[k]=w;mask[k]=u;break;}w^=b[k];u^=mask[k];}
      if(w)continue;
      W z=a&left[u],r=LB.r(z);int before=S.rank;S.add(r);if(S.rank>before)chosen.push_back({W(m),W(u),z});
    }
    if(S.rank==10)break;
   }
   maxrank=max(maxrank,S.rank);Basis V=B;for(auto p:chosen)V.add(p[2]);bool ok=true;for(W n:target)if(V.reduce(n))ok=false;
   if(ok&&chosen.size()<=10){o<<"WIN "<<frame<<" "<<chosen.size();for(auto p:chosen)o<<" "<<p[0]<<" "<<p[1]<<" "<<p[2];o<<"\n";cerr<<"win frame="<<frame<<" tested="<<tested<<" rank="<<S.rank<<"\n";return 0;}
   frame++;if(frame%100==0)cerr<<"progress "<<frame<<" tested "<<tested<<" maxrank "<<maxrank<<"\n";
 }
 cerr<<"frames="<<frame<<" tested="<<tested<<" maxrank="<<maxrank<<"\n";
}
