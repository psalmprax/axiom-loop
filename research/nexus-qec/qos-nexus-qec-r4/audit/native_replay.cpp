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
struct Stats{U blocks=0,nonzero=0,miss=0,errors=0,output=0;};
std::vector<uint8_t> runlevel(const Code&c,const std::vector<uint8_t>&in,U lanes,bool x,Stats& st){
 assert(in.size()%(c.n*lanes)==0);U groups=in.size()/(c.n*lanes);std::vector<uint8_t>out(groups*lanes*c.k);auto&obs=x?c.lx:c.lz;
 for(U g=0;g<groups;g++)for(U j=0;j<lanes;j++){st.blocks++;std::vector<I>e,co;for(I i=0;i<c.n;i++)if(in[(g*c.n+i)*lanes+j])e.push_back(i);
 if(e.empty())continue;st.nonzero++;if(!c.repair(c.synd(e),co))st.miss++;
 std::vector<I> residual;std::set_symmetric_difference(e.begin(),e.end(),co.begin(),co.end(),std::back_inserter(residual));
 auto ptr=out.data()+(g*lanes+j)*c.k;for(I i:residual)for(I l:obs[i])ptr[l]^=1;for(I l=0;l<c.k;l++)st.errors+=ptr[l];}
 st.output=st.output+out.size();return out;
}
int main(int argc,char**argv){
 assert(argc==6);std::ifstream config(argv[1]);std::string basis=argv[2];U threshold=std::stoull(argv[3]),seed=std::stoull(argv[4]),want=std::stoull(argv[5]);std::mt19937_64 rng(seed);
 U raw=0,errs=0,padding=0,target=0,data=0,capacity=0,tiles=0;std::string path;I nlevels;U tilecount;bool first=true;
 std::cout<<"{\"passed\":true,\"basis\":\""<<basis<<"\",\"threshold_u64\":"<<threshold<<",\"seed\":"<<seed<<",\"tile_rows\":[";
 while(config>>tilecount>>nlevels){assert(tilecount&&nlevels);std::vector<Code>cs;for(I l=0;l<nlevels;l++){config>>path;assert(config);cs.emplace_back(path);}
 U n=1,k=1;for(auto&c:cs){n*=c.n;k*=c.k;}std::vector<Stats>st(cs.size());
 U traw=0,terr=0,tpad=0,tused=0;
 for(U b=0;b<tilecount;b++){std::vector<uint8_t>a(n);for(auto&v:a){v=rng()<threshold;traw+=v;}U lane=1;for(I l=0;l<cs.size();l++){a=runlevel(cs[l],a,lane,basis=="x",st[l]);lane*=cs[l].k;}U active=std::min(want-target,k);for(U j=0;j<k;j++){if(j<active)terr+=a[j];else tpad+=a[j];}target+=active;tused+=active;}
 raw+=traw;errs+=terr;padding+=tpad;data+=tilecount*n;capacity+=tilecount*k;tiles+=tilecount;
 std::cout<<(first?"":",")<<"{\"tiles\":"<<tilecount<<",\"data_samples\":"<<tilecount*n<<",\"logical_capacity\":"<<tilecount*k<<",\"target_read\":"<<tused<<",\"raw_errors\":"<<traw<<",\"target_errors\":"<<terr<<",\"padding_errors\":"<<tpad<<",\"levels\":[";first=false;
 for(I i=0;i<st.size();i++){auto a=st[i];std::cout<<(i?",":"")<<"{\"blocks\":"<<a.blocks<<",\"nonzero\":"<<a.nonzero<<",\"miss\":"<<a.miss<<",\"logical_error_bits\":"<<a.errors<<",\"output\":"<<a.output<<"}";}std::cout<<"]}";
 }
 assert(target==want);std::cout<<"],\"tiles\":"<<tiles<<",\"data_samples\":"<<data<<",\"logical_capacity\":"<<capacity<<",\"target_read\":"<<target<<",\"raw_errors\":"<<raw<<",\"target_errors\":"<<errs<<",\"padding_errors\":"<<padding<<"}\n";
}
