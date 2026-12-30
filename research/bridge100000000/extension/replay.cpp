#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <chrono>
using I=__int128_t;using U=uint64_t;
long long R(I x,long long m){long long z=x%m;return z<0?z+m:z;}
U fnv(U a,U b){return(a^b)*1099511628211ULL;}
struct Row{long long b4,b2c,bd,c2,e;};
Row row(int s,int p){
 long long p2=p*p,p3=p2*p,p4=p2*p2,p5=p4*p,p7=p5*p2,p9=p7*p2;
 if(s==1)return {7*p4-70*p3+245*p2-350*p+168,47*p4-220*p3+175*p2+310*p-312,60*p4-120*p3-60*p+120,14*p4-70*p2+56,28*p4-28};
 return {17*p9-510*p7+4641*p5-13940*p3+9792*p,1034*p9-11560*p7+23562*p5+37060*p3-50096*p,10320*p9-40800*p7-20400*p3+50880*p,1512*p9-25704*p5+24192*p,30240*p9-30240*p};
}
long long base(Row x,I B,I C,I D,long long den){return R(x.b4*B*B*B*B+x.b2c*B*B*C+x.bd*B*D+x.c2*C*C,den);}
int main(){
 auto start=std::chrono::steady_clock::now();
 std::ifstream in("ledger.tsv");std::string line;std::getline(in,line);
 int64_t i=0,passes=0,blockpass=0,blocks=0;U chk=1469598103934665603ULL;
 for(bool ex:{false,true})for(int s:{1,2}){
  int NC=ex?200:100,ND=ex?100:20,NE=ex?1:10;long long den=s==1?840:30844800;Row a=row(s,3),b=row(s,5);
  for(int ib=0;ib<200;ib++){
   long long B=(s==1?2:6)*(ib-100)+1+(ex?(s==1?2000:6000):0);
   for(int ic=0;ic<NC;ic++){
    long long C=6*(ic-NC/2);
    if(s==1)while(R(C+B*B,3)!=1)C+=2;
    for(int id=0;id<ND;id++){
     long long D=(s==1?14:6)*(id-ND/2);
     if(s==1)while(R(D+3*B*C,7))D+=2;else while(R(B*C+3*D,9))D+=2;
     long long ca=base(a,B,C,D,den),cb=base(b,B,C,D,den);
     for(int ie=0;ie<NE;ie++){
      long long E=2*(ie-5),w=E;bool ok=false;
      if(ex){for(int e=0;e<(s==1?30:34);e+=2)if(!R(I(ca)+I(a.e)*e,den)&&R(I(cb)+I(b.e)*e,den)==den/5){ok=true;w=e;break;}}
      else ok=!R(I(ca)+I(a.e)*E,den)&&R(I(cb)+I(b.e)*E,den)==den/5;
      for(U v:{U(s),U(ex),U(B),U(C),U(D),U(ex?0:E),U(ok?0:2),U(w)})chk=fnv(chk,v);
      passes+=ok;blockpass+=ok;i++;
      if(i%100000==0){
       assert(std::getline(in,line));std::istringstream ss(line);long long lo,hi,p,ref,c,fail,pc;std::string hash;
       ss>>lo>>hi>>p>>ref>>c>>fail>>pc>>hash;
       assert(lo==i-100000&&hi==i&&p==blockpass&&ref==0&&fail==0&&c==100000-blockpass&&std::stoull(hash,nullptr,16)==chk);
       blockpass=0;chk=1469598103934665603ULL;blocks++;
      }
     }
    }
   }
  }
 }
 assert(i==16000000&&!std::getline(in,line));
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
 std::ofstream out("replay.json");out<<"{\"cases\":"<<i<<",\"blocks\":"<<blocks<<",\"pass\":"<<passes<<",\"counterexample\":"<<i-passes<<",\"checksum_mismatches\":0,\"seconds\":"<<sec<<"}\n";
 std::cout<<i<<" complete independent replay "<<blocks<<" blocks "<<sec<<"s\n";
}
