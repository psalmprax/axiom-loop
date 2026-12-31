#include <gmpxx.h>
#include <cstdint>
#include <vector>
#include <cstring>
#include <stdexcept>
#include <string>
#include <limits>
#include <iostream>
using I=mpz_class;
using U=uint64_t;
struct Term {U i,j,f;};
struct Tri {U i,j,k,f,last,wrap;};
struct Quad {U i,l,f,g;};
extern "C" int transfer(U n,U m,const U* uv,const U* w,const U* a,const U* z,const U* co,U nc,const U* triangles,U nt,const U* quads,U nq,U K,char* out,U cap){
 try {
 constexpr U S=1000000000ULL,D=S*S;
 const I A=I("10000000000000000000000000000000000000000");
 if(K<2||K%2||m%2)throw std::runtime_error("domain");
 std::vector<I> mass(m),start(m),mass2(m),mw(m),num(m),sums(n);
 I paths=0;
 for(U i=0;i<m;i++){if(uv[i]>=n||w[i]>=S)throw std::runtime_error("edge"); if(a[uv[i]])mass[i]=A;if(z[uv[i^1]])paths+=(mass[i]*w[i]+S-1)/S;}
 start=mass;
 for(U k=2;k<=K;k++){
  std::fill(sums.begin(),sums.end(),I(0));
  if(k%2==0){
   for(U i=0;i<m;i++){mw[i]=mass[i]*w[i];sums[uv[i^1]]+=mw[i];}
   for(U j=0;j<m;j++)num[j]=(sums[uv[j]]-mw[j^1])*w[j];
   for(U t=0;t<nc;t++){
    const U *p=co+3*t;
    num[p[1]]-=mass[p[0]]*p[2];
   }
   if(k%4==0){
    for(U t=0;t<nt;t++){
     const U *p=triangles+6*t;
     I overlap=start[p[2]]*p[5]/D;
     I sec=mass2[p[0]]-overlap;if(sec<0)throw std::runtime_error("negative overlap");
     num[p[2]]-=sec*p[4];
    }
    for(U t=0;t<nq;t++){
     const U *p=quads+4*t;
     num[p[1]]-=(start[p[0]]*p[2]/D)*p[3];
    }
   }
   for(U j=0;j<m;j++){if(num[j]<0)throw std::runtime_error("negative even mass");mass[j]=(num[j]+D-1)/D;if(z[uv[j^1]])paths+=mass[j];}
   if(k%4==2)mass2=mass;
  }else{
   for(U i=0;i<m;i++)sums[uv[i^1]]+=mass[i];
   for(U j=0;j<m;j++)num[j]=sums[uv[j]]-mass[j^1];
   if(k%4==3){
    for(U t=0;t<nt;t++){
     const U *p=triangles+6*t;
     num[p[2]]-=start[p[0]]*p[3]/D;
    }
   }
   for(auto &x:num)if(x<0)throw std::runtime_error("negative odd mass");mass.swap(num);if(k%4==1)start=mass;
   for(U j=0;j<m;j++)if(z[uv[j^1]])paths+=(mass[j]*w[j]+S-1)/S;
  }
 }
 I frontier=0;for(auto &x:mass)frontier+=x;
 std::string result=paths.get_str()+" "+frontier.get_str();
 if(result.size()+1>cap)throw std::runtime_error("out cap");
 std::memcpy(out,result.c_str(),result.size()+1);return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
struct PairState{U i,j,f,excl;};
extern "C" int transfer_global(U n,U m,const U* uv,const U* w,const U* a,const U* z,const U* co,U nc,const U* triangles,U nt,const U* quads,U nq,U K,char* out,U cap){
 try{
 constexpr U S=1000000000ULL,D=S*S,NO=std::numeric_limits<U>::max();
 const I A=I("10000000000000000000000000000000000000000");
 std::vector<std::vector<U>> adj(n);
 for(U i=0;i<m;i++)adj[uv[i]].push_back(i);
 std::vector<U> ptr(m+1);
 std::vector<PairState> ps;ps.reserve(m*10);
 for(U i=0;i<m;i++){
  ptr[i]=ps.size();
  for(U j:adj[uv[i^1]])if(j!=(i^1))ps.push_back({i,j,w[i]*w[j],NO});
 }ptr[m]=ps.size();
 auto idx=[&](U i,U j)->U{for(U k=ptr[i];k<ptr[i+1];k++)if(ps[k].j==j)return k;throw std::runtime_error("missing pair");};
 for(U t=0;t<nc;t++){
  const U*p=co+3*t;U k=idx(p[0],p[1]);if(ps[k].f<p[2])throw std::runtime_error("factor correction");ps[k].f-=p[2];
 }
 for(U t=0;t<nt;t++){
  const U*p=triangles+6*t;U k=idx(p[1],p[2]);if(ps[k].excl!=NO)throw std::runtime_error("duplicated triangle");ps[k].excl=idx(p[0],p[1]);
 }
 std::vector<std::pair<U,U>> qs;qs.reserve(nq);
 for(U t=0;t<nq;t++){
  const U*p=quads+4*t;qs.emplace_back(idx(p[0],p[1]),idx(p[2],p[3]));
 }
 const U N=ps.size();
 std::vector<I> mass(N),mass2(N),num(N),sums(m);
 I paths=0;
 for(U i=0;i<m;i++)if(a[uv[i]]&&z[uv[i^1]])paths+=(A*w[i]+S-1)/S;
 for(U k=0;k<N;k++){
  auto p=ps[k];if(a[uv[p.i]])mass[k]=(A*p.f+D-1)/D;
  if(z[uv[p.j^1]])paths+=mass[k];
 }
 mass2=mass;
 for(U k=3;k<=K;k++){
  std::fill(sums.begin(),sums.end(),I(0));
  for(U t=0;t<N;t++)sums[ps[t].j]+=mass[t];
  for(U t=0;t<N;t++){
   const auto p=ps[t];num[t]=sums[p.i];
   if(p.excl!=NO)num[t]-=mass[p.excl];
   if(num[t]<0)throw std::runtime_error("negative before weight");
   if(k%2==0)num[t]*=p.f;
  }
  if(k%4==0){
   // k-2 pair mass is the exact rounded state immediately after
   // first pair. Each quadrangle is disjoint from global triangle
   // exclusions. No previous quad removal overlaps inside this block.
   for(auto q:qs)num[q.second]-=mass2[q.first]*ps[q.second].f;
  }
  for(U t=0;t<N;t++){
   if(num[t]<0)throw std::runtime_error("negative quad mass");
   if(k%2==0)mass[t]=(num[t]+D-1)/D;else mass[t]=num[t];
   if(z[uv[ps[t].j^1]])paths+=k%2==0?mass[t]:I((mass[t]*w[ps[t].j]+S-1)/S);
  }
  if(k%4==2)mass2=mass;
 }
 I frontier=0;for(auto &x:mass)frontier+=x;
 std::string result=paths.get_str()+" "+frontier.get_str()+" "+std::to_string(N);
 if(result.size()+1>cap)throw std::runtime_error("out cap");
 std::memcpy(out,result.c_str(),result.size()+1);return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
