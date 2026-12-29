// R51 shared-scalar module tensor: exact rank minimization across the seven
// nonzero GF(2)^3 input forms. Every mutation preserves all three matrix slices.
// This is a heuristic upper-bound search, not an unrestricted lower bound.
#include <array>
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
#include <cmath>
using U=uint64_t;using A=std::array<U,7>;
int mul(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&8)a^=11;}return z;}
int rank(U m,int n){unsigned b[8]={};int r=0;for(int i=0;i<n;i++){unsigned v=(m>>(n*i))&((1u<<n)-1);while(v){int j=31-__builtin_clz(v);if(!b[j]){b[j]=v;r++;break;}v^=b[j];}}return r;}
U outer(int l,int r,int n){U m=0;for(int j=0;j<n;j++)if(l>>j&1)m|=U(r)<<(j*n);return m;}
int cost(const A&a,int n){int z=0;for(auto m:a)z+=rank(m,n);return z;}
void verify(const A&a,int n){for(int i=0;i<3;i++){U want=0;for(int k=0;k<n/3;k++)for(int j=0;j<3;j++){int t=mul(1<<i,1<<j);for(int h=0;h<3;h++)if(t>>h&1)want|=1ull<<((3*k+h)*n+3*k+j);}U v=0;for(int l=1;l<8;l++)if(l>>i&1)v^=a[l-1];if(v!=want)throw 1;}}
int main(int argc,char**argv){int n=6;int rounds=argc>1?atoi(argv[1]):100;int steps=argc>2?atoi(argv[2]):100000;std::mt19937_64 rng(argc>3?atoll(argv[3]):51017);A initial{};for(int i=0;i<3;i++){int w=mul(1<<i,1<<i);for(int j=0;j<3;j++)if(i!=j)w^=mul(1<<i,1<<j);for(int k=0;k<n/3;k++)initial[(1<<i)-1]^=outer(w<<(3*k),1<<(i+3*k),n);}for(int i=0;i<3;i++)for(int j=i+1;j<3;j++){int l=(1<<i)|(1<<j),w=mul(1<<i,1<<j);for(int k=0;k<n/3;k++)initial[l-1]^=outer(w<<(3*k),l<<(3*k),n);}verify(initial,n);int init=cost(initial,n),best=init;A champion=initial;std::vector<int> valid;for(int s=1;s<128;s++){int x=0;for(int l=1;l<8;l++)if(s>>(l-1)&1)x^=l;if(!x)valid.push_back(s);}std::vector<U> moves;for(int a=1;a<64;a++)for(int b=1;b<64;b++)moves.push_back(outer(a,b,n));
 for(int r=0;r<rounds;r++){A a=champion;int cur=best;for(int s=0;s<steps;s++){int mask=valid[rng()%valid.size()];U delta=moves[rng()%moves.size()];A b=a;int change=0;for(int k=0;k<7;k++)if(mask>>k&1){b[k]^=delta;change+=rank(b[k],n)-rank(a[k],n);}double t=1.5*(1.0-double(s)/steps)+.03;if(change<=0||std::generate_canonical<double,53>(rng)<std::exp(-change/t)){a=b;cur+=change;if(cur<best){verify(a,n);best=cur;champion=a;std::cerr<<"rank "<<best<<" round "<<r<<" step "<<s<<"\n";}}}if(r%10==0)std::cerr<<"progress "<<r<<" best "<<best<<"\n";}
 verify(champion,n);std::cout<<"{\"baseline_rank\":"<<init<<",\"best_rank\":"<<best<<",\"rounds\":"<<rounds<<",\"steps\":"<<steps<<",\"matrix_slices\":[";for(int i=0;i<7;i++)std::cout<<(i?",":"")<<champion[i];std::cout<<"],\"exact_slice_check\":true}\n";
}
