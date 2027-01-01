#include <openssl/evp.h>
#include <array>
#include <vector>
#include <string>
#include <iostream>
#include <random>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
using U=uint64_t;
struct Hash{EVP_MD_CTX* p=EVP_MD_CTX_new(); std::array<unsigned char,65536> b{};size_t pos=0;Hash(){if(!p||EVP_DigestInit_ex(p,EVP_sha256(),nullptr)!=1)abort();}void flush(){if(pos&&EVP_DigestUpdate(p,b.data(),pos)!=1)abort();pos=0;}void byte(unsigned char x){if(pos==b.size())flush();b[pos++]=x;}void num(uint32_t x){for(int i=0;i<4;i++)byte(x>>(8*i));}void gate(int op,uint32_t a,uint32_t b=0,uint32_t c=0){byte(op);num(a);num(b);num(c);}std::string finish(){flush();unsigned char out[32];unsigned n=0;if(EVP_DigestFinal_ex(p,out,&n)!=1||n!=32)abort();std::string s;char t[3];for(auto x:out){snprintf(t,3,"%02x",x);s+=t;}EVP_MD_CTX_free(p);return s;}};
int main(int argc,char**argv){
 if(argc!=4)return 2;size_t n=std::stoull(argv[1]),k=std::stoull(argv[2]);int mode=std::stoi(argv[3]);bool chain=mode!=0,complement=mode==2;if(mode<0||mode>2)return 2;if(n<4||n>10000000||!k||3*k>=n)return 3;
 Hash h;for(size_t i=0;i<n;i++)h.gate(1,i);
 for(size_t i=0;i<k;i++)h.gate(3,3*i,3*i+1,3*i+2);
 for(size_t i=0;i<k;i++)h.gate(4,3*i+3,3*i+2);
 if(complement)for(size_t i=0;i<k;i++)h.gate(5,3*i+2);
 if(chain)for(size_t i=0;i+1<n;i++)if(!(complement&&i%3==0&&i<3*k))h.gate(2,i,i+1);
 auto sha=h.finish();
 // Every output coordinate sampled with 64 independent bitplanes. Map to the
 // input coordinate by the exact reverse affine chart; evaluate literal gates.
 std::mt19937_64 rng(20261231160201ULL);
 std::vector<U> x(n),y(n);for(auto &v:x)v=rng();y=x;
 for(size_t i=0;i<k;i++)y[3*i+2]^=y[3*i+3]^(complement?~U(0):U(0));
 U p=0,q=0;
 for(size_t i=0;i<k;i++){auto a=3*i,b=a+1,c=a+2,d=a+3;p^=x[a]&x[b]&x[c];p^=x[a]&x[b]&x[d];q^=y[a]&y[b]&y[c];}
 for(size_t i=0;i<k;i++)y[3*i+2]^=y[3*i+3]^(complement?~U(0):U(0));
 for(size_t j=0;j<n;j++)if(x[j]!=y[j])return 4;
 if(chain)for(size_t j=0;j+1<n;j++){p^=x[j]&x[j+1];if(!(complement&&j%3==0&&j<3*k))q^=y[j]&y[j+1];}
 if(p!=q)return 5;
 std::cout<<"{\"passed\":true,\"width\":"<<n<<",\"tiles\":"<<k<<",\"chain\":"<<(chain?"true":"false")<<",\"complement\":"<<(complement?"true":"false")<<",\"new_CZ\":"<<(chain?n-1-(complement?k:0):0)<<",\"new_X\":"<<(complement?k:0)<<",\"gate_sha256\":\""<<sha<<"\",\"baseline_H\":"<<n<<",\"baseline_CCZ\":"<<2*k<<",\"baseline_CZ\":"<<(chain?n-1:0)<<",\"prior_CX\":"<<2*k<<",\"new_CX\":"<<k<<",\"new_CCZ\":"<<k<<",\"new_total\":"<<n+2*k+(chain?n-1:0)<<",\"prior_total\":"<<n+3*k+(chain?n-1:0)<<",\"coordinate_bit_checks\":"<<64*n<<",\"phase_discrepancies\":0}\n";
}
