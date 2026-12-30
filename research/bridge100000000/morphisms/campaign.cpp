#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <iomanip>
#include <string>
#include <openssl/sha.h>
using I=__int128_t; using U=__uint128_t;
constexpr int K=10,NS=4000,NJ=4000,BLOCK=100000;
constexpr uint64_t FIRST=16000000,N=uint64_t(NS)*NJ;
std::string str(I x){if(!x)return "0";bool neg=x<0;U u=neg?U(-(x+1))+1:U(x);std::string q;while(u){q.push_back(char('0'+u%10));u/=10;}if(neg)q.push_back('-');return std::string(q.rbegin(),q.rend());}
std::string hex(const unsigned char* a,size_t n){std::ostringstream s;s<<std::hex<<std::setfill('0');for(size_t i=0;i<n;++i)s<<std::setw(2)<<unsigned(a[i]);return s.str();}
struct H {
 SHA256_CTX s; H(){SHA256_Init(&s);}
 void add128(I x){unsigned char b[16];U u=U(x);for(int i=0;i<16;++i){b[i]=u&255;u>>=8;}SHA256_Update(&s,b,16);}
 std::string done(){unsigned char x[SHA256_DIGEST_LENGTH];SHA256_Final(x,&s);return hex(x,sizeof x);}
};
struct Count{uint64_t status[3]{},firstbad[K+1]{},families[3]{},cases=0,coeff=0,late=0;void add(int s,int f,int j){++status[s];++families[j];++firstbad[f];++cases;coeff+=K;if(f>7)++late;}};
void json_counts(std::ostream& out,const Count& c){
 out<<"\"counts\":{\"pass\":"<<c.status[0]<<",\"refused\":"<<c.status[1]<<",\"counterexample\":"<<c.status[2]<<"},\"cases\":"<<c.cases<<",\"coefficient_comparisons\":"<<c.coeff<<",\"first_nonintegral_order\":[";
 for(int i=0;i<=K;++i){if(i)out<<",";out<<c.firstbad[i];}out<<"],\"families\":["<<c.families[0]<<","<<c.families[1]<<","<<c.families[2]<<"],\"first_obstruction_after_order7\":"<<c.late;
}
int main(int argc,char**argv){
 std::string dir=argc>1?argv[1]:".";
 std::ofstream ledger(dir+"/blocks.jsonl"),witness(dir+"/witnesses.jsonl");assert(ledger&&witness);
 uint64_t fac[K+1];fac[0]=1;I S1[K+1][K+1]{};S1[0][0]=1;
 for(int k=1;k<=K;++k){fac[k]=fac[k-1]*k;for(int m=0;m<=k;++m)S1[k][m]=(m?S1[k-1][m-1]:0)-I(k-1)*S1[k-1][m];}
 Count total, block;uint64_t block_start=FIRST;H hash,whole;std::string firstw[3];
 auto start=std::chrono::steady_clock::now();
 for(uint64_t index=0;index<N;++index){
  const int64_t s=int64_t(index/NJ)-2000,j=index%NJ;const int parity=(int(s)&1);int family=j<2000?0:j<3000?1:2;
  const int64_t m=family==0?2*j+parity:family==1?2*(j-2000+1)+parity:2*(j-3000)+parity;
  int64_t q=(s*s-m*m)/4; if(family==1)q-=1; else if(family==2)q+=fac[K];
  const int64_t c2=s*(s-1)/2-q, disc=s*s-4*q;
  assert((s*s-m*m)%4==0 && std::abs(q)<=5000000 && std::abs(s)<=2000);
  // Infinite splitting criterion and independent monotone integer-root search.
  bool split=false;int64_t root1=0,root2=0;
  if(disc>=0){int64_t a=std::sqrt(double(disc));while((a+1)*(a+1)<=disc)++a;while(a*a>disc)--a;if(a*a==disc&&(s-a)%2==0){split=true;root1=(s-a)/2;root2=(s+a)/2;}}
  int64_t lo=-5000,hi=s/2;if(s<0&&s%2) --hi;bool found=false;int64_t rr=0;
  while(lo<=hi){const int64_t a=(lo+hi)/2,p=a*(s-a);if(p==q){found=true;rr=a;break;}if(p<q)lo=a+1;else hi=a-1;}
  assert(found==split && (!split || (rr==root1 && rr*(s-rr)==q)));
  assert(split==(family==0));
  // Primary: moments P_k by characteristic recurrence, binomial traces by signed Stirling transform.
  I P[K+1];P[0]=2;P[1]=s;for(int k=2;k<=K;++k)P[k]=I(s)*P[k-1]-I(q)*P[k-2];
  // Independent: multiply falling-factorial factors in Q[Y]/(Y^2-sY+q). Trace = 2a+s*b.
  I a=1,b=0,num[K+1]{};int bad=0;
  for(int k=1;k<=K;++k){
   I primary=0;for(int m=1;m<=k;++m)primary+=S1[k][m]*P[m];
   I aa=-I(q)*b-I(k-1)*a,bb=a+I(s-(k-1))*b;a=aa;b=bb;
   I independent=2*a+I(s)*b;assert(primary==independent);
   num[k]=primary;if(primary%fac[k]!=0 && !bad)bad=k;
  }
  assert(num[1]==s && num[2]==I(c2)*2);
  assert(!split||!bad);assert(family!=2||!bad);
  const int status=split?0:bad?1:2;
  total.add(status,bad,family);block.add(status,bad,family);
  // Canonical fixed-width signed LE 128-bit tuple; includes every actual numerator, both classifications and witness metadata.
  hash.add128(FIRST+index);hash.add128(s);hash.add128(c2);hash.add128(q);hash.add128(disc);hash.add128(family);hash.add128(status);hash.add128(bad);
  for(int k=1;k<=K;++k)hash.add128(num[k]);
  hash.add128(split?root1:0);hash.add128(split?root2:0);
  if(firstw[status].empty()){
   std::ostringstream w;w<<"{\"id\":"<<FIRST+index<<",\"input\":{\"rank\":2,\"horizon\":10,\"infinite\":true,\"c1\":"<<s<<",\"c2\":"<<c2<<"},\"family\":"<<family<<",\"product\":"<<q<<",\"discriminant\":"<<disc<<",\"status\":\""<<(status==0?"pass":status==1?"refused":"counterexample")<<"\",\"first_nonintegral_order\":"<<bad<<",\"numerators\":[";
   for(int k=1;k<=K;++k){if(k>1)w<<",";w<<"\""<<str(num[k])<<"\"";}w<<"],\"roots\":["<<root1<<","<<root2<<"]}";firstw[status]=w.str();
  }
  if((index+1)%BLOCK==0 || index+1==N){
   std::string digest=hash.done();ledger<<"{\"first_id\":"<<block_start<<",\"last_id\":"<<FIRST+index<<",\"sha256\":\""<<digest<<"\",";json_counts(ledger,block);ledger<<"}\n";ledger.flush();
   SHA256_Update(&whole.s,digest.data(),digest.size()); // hash concatenated ASCII block digests
   for(auto& w:firstw){if(!w.empty())witness<<w<<"\n";w.clear();}witness.flush();
   block=Count{};hash=H();block_start=FIRST+index+1;
   if((index+1)%1000000==0)std::cerr<<"completed "<<index+1<<" pass="<<total.status[0]<<" refused="<<total.status[1]<<" counterexample="<<total.status[2]<<std::endl;
  }
 }
 const double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
 assert(total.cases==N&&total.families[0]==8000000&&total.families[1]==4000000&&total.families[2]==4000000&&total.status[0]==8000000);
 std::ofstream out(dir+"/summary.json");out<<"{\"first_id\":"<<FIRST<<",\"last_id\":"<<FIRST+N-1<<",\"blocks\":"<<N/BLOCK<<",\"unique_inputs\":"<<N<<",";json_counts(out,total);out<<",\"oracle_errors\":0,\"integer_root_search_comparisons\":"<<N<<",\"block_digest_sha256\":\""<<whole.done()<<"\",\"seconds\":"<<sec<<"}\n";
 std::cerr<<"complete "<<N<<" in "<<sec<<"s"<<std::endl;
}
