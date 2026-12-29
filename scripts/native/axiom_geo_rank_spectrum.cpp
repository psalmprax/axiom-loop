// Exact matrix-rank spectrum of a binary tensor's output-functional slices.
// Enumerate entire 2^m space by Gray code; no random fingerprint or samples.
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
using W=uint64_t;
int rank12(const array<uint16_t,12>&in){
 array<uint16_t,12>r=in;int k=0;
 for(int j=11;j>=0;j--){
  int i=k;while(i<12&&!(r[i]>>j&1))i++;if(i==12)continue;
  swap(r[i],r[k]);uint16_t v=r[k];for(int t=k+1;t<12;t++)if(r[t]>>j&1)r[t]^=v;k++;if(k==12)break;
 }
 return k;
}
int main(int argc,char**argv){
 if(argc!=3)return 1;ifstream f(argv[1]);ofstream o(argv[2]);int m,n;if(!(f>>m>>n)||n!=12||m<1||m>24)return 2;
 vector<array<uint16_t,12>>s(m);for(auto&v:s)for(auto&r:v){unsigned x;if(!(f>>x)||x>=4096)return 2;r=x;}
 array<W,13>hist{};array<uint16_t,12>mat{};unsigned last=0;
 for(unsigned i=0;i<(1u<<m);i++){unsigned gray=i^(i>>1);if(i){unsigned j=__builtin_ctz(gray^last);for(int k=0;k<12;k++)mat[k]^=s[j][k];}last=gray;
  int r=rank12(mat);hist[r]++;if(r==12)o<<gray<<"\n";
 }
 cerr<<"vectors="<<(1u<<m)<<" ranks";for(int i=0;i<=12;i++)if(hist[i])cerr<<" "<<i<<":"<<hist[i];cerr<<"\n";
}
