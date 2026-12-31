// Native algebraic BCH bounded-distance decoder for destructive endpoint memory.
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using U=unsigned;using W=uint64_t;
struct Code {
 U n,k,t,m,p;std::vector<U> exp,log;std::vector<std::vector<U>> lx,lz;
 explicit Code(const std::string& path){std::ifstream f(path);f>>n>>k>>t>>m>>p;assert(f&&n==(1u<<m)-1); exp.resize(2*n);log.assign(n+1,n+1); U x=1;for(U i=0;i<n;++i){assert(x>0&&x<=n&&log[x]>n);exp[i]=exp[i+n]=x;log[x]=i;x<<=1;if(x>>m)x^=p;}assert(x==1);lx.resize(n);lz.resize(n);for(auto* a:{&lx,&lz})for(auto& b:*a){U s;f>>s;assert(s<=k);b.resize(s);for(auto& v:b){f>>v;assert(v<k);}}assert(f);}
 U mul(U a,U b)const{return a&&b?exp[log[a]+log[b]]:0;}
 U div(U a,U b)const{assert(b);return a?exp[log[a]+n-log[b]]:0;}
 std::vector<U> syn(const std::vector<U>& e)const{std::vector<U>s(2*t);for(U j=1;j<=2*t;++j){U x=0;for(U v:e)x^=exp[(v*j)%n];s[j-1]=x;}return s;}
 bool repair(const std::vector<U>&s,std::vector<U>&corr)const{
  corr.clear();if(std::all_of(s.begin(),s.end(),[](U v){return v==0;}))return true;
  std::vector<U>C(2*t+1),B(2*t+1);C[0]=B[0]=1;U L=0,gap=1,b=1;
  for(U j=0;j<2*t;++j){U d=s[j];for(U i=1;i<=L;++i)d^=mul(C[i],s[j-i]);if(!d){++gap;continue;}auto old=C;U f=div(d,b);for(U i=0;i+gap<C.size();++i)C[i+gap]^=mul(f,B[i]);if(2*L<=j){L=j+1-L;B=std::move(old);b=d;gap=1;}else ++gap;}
  if(L==0||L>t)return false;
  for(U i=0;i<n;++i){U z=exp[(n-i)%n],v=C[L];for(int j=int(L)-1;j>=0;--j)v=mul(v,z)^C[j];if(!v)corr.push_back(i);}
  bool ok=corr.size()==L&&syn(corr)==s;if(!ok)corr.clear();return ok;
 }
};
struct Stats{W blocks=0,nonzero=0,miss=0,errors=0,output=0;};
std::vector<uint8_t> level(const Code& c,const std::vector<uint8_t>&in,W lane,bool xbasis,Stats&st){
 assert(in.size()%(c.n*lane)==0);W groups=in.size()/(c.n*lane);std::vector<uint8_t>out(groups*lane*c.k);auto&obs=xbasis?c.lx:c.lz;
 std::vector<U>err,corr,res;err.reserve(c.n);corr.reserve(c.t);res.reserve(c.n);
 for(W g=0;g<groups;++g)for(W j=0;j<lane;++j){++st.blocks;err.clear();for(U i=0;i<c.n;++i)if(in[(g*c.n+i)*lane+j])err.push_back(i);if(err.empty())continue;++st.nonzero;
  bool ok=c.repair(c.syn(err),corr);if(!ok)++st.miss;res.clear();std::set_symmetric_difference(err.begin(),err.end(),corr.begin(),corr.end(),std::back_inserter(res));if(res.empty())continue;
  auto* dst=out.data()+(g*lane+j)*c.k;for(U i:res)for(U v:obs[i])dst[v]^=1;for(U i=0;i<c.k;++i)st.errors+=dst[i];
 }st.output+=out.size();return out;
}
int main(int argc,char**argv){assert(argc==7);std::string dir=argv[1],mode=argv[2],basis=argv[3];W threshold=std::stoull(argv[4]),seed=std::stoull(argv[5]);std::string manifest=argv[6];assert(basis=="x"||basis=="z");std::ifstream cfg(manifest);assert(cfg);U tiles;cfg>>tiles;std::mt19937_64 rng(seed);W total_data=0,total_capacity=0,target=0,raw=0,errs=0,padded=0,corrected=0,adverse=0;std::string rows;auto begin=std::chrono::steady_clock::now();
 for(U b=0;b<tiles;++b){U l;W want;cfg>>l>>want;assert(l>0&&cfg);std::vector<Code>cs;for(U i=0;i<l;++i){std::string tag;cfg>>tag;cs.emplace_back(dir+"/"+tag+"-decoder.txt");}W n=1,k=1;for(auto&c:cs){n*=c.n;k*=c.k;}
  if(mode=="test"){for(auto&c:cs)for(U w=0;w<=c.t+2;++w)for(U it=0;it<100;++it){std::vector<U>e,co;while(e.size()<w){U q=rng()%c.n;if(std::find(e.begin(),e.end(),q)==e.end())e.push_back(q);}std::sort(e.begin(),e.end());bool ok=c.repair(c.syn(e),co);if(w<=c.t){assert(ok&&e==co);++corrected;}else{assert(!ok||co!=e);++adverse;}}continue;}
  assert(mode=="run"&&want<=k);std::vector<Stats>st(cs.size());std::vector<uint8_t>a(n);W raw_tile=0,err_tile=0,pad_tile=0;for(auto&v:a){v=rng()<threshold;raw_tile+=v;}W lane=1;for(U i=0;i<cs.size();++i){a=level(cs[i],a,lane,basis=="x",st[i]);lane*=cs[i].k;}assert(a.size()==k);for(W j=0;j<k;++j){if(j<want)err_tile+=a[j];else pad_tile+=a[j];}total_data+=n;total_capacity+=k;target+=want;raw+=raw_tile;errs+=err_tile;padded+=pad_tile;
  rows+=(b?",":"");rows+="{\"data\":"+std::to_string(n)+",\"capacity\":"+std::to_string(k)+",\"target_read\":"+std::to_string(want)+",\"raw_errors\":"+std::to_string(raw_tile)+",\"target_errors\":"+std::to_string(err_tile)+",\"padding_errors\":"+std::to_string(pad_tile)+",\"levels\":[";
  for(U i=0;i<st.size();++i){auto s=st[i];rows+=(i?",":"");rows+="{\"blocks\":"+std::to_string(s.blocks)+",\"nonzero\":"+std::to_string(s.nonzero)+",\"miss\":"+std::to_string(s.miss)+",\"logical_error_bits\":"+std::to_string(s.errors)+",\"output\":"+std::to_string(s.output)+"}";}rows+="]}";
 }
 if(mode=="test"){std::cout<<"{\"passed\":true,\"actual_correctable_cases\":"<<corrected<<",\"over_capacity_controls\":"<<adverse<<"}\n";return 0;}
 auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();std::cout<<"{\"passed\":true,\"basis\":\""<<basis<<"\",\"tiles\":"<<tiles<<",\"data_samples\":"<<total_data<<",\"logical_capacity\":"<<total_capacity<<",\"target_read\":"<<target<<",\"threshold_u64\":"<<threshold<<",\"seed\":"<<seed<<",\"raw_errors\":"<<raw<<",\"target_errors\":"<<errs<<",\"padding_errors\":"<<padded<<",\"elapsed_ns\":"<<elapsed<<",\"tile_results\":["<<rows<<"]}\n";
}
