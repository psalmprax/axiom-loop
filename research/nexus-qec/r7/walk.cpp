// Exact scaled nonbacktracking walk upper recurrence. Linux GCC/Clang uint128.
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <vector>
#include <string>
#include <algorithm>
#include <stdexcept>
using U=__uint128_t;
using I=uint64_t;
const U A=U(10000000000000000ULL)*U(10000000000000000ULL);
const I S=1000000000;
const U MAX=~U(0);
U add(U a,U b){if(MAX-a<b)throw std::runtime_error("overflow");return a+b;}
U product(U a,I b){if(b&&a>MAX/b)throw std::runtime_error("overflow");return a*b;}
U scaled(U x,I y,I d){return add(product(x/d,y),(product(x%d,y)+d-1)/d);}
std::string str(U x){if(!x)return "0";std::string s;while(x){s.push_back('0'+x%10);x/=10;}std::reverse(s.begin(),s.end());return s;}
I read(std::ifstream &f){I x;if(!f.read(reinterpret_cast<char*>(&x),8))throw std::runtime_error("truncated");return x;}
int main(int argc,char **argv){
 try {
 if(argc!=3)throw std::runtime_error("usage input steps");
 std::ifstream f(argv[1],std::ios::binary);
 I n=read(f),m=read(f),K=std::stoull(argv[2]);
 if(!n||!m||m%2||!K||K>4096)throw std::runtime_error("domain");
 std::vector<I> u(m),w(m),rows(n);
 std::vector<unsigned char> a(n),z(n);
 for(I i=0;i<n;++i){I flags=read(f);if(flags>2)throw std::runtime_error("flags");a[i]=flags==1;z[i]=flags==2;}
 for(I i=0;i<m;i+=2){I x=read(f),y=read(f),v=read(f);if(x>=n||y>=n||x==y||!v||v>=S)throw std::runtime_error("edge");u[i]=x;u[i+1]=y;w[i]=w[i+1]=v;rows[x]+=v;rows[y]+=v;}
 I r=0;for(I i=0;i<m;++i)r=std::max(r,rows[u[i^1]]-w[i]);
 if(!r||r>=S)throw std::runtime_error("no contraction");
 std::vector<U> mass(m),sums(n);
 for(I i=0;i<m;++i)if(a[u[i]])mass[i]=scaled(A,w[i],S);
 std::cout<<r<<" "<<str(A)<<"\n";
 for(I step=1;step<=K;++step){
   U term=0,front=0;
   for(I i=0;i<m;++i){front=add(front,mass[i]);if(z[u[i^1]])term=add(term,mass[i]);}
   std::cout<<str(term)<<" "<<str(front)<<"\n";
   if(step==K)break;
   std::fill(sums.begin(),sums.end(),U(0));
   for(I i=0;i<m;++i)sums[u[i^1]]=add(sums[u[i^1]],mass[i]);
   // In-place safe only with previous arc masses retained.
   for(I i=0;i<m;i+=2){
     U p=mass[i],q=mass[i+1];
     if(sums[u[i]]<q||sums[u[i+1]]<p)throw std::runtime_error("negative");
     mass[i]=scaled(sums[u[i]]-q,w[i],r);
     mass[i+1]=scaled(sums[u[i+1]]-p,w[i+1],r);
   }
 }
 } catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
