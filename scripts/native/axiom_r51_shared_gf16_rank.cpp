// R51 exact GF16 shared-scalar module rank search; two RHS words.
// Matrix slices are 8x8; all mutations lie in the kernel of input-mask map.
#include <array>
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
#include <cmath>
using U=uint64_t;using A=std::array<U,15>;
int mul(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&16)a^=19;}return z;}
int rank(U m){unsigned b[8]={};int r=0;for(int i=0;i<8;i++){unsigned v=(m>>(8*i))&255;while(v){int j=31-__builtin_clz(v);if(!b[j]){b[j]=v;r++;break;}v^=b[j];}}return r;}
U outer(int l,int r){U m=0;for(int j=0;j<8;j++)if(l>>j&1)m|=U(r)<<(j*8);return m;}
int cost(const A&a){int z=0;for(auto m:a)z+=rank(m);return z;}
void verify(const A&a){for(int i=0;i<4;i++){U want=0;for(int k=0;k<2;k++)for(int j=0;j<4;j++){int t=mul(1<<i,1<<j);for(int h=0;h<4;h++)if(t>>h&1)want|=1ull<<((4*k+h)*8+4*k+j);}U v=0;for(int l=1;l<16;l++)if(l>>i&1)v^=a[l-1];if(v!=want)throw 1;}}
int main(int argc,char**argv){int rounds=argc>1?atoi(argv[1]):100;int steps=argc>2?atoi(argv[2]):100000;std::mt19937_64 rng(argc>3?atoll(argv[3]):51019);A initial{};int l,r,w;while(std::cin>>l>>r>>w){if(l<=0||l>=16||r<=0||r>=16||w<=0||w>=16)return 1;for(int k=0;k<2;k++)initial[l-1]^=outer(w<<(4*k),r<<(4*k));}verify(initial);int init=cost(initial),best=init;A champion=initial;std::vector<int> valid;for(int s=1;s<(1<<15);s++){int x=0;for(int l=1;l<16;l++)if(s>>(l-1)&1)x^=l;if(!x&&__builtin_popcount(s)<=5)valid.push_back(s);}
 for(int r=0;r<rounds;r++){A a=champion;int cur=best;for(int s=0;s<steps;s++){int mask=valid[rng()%valid.size()];U delta=outer(1+rng()%255,1+rng()%255);A b=a;int change=0;for(int k=0;k<15;k++)if(mask>>k&1){b[k]^=delta;change+=rank(b[k])-rank(a[k]);}double t=1.5*(1.0-double(s)/steps)+.03;if(change<=0||std::generate_canonical<double,53>(rng)<std::exp(-change/t)){a=b;cur+=change;if(cur<best){verify(a);best=cur;champion=a;std::cerr<<"rank "<<best<<" round "<<r<<" step "<<s<<"\n";}}}if(r%10==0)std::cerr<<"progress "<<r<<" best "<<best<<"\n";}
 verify(champion);std::cout<<"{\"baseline_rank\":"<<init<<",\"best_rank\":"<<best<<",\"rounds\":"<<rounds<<",\"steps\":"<<steps<<",\"matrix_slices\":[";for(int i=0;i<15;i++)std::cout<<(i?",":"")<<champion[i];std::cout<<"],\"exact_slice_check\":true}\n";
}
