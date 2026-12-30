/* Independent ledger reproduction: explicit companion-matrix falling factorial trace.
   Primary campaign's Stirling transform and scalar quotient recurrence not imported. */
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <openssl/sha.h>
using I=__int128_t;using U=__uint128_t;
struct Hash{ SHA256_CTX ctx;Hash(){SHA256_Init(&ctx);}void push(I v){U u=U(v);unsigned char z[16];for(unsigned j=0;j<16;++j){z[j]=u&255;u>>=8;}SHA256_Update(&ctx,z,16);}std::string finish(){unsigned char x[32];SHA256_Final(x,&ctx);const char* h="0123456789abcdef";std::string s;for(auto v:x){s+=h[v>>4];s+=h[v&15];}return s;}};
int main(int argc,char**argv){
 std::string path=argc>1?argv[1]:".";std::ifstream in(path+"/blocks.jsonl");std::ofstream out(path+"/replay.log");assert(in&&out);
 uint64_t index=0,comparisons=0,roots=0,pass=0,refused=0,counter=0;uint64_t fact[11]={1};for(int i=1;i<=10;++i)fact[i]=i*fact[i-1];
 Hash sha;std::string line;unsigned blocks=0;
 for(int64_t s=-2000;s<2000;++s)for(int64_t j=0;j<4000;++j){
  const int family=j<2000?0:j<3000?1:2,p=((s%2)+2)%2;
  int64_t gap=2*(family==0?j:family==1?j-1999:j-3000)+p;
  int64_t D=gap*gap+(family==1?4:family==2?-4*int64_t(fact[10]):0),q=(s*s-D)/4,c2=s*(s-1)/2-q;
  assert((s*s-D)%4==0);
  // Search for integral lower root on monotone half of characteristic parabola.
  bool split=false;int64_t low=-5000,high=s>=0?s/2:(s-1)/2,a=0,b=0;
  while(low<=high){int64_t k=low+(high-low)/2,v=k*(s-k);if(v==q){split=true;a=k;b=s-k;break;}if(v<q)low=k+1;else high=k-1;}
  ++roots;
  // M=[[0,-q],[1,s]], multiply accumulated product by M-(k-1)I.
  I A=1,B=0,C=0,E=1,nums[11]{};int bad=0;
  for(int k=1;k<=10;++k){
   const I t=k-1;
   I AA=-t*A+B,BB=-I(q)*A+(I(s)-t)*B,CC=-t*C+E,EE=-I(q)*C+(I(s)-t)*E;
   A=AA;B=BB;C=CC;E=EE;
   nums[k]=A+E; if(nums[k]%fact[k]!=0 && bad==0)bad=k;
   ++comparisons;
  }
  assert(nums[1]==s&&nums[2]==I(2)*c2&&! (split&&bad));
  const int status=split?0:bad?1:2;
  if(status==0)++pass;else if(status==1)++refused;else ++counter;
  sha.push(16000000+index);sha.push(s);sha.push(c2);sha.push(q);sha.push(D);sha.push(family);sha.push(status);sha.push(bad);
  for(int k=1;k<=10;++k)sha.push(nums[k]);sha.push(a);sha.push(b);
  ++index;
  if(index%100000==0){
   std::string digest=sha.finish();assert(std::getline(in,line));assert(line.find("\"sha256\":\""+digest+"\"")!=std::string::npos);++blocks;sha=Hash();
   if(blocks%10==0)out<<"verified "<<index<<" cases, "<<blocks<<" blocks\n",out.flush();
  }
 }
 assert(!std::getline(in,line)&&index==16000000&&blocks==160);
 std::ofstream result(path+"/verification.json");
 result<<"{\"replayed_cases\":"<<index<<",\"blocks\":"<<blocks<<",\"coefficient_comparisons\":"<<comparisons<<",\"integer_root_comparisons\":"<<roots<<",\"counts\":{\"pass\":"<<pass<<",\"refused\":"<<refused<<",\"counterexample\":"<<counter<<"},\"errors\":0}\n";
 out<<"all block digests matched\n";
}
