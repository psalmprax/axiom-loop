// Independent native endpoint replay: Hankel rank + linear algebra locator,
// NOT producer Berlekamp-Massey. All accepted repairs verify exact syndrome.
#include <cstdint>
#include <cassert>
#include <vector>
#include <fstream>
#include <iostream>
#include <random>
#include <algorithm>
#include <string>
using I=unsigned;using U=uint64_t;
struct Code{
 I n,k,t,m,p;std::vector<I> ex,lg;std::vector<std::vector<I>> lx,lz;
 Code(std::string path){std::ifstream f(path);f>>n>>k>>t>>m>>p;assert(f&&n==(1u<<m)-1&&t<128);ex.resize(2*n);lg.assign(n+1,n+1);
 I x=1;for(I i=0;i<n;++i){assert(x>0&&x<=n&&lg[x]>n);ex[i]=ex[i+n]=x;lg[x]=i;x<<=1;if(x>>m)x^=p;}assert(x==1);
 for(auto* a:{&lx,&lz}){a->resize(n);for(auto& b:*a){I count;f>>count;assert(count<=k);b.resize(count);for(auto& v:b){f>>v;assert(v<k);}}} assert(f);}
 I mul(I a,I b)const{return a&&b?ex[lg[a]+lg[b]]:0;}
 I div(I a,I b)const{assert(b);return a?ex[lg[a]+n-lg[b]]:0;}
 std::vector<I> synd(const std::vector<I>&e)const{std::vector<I>s(2*t);for(I x:e)for(I j=1;j<=2*t;j++)s[j-1]^=ex[(x*j)%n];return s;}
 // Gauss-Jordan in GF(2^m), returns matrix rank.
 I elim(I a[128][129],I h,I w,I cols)const{
  I r=0;for(I c=0;c<w&&r<h;c++){I j=r;while(j<h&&!a[j][c])j++;if(j==h)continue;
   for(I k=0;k<cols;k++)std::swap(a[r][k],a[j][k]);I inv=div(1,a[r][c]);for(I k=c;k<cols;k++)a[r][k]=mul(a[r][k],inv);
   for(I i=0;i<h;i++)if(i!=r&&a[i][c]){I v=a[i][c];for(I k=c;k<cols;k++)a[i][k]^=mul(v,a[r][k]);}r++;
  }return r;
 }
 bool repair(const std::vector<I>&s,std::vector<I>&corr)const{
  corr.clear();if(std::all_of(s.begin(),s.end(),[](I a){return a==0;}))return true;
  I a[128][129]{};for(I i=0;i<t;i++)for(I j=0;j<t;j++)a[i][j]=s[i+j];
  I w=elim(a,t,t,t);if(!w||w>t)return false;
  I b[128][129]{};for(I i=0;i<w;i++){for(I j=0;j<w;j++)b[i][j]=s[i+j];b[i][w]=s[i+w];}if(elim(b,w,w,w+1)!=w)return false;
  // Monic polynomial P(z)=z^w+sum b[j][w] z^j at actual field support points.
  for(I i=0;i<n;i++){I z=ex[i],v=1;for(int j=int(w)-1;j>=0;j--)v=mul(v,z)^b[j][w];if(!v)corr.push_back(i);}
  bool ok=corr.size()==w&&synd(corr)==s;if(!ok)corr.clear();return ok;
 }
};

