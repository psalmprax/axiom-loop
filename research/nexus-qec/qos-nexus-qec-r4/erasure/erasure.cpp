#define main original_r3_main
#include "../../qos-nexus-qec-r3/block/decode.cpp"
#undef main
#include <set>
#include <stdexcept>
using Vec=std::vector<U>;
static bool locate(const Code& c,const Vec&s,Vec&unknown){
 unknown.clear();
 if(std::all_of(s.begin(),s.end(),[](U v){return v==0;}))return true;
 U count=s.size();Vec C(count+1),B(count+1);C[0]=B[0]=1;U L=0,gap=1,b=1;
 for(U j=0;j<count;++j){
  U d=s[j];for(U i=1;i<=L;++i)d^=c.mul(C[i],s[j-i]);
  if(!d){++gap;continue;}auto old=C;U f=c.div(d,b);
  for(U i=0;i+gap<C.size();++i)C[i+gap]^=c.mul(f,B[i]);
  if(2*L<=j){L=j+1-L;B=std::move(old);b=d;gap=1;}else ++gap;
 }
 if(L==0||2*L>count)return false;
 for(U i=0;i<c.n;++i){U z=c.exp[(c.n-i)%c.n],v=C[L];for(int j=int(L)-1;j>=0;--j)v=c.mul(v,z)^C[j];if(!v)unknown.push_back(i);}
 return unknown.size()==L;
}
static bool erasure_repair(const Code& c,const Vec& synd,const Vec&eras,Vec&corr){
 corr.clear();if(synd.size()!=2*c.t||eras.size()>2*c.t)return false;
 if(!std::is_sorted(eras.begin(),eras.end())||std::adjacent_find(eras.begin(),eras.end())!=eras.end()||(!eras.empty()&&eras.back()>=c.n))return false;
 if(eras.empty())return c.repair(synd,corr);
 U s=eras.size();Vec locator{1};
 for(U i:eras){
  Vec p(locator.size()+1);
  for(U j=0;j<locator.size();++j){p[j]^=locator[j];p[j+1]^=c.mul(locator[j],c.exp[i]);}
  locator.swap(p);
 }
 Vec modified;
 for(U j=s;j<2*c.t;++j){U x=0;for(U k=0;k<=s;k++)x^=c.mul(locator[k],synd[j-k]);modified.push_back(x);}
 Vec unknown;if(!locate(c,modified,unknown))return false;
 for(U i:unknown)if(std::binary_search(eras.begin(),eras.end(),i))return false;
 if(2*unknown.size()+s>2*c.t)return false;
 Vec remain=synd,us=c.syn(unknown);for(U j=0;j<remain.size();++j)remain[j]^=us[j];
 // Solve known-erasure amplitudes; erased symbols may actually be correct.
 std::vector<Vec>A(s,Vec(s+1));
 for(U i=0;i<s;++i){for(U j=0;j<s;++j)A[i][j]=c.exp[((i+1)*eras[j])%c.n];A[i][s]=remain[i];}
 for(U j=0;j<s;++j){
  U pivot=j;while(pivot<s&&!A[pivot][j])++pivot;if(pivot==s)return false;std::swap(A[pivot],A[j]);
  U scale=A[j][j];for(U k=j;k<=s;++k)A[j][k]=c.div(A[j][k],scale);
  for(U i=0;i<s;++i)if(i!=j){U a=A[i][j];if(a)for(U k=j;k<=s;++k)A[i][k]^=c.mul(a,A[j][k]);}
 }
 Vec candidate=unknown;
 for(U i=0;i<s;++i){if(A[i][s]>1)return false;if(A[i][s])candidate.push_back(eras[i]);}
 std::sort(candidate.begin(),candidate.end());
 if(c.syn(candidate)!=synd)return false;
 corr.swap(candidate);return true;
}
static void add_unique(Vec&v,U x){if(std::find(v.begin(),v.end(),x)==v.end())v.push_back(x);}
static int controls(const std::string& dir,const std::vector<std::string>&tags){
 std::mt19937_64 rng(20261231900);W checks=0,clean=0,incorrect_eras=0,rejected=0;
 for(auto tag:tags){
  Code c(dir+"/"+tag+"-decoder.txt");
  for(U s=0;s<=2*c.t;s++)for(U trial=0;trial<8;trial++){
   Vec er,err,co;
   while(er.size()<s)add_unique(er,rng()%c.n);std::sort(er.begin(),er.end());
   for(U q:er){if(rng()&1)err.push_back(q);else clean++;}
   U unknown=(2*c.t-s)/2;
   U want=err.size()+unknown;
   while(err.size()<want){U q=rng()%c.n;if(!std::binary_search(er.begin(),er.end(),q))add_unique(err,q);}
   std::sort(err.begin(),err.end());
   bool ok=erasure_repair(c,c.syn(err),er,co);
   if(!ok||co!=err)throw std::runtime_error("valid erasure control failed");
   checks++;incorrect_eras+=s-std::count_if(er.begin(),er.end(),[&](U x){return std::binary_search(err.begin(),err.end(),x);});
  }
  Vec er(2*c.t+1);for(U i=0;i<er.size();++i)er[i]=i;Vec co;
  assert(!erasure_repair(c,c.syn({}),er,co)&&co.empty());rejected++;
  assert(!erasure_repair(c,c.syn({}),{1,1},co)&&co.empty());rejected++;
 }
 std::cout<<"{\"passed\":true,\"valid_boundary_controls\":"<<checks<<",\"clean_erasure_occurrences\":"<<clean<<",\"independently_recounted_clean_erasures\":"<<incorrect_eras<<",\"malformed_or_overbudget_refusals\":"<<rejected<<"}\n";return 0;
}
static int replay(const std::string& dir,const std::string&basis,W threshold,W seed,const std::string&manifest){
 std::ifstream cfg(manifest);U tiles;cfg>>tiles;std::mt19937_64 rng(seed);
 W totaldata=0,totalread=0,totalcap=0,raw=0,flagged=0,outerreject=0,finalerr=0,paddederr=0,silent=0;
 std::vector<std::string>rows;
 for(U b=0;b<tiles;++b){
  U levels;W want;std::string innerTag,outerTag;cfg>>levels>>want>>innerTag>>outerTag;assert(levels==2&&cfg);
  Code in(dir+"/"+innerTag+"-decoder.txt"),out(dir+"/"+outerTag+"-decoder.txt");U n=out.n,k=in.k;
  std::vector<uint8_t>a(size_t(n)*k);Vec flags;W rawtile=0,silent_tile=0,rej=0,errs=0,pad=0;
  auto &obs=basis=="x"?in.lx:in.lz;
  for(U g=0;g<n;g++){
   Vec err,co,res;
   for(U j=0;j<in.n;j++)if(rng()<threshold){err.push_back(j);rawtile++;}
   if(err.empty())continue;
   bool ok=in.repair(in.syn(err),co);
   if(!ok)flags.push_back(g);else if(co!=err)silent_tile++; // diagnostic ONLY, not a decoder input.
   std::set_symmetric_difference(err.begin(),err.end(),co.begin(),co.end(),std::back_inserter(res));
   for(U j:res)for(U l:obs[j])a[size_t(g)*k+l]^=1;
  }
  auto &o=basis=="x"?out.lx:out.lz;std::vector<uint8_t>v(size_t(k)*out.k);
  for(U l=0;l<k;l++){
   Vec err,co,res;
   for(U g=0;g<n;g++)if(a[size_t(g)*k+l])err.push_back(g);
   if(!erasure_repair(out,out.syn(err),flags,co))rej++;
   std::set_symmetric_difference(err.begin(),err.end(),co.begin(),co.end(),std::back_inserter(res));
   for(U i:res)for(U j:o[i])v[size_t(l)*out.k+j]^=1;
  }
  assert(want<=v.size());for(W j=0;j<v.size();j++)if(v[j]){if(j<want)errs++;else pad++;}
  totaldata+=W(in.n)*out.n;totalcap+=v.size();totalread+=want;raw+=rawtile;flagged+=flags.size();silent+=silent_tile;outerreject+=rej;finalerr+=errs;paddederr+=pad;
  rows.push_back("{\"inner\":"+std::to_string(in.n)+",\"outer\":"+std::to_string(out.n)+",\"flagged\":"+std::to_string(flags.size())+",\"diagnostic_silent\":"+std::to_string(silent_tile)+",\"outer_rejects\":"+std::to_string(rej)+",\"target_errors\":"+std::to_string(errs)+",\"padding_errors\":"+std::to_string(pad)+"}");
 }
 std::cout<<"{\"passed\":true,\"basis\":\""<<basis<<"\",\"seed\":"<<seed<<",\"threshold_u64\":"<<threshold<<",\"data_samples\":"<<totaldata<<",\"target_read\":"<<totalread<<",\"capacity\":"<<totalcap<<",\"raw_errors\":"<<raw<<",\"actual_inner_reject_flags\":"<<flagged<<",\"diagnostic_silent_errors\":"<<silent<<",\"outer_rejects\":"<<outerreject<<",\"target_errors\":"<<finalerr<<",\"padding_errors\":"<<paddederr<<",\"tiles\":[";
 for(U i=0;i<rows.size();i++)std::cout<<(i?",":"")<<rows[i];std::cout<<"]}\n";return 0;
}
int main(int argc,char**argv){
 if(argc>=3&&std::string(argv[2])=="test"){std::vector<std::string>tags;for(int i=3;i<argc;i++)tags.push_back(argv[i]);if(tags.empty())tags={"n2047-t31","n2047-t29"};return controls(argv[1],tags);}
 if(argc==6)return replay(argv[1],argv[2],std::stoull(argv[3]),std::stoull(argv[4]),argv[5]);
 return 2;
}
