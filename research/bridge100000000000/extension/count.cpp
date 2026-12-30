#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <chrono>
using I=__int128_t;using U=uint64_t;
long long R(I x,long long m){long long z=x%m;return z<0?z+m:z;}
long long inv(long long a,long long m){for(long long j=1;j<m;j++)if(R(a*j,m)==1)return j;assert(false);return 0;}
long long evenres(long long a,long long m){a=R(a,m);return a+m*(a%2);}
long long countres(long long n,long long r,long long m){r=R(r,m);return r>=n?0:1+(n-1-r)/m;}
struct Prefix{long long b,c,d,e0,step;};
Prefix prefix(int s,bool ex,int ib,int ic,int id){
 long long B=(s==1?2:6)*(ib-100)+1+(ex?(s==1?2000:6000):0);
 long long C,D,E0;
 if(s==1){C=6*(ic-100)+evenres(1-B*B,3);D=14*(id-50)+evenres(-3*B*C,7);
   // E0 = unique even representative mod30 satisfying previous congruences
   long long u=R(-C*C,3),v=R((3-3*I(B)*B*B*B-3*I(B)*B*C-I(C)*C)*3,5);
   E0=evenres(u+3*R((v-u)*2,5),15);
   return{B,C,D,E0,30};
 }
 C=30*(ic-100)+6*R(1-B*B,5); // C divisible6 and B²+C=1 mod5
 D=18*(id-50)+evenres(-25*B*(C/3)*7,9); // inverse4=7 mod9
 E0=evenres(-I(B)*B*C-11*I(B)*D-6*I(C)*C,17);
 return{B,C,D,E0,34};
}
struct T{long long econst,coeff,const31;};
T terms(int s,Prefix x){
 I B=x.b,C=x.c,D=x.d;
 if(s==1)return {0,R(16*B,31),R(18*B*B*B*C+26*B*B*D+26*B*C*C+9*C*D,31)};
 return {R(22*B*B*B*C+3*B*B*D+12*B*C*C+36*C*D,81),R(23*B,31),R(2*B*B*B*C+19*B*B*D+14*B*C*C+22*C*D,31)};
}
long long formula(int s,bool ex,Prefix x){
 T t=terms(s,x);long long er=0,em=1;
 if(s==2){
  if(t.econst%27)return 0;
  // E = e0+34i; solve base/27+B E≡0 mod3, B≡1 mod3.
  er=R(-t.econst/27-x.e0,3);em=3;
 }
 if(ex)return countres(1000,er,em);
 long long total=0,C0=R(t.const31+t.coeff*x.e0,31),K=R(t.coeff*x.step,31);
 // F choices exactly -10,-8,...,8; E index0..99.
 if(K==0){for(int f=-10;f<10;f+=2)if(!R(f+C0,31))total+=countres(100,er,em);return total;}
 long long ki=inv(K,31);
 for(int f=-10;f<10;f+=2){
    long long r=R((-f-C0)*ki,31);
    if(em==1)total+=countres(100,r,31);
    else total+=countres(100,r+31*R(er-r,3),93);
 }
 return total;
}
// Independent residue-class replay: count E index classes modulo lcm(3,31),
// then test literal lower and F congruence. No F expansion across all E copies.
long long replay(int s,bool ex,Prefix x){
 T t=terms(s,x);long long total=0;
 int m=ex?(s==1?1:3):(s==1?31:93),n=ex?1000:100;
 for(int i=0;i<m;i++){
   long long E=x.e0+x.step*i;
   if(s==2&&R(t.econst+27*x.b*E,81))continue;
   if(ex){total+=countres(n,i,m);continue;}
   long long f=R(-t.const31-t.coeff*E,31);if(f>15)f-=31;
   // only even representatives in [-10,8], at most one.
   if(f>=-10&&f<=8&&f%2==0)total+=countres(n,i,m);
 }
 return total;
}
U mix(U k,U v){return(k^v)*1099511628211ULL;}
int main(){
 auto start=std::chrono::steady_clock::now();std::ofstream o("coverage.tsv");
 o<<"s\tmode\tB_index_begin\tB_index_end\tprefixes\tmathematical_cases\tpass\tcounterexample\tchecksum\n";
 U all=0,passed=0,pre=0,classes=0;
 for(bool ex:{false,true})for(int s:{1,2})for(int block=0;block<20;block++){
  U valid=0,nums=0,h=1469598103934665603ULL;
  for(int ib=block*10;ib<(block+1)*10;ib++)for(int ic=0;ic<200;ic++)for(int id=0;id<100;id++){
   Prefix x=prefix(s,ex,ib,ic,id);long long p=formula(s,ex,x),q=replay(s,ex,x);assert(p==q);valid+=p;nums++;classes+=ex?(s==1?1:3):(s==1?31:93);
   for(U v:{U(x.b),U(x.c),U(x.d),U(x.e0),U(x.step),U(p)})h=mix(h,v);
  }
  U n=nums*1000;all+=n;passed+=valid;pre+=nums;o<<s<<"\t"<<(ex?"exists":"specified")<<"\t"<<block*10<<"\t"<<(block+1)*10<<"\t"<<nums<<"\t"<<n<<"\t"<<valid<<"\t"<<n-valid<<"\t"<<std::hex<<h<<std::dec<<"\n";
 }
 assert(all==16000000000ULL&&pre==16000000ULL);
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
 std::ofstream j("coverage.json");j<<"{\"mathematical_cases\":"<<all<<",\"admitted\":"<<passed<<",\"counterexample\":"<<all-passed<<",\"prefixes_executed\":"<<pre<<",\"residue_class_replay_iterations\":"<<classes<<",\"prefix_disagreements\":0,\"individual_complete_cases_claimed\":0,\"seconds\":"<<sec<<"}\n";
 std::cout<<all<<" mathematically classified, "<<passed<<" admitted, "<<all-passed<<" obstructed from "<<pre<<" prefixes, "<<classes<<" compressed classes, "<<sec<<"s\n";
}