// Independent error-and-erasure locator: eliminate flagged support by a
// monic polynomial in the forward syndrome chart; Hankel rank recovers
// unknown support from a shortened sequence of weighted power sums.
bool erased(const Code& c,const std::vector<I>&s,const std::vector<I>&flag,std::vector<I>&co){
 co.clear();I r=flag.size();
 if(r>2*c.t||s.size()!=2*c.t||!std::is_sorted(flag.begin(),flag.end())||std::adjacent_find(flag.begin(),flag.end())!=flag.end()||(!flag.empty()&&flag.back()>=c.n))return false;
 if(!r)return c.repair(s,co);
 // P(z)=∏(z+x_flag), direct forward recurrence S[j+i].
 std::vector<I>p{1};
 for(I j:flag){std::vector<I>q(p.size()+1);for(I i=0;i<p.size();i++){q[i]^=c.mul(p[i],c.ex[j]);q[i+1]^=p[i];}p.swap(q);}
 std::vector<I>u(2*c.t-r);
 for(I j=0;j<u.size();j++)for(I i=0;i<p.size();i++)u[j]^=c.mul(p[i],s[j+i]);
 std::vector<I>unknown;
 if(std::any_of(u.begin(),u.end(),[](I a){return a!=0;})){
  I h=u.size()/2;
  if(!h)return false;
  I a[128][129]{};for(I i=0;i<h;i++)for(I j=0;j<h;j++)a[i][j]=u[i+j];
  I w=c.elim(a,h,h,h);if(!w||w>h)return false;
  I b[128][129]{};for(I i=0;i<w;i++){for(I j=0;j<w;j++)b[i][j]=u[i+j];b[i][w]=u[i+w];}
  if(c.elim(b,w,w,w+1)!=w)return false;
  for(I i=0;i<c.n;i++){I z=c.ex[i],v=1;for(int j=int(w)-1;j>=0;j--)v=c.mul(v,z)^b[j][w];if(!v)unknown.push_back(i);}
  if(unknown.size()!=w)return false;
  for(I i:unknown)if(std::binary_search(flag.begin(),flag.end(),i))return false;
 }
 if(2*unknown.size()+r>2*c.t)return false;
 // Solve flagged amplitudes in an independent GF Vandermonde system.
 auto sy=c.synd(unknown);I z[128][129]{};
 assert(r<128);
 for(I i=0;i<r;i++){for(I j=0;j<r;j++)z[i][j]=c.ex[(flag[j]*(i+1))%c.n];z[i][r]=s[i]^sy[i];}
 if(c.elim(z,r,r,r+1)!=r)return false;
 std::vector<I>candidate=unknown;for(I i=0;i<r;i++){if(z[i][r]>1)return false;if(z[i][r])candidate.push_back(flag[i]);}
 std::sort(candidate.begin(),candidate.end());if(c.synd(candidate)!=s)return false;
 co.swap(candidate);return true;
}
int main(int argc,char**argv){
 assert(argc==6);std::string dir=argv[1],basis=argv[2];U threshold=std::stoull(argv[3]),seed=std::stoull(argv[4]);std::ifstream cfg(argv[5]);I tiles;cfg>>tiles;assert(cfg);
 std::mt19937_64 rng(seed);
 U data=0,read=0,cap=0,raw=0,flags_total=0,rejected=0,final=0,padding=0,silent=0;
 std::cout<<"{\"passed\":true,\"basis\":\""<<basis<<"\",\"seed\":"<<seed<<",\"threshold_u64\":"<<threshold<<",\"tiles\":[";
 for(I z=0;z<tiles;z++){
  I levels;U used;std::string it,ot;cfg>>levels>>used>>it>>ot;assert(levels==2&&cfg);
  Code in(dir+"/"+it+"-decoder.txt"),out(dir+"/"+ot+"-decoder.txt");std::vector<uint8_t>a(size_t(out.n)*in.k),b(size_t(in.k)*out.k);
  std::vector<I>flags;U rawtile=0,silenttile=0,rejtile=0,errtile=0,padtile=0;
  auto &io=basis=="x"?in.lx:in.lz;
  for(I g=0;g<out.n;g++){
   std::vector<I>e,co,res;for(I j=0;j<in.n;j++)if(rng()<threshold){e.push_back(j);rawtile++;}
   if(!in.repair(in.synd(e),co))flags.push_back(g);else if(co!=e)silenttile++;
   std::set_symmetric_difference(e.begin(),e.end(),co.begin(),co.end(),std::back_inserter(res));
   for(I j:res)for(I l:io[j])a[size_t(g)*in.k+l]^=1;
  }
  auto &oo=basis=="x"?out.lx:out.lz;
  for(I l=0;l<in.k;l++){
   std::vector<I>e,co,res;for(I g=0;g<out.n;g++)if(a[size_t(g)*in.k+l])e.push_back(g);
   if(!erased(out,out.synd(e),flags,co))rejtile++;
   std::set_symmetric_difference(e.begin(),e.end(),co.begin(),co.end(),std::back_inserter(res));
   for(I j:res)for(I v:oo[j])b[size_t(l)*out.k+v]^=1;
  }
  assert(used<=b.size());for(U j=0;j<b.size();j++)if(b[j]){if(j<used)errtile++;else padtile++;}
  data+=U(in.n)*out.n;cap+=b.size();read+=used;raw+=rawtile;flags_total+=flags.size();silent+=silenttile;rejected+=rejtile;final+=errtile;padding+=padtile;
  std::cout<<(z?",":"")<<"{\"inner\":"<<in.n<<",\"outer\":"<<out.n<<",\"flagged\":"<<flags.size()<<",\"diagnostic_silent\":"<<silenttile<<",\"outer_rejects\":"<<rejtile<<",\"target_errors\":"<<errtile<<",\"padding_errors\":"<<padtile<<"}";
 }
 std::cout<<"],\"data_samples\":"<<data<<",\"target_read\":"<<read<<",\"capacity\":"<<cap<<",\"raw_errors\":"<<raw<<",\"actual_inner_reject_flags\":"<<flags_total<<",\"diagnostic_silent_errors\":"<<silent<<",\"outer_rejects\":"<<rejected<<",\"target_errors\":"<<final<<",\"padding_errors\":"<<padding<<"}\n";
}
