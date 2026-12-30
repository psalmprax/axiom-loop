#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <numeric>
#include <chrono>
#include <fstream>
#include <iostream>
using I=__int128_t; using U=uint64_t;
struct Input{long long b,c,d,e;int s;bool exists;};
long long mod(I x,long long m){long long z=x%m;return z<0?z+m:z;}
I powi(I a,int n){I z=1;while(n--)z*=a;return z;}
long long congruent_even(long long residue,long long m){for(long long x=0;x<2*m;x+=2)if(mod(x-residue,m)==0)return x;assert(false);return 0;}
Input make_input(int64_t id){
  bool ex=id>=8000000;int64_t j=id%(ex?4000000:4000000);int s=1+int((id/4000000)%2);
  int bi,ci,di,ei=0;
  if(!ex){ei=j%10;j/=10;di=j%20;j/=20;ci=j%100;j/=100;bi=j;}
  else{di=j%100;j/=100;ci=j%200;j/=200;bi=j;}
  long long b=s==1?2*(bi-100)+1:6*(bi-100)+1;
  if(ex)b+=s==1?2000:6000; // disjoint actual beta2 values across question types; odd, still unit3 as needed.
  long long c=6*(ci-(ex?100:50));
  if(s==1)c+=congruent_even(1-b*b,3);
  long long d=(s==1?14:6)*(di-(ex?50:10));
  if(s==1)d+=congruent_even(-3*b*c,7);
  else {assert(c%3==0);d+=congruent_even(-b*c/3,3);}
  long long e=2*(ei-5);
  assert(b%2&&c%2==0&&d%2==0);
  assert((s==1&&mod(c+b*b,3)==1&&mod(d+3*b*c,7)==0)||(s==2&&b%3&&mod(b*c+3*d,9)==0));
  return {b,c,d,e,s,ex};
}
struct Prospective{I n;long long den;I e_coeff;};
Prospective direct(const Input& x,int p){
  I A=powi(2,x.s),a=powi(p,x.s),B=x.b,C=x.c,D=x.d,E=x.e;
  I bd=A*(A-1),bn=B*a*(a-1);assert(bn%bd==0);I b=bn/bd;
  I cd=powi(A,3)-A,cn=(powi(a,3)-a)*C+2*B*b*(a-A);assert(cn%cd==0);I c=cn/cd;
  I dd=powi(A,4)-A,dn=(powi(a,4)-a)*D+B*(b*b+2*a*c)+3*C*a*a*b-b*(B*B+2*A*C)-3*c*A*A*B;
  assert(dn%dd==0);I d=dn/dd;
  assert(mod(b,p)==0&&mod(c,p)==(p==3?1:0)&&mod(d,p)==0);
  I en=(powi(a,5)-a)*E+B*(2*a*d+2*b*c)+C*(3*a*a*c+3*a*b*b)+4*D*powi(a,3)*b-b*(2*A*D+2*B*C)-c*(3*A*A*C+3*A*B*B)-4*d*powi(A,3)*B;
  return {en,(long long)(powi(A,5)-A),powi(a,5)-a};
}
bool admitted(Prospective q,int p){return mod(q.n,q.den*p)==(p==5?q.den:0);}
bool primary(const Input& x){
  I b=x.b,c=x.c,d=x.d,e=x.e,b2=b*b;
  if(x.s==1)return mod(e+c*c,3)==0&&mod(3*b2*b2+3*b2*c+c*c+2*e-3,5)==0;
  return mod(25*b*c+12*d,27)==0&&mod((b2+c)*(b2+c)-1,5)==0&&mod(e+b2*c+11*b*d+6*c*c,17)==0;
}
bool existence(const Input& x){
  if(x.s==1)return true;
  I b=x.b,c=x.c,d=x.d;return mod(25*b*c+12*d,27)==0&&mod((b*b+c)*(b*b+c)-1,5)==0;
}
long long choose(const Input& x){
  for(int e=0;e<510;e+=2){Input z=x;z.e=e;if(primary(z))return e;}
  assert(false);return 0;
}
long long egcd(long long a,long long b,long long& x,long long& y){if(!b){x=1;y=0;return a;}long long u,v,g=egcd(b,a%b,u,v);x=v;y=u-a/b*v;return g;}
struct Cong{long long g,m,inv;};
Cong setup(int s,int p){
 I A=powi(2,s),a=powi(p,s);long long den=powi(A,5)-A,m=den*p,coeff=mod(2*(powi(a,5)-a),m),g=std::gcd(coeff,m),inv=0,tmp=0;
 if(m/g>1){assert(egcd(coeff/g,m/g,inv,tmp)==1);inv=mod(inv,m/g);}
 return {g,m/g,inv};
}
struct Sol{bool ok;long long r,m;};
Sol solve_cong(const Input& input,int p,Cong c){
 Input z=input;z.e=0;Prospective h=direct(z,p);
 long long t=mod((p==5?h.den:0)-h.n,h.den*p);
 if(t%c.g)return {false,0,c.m};
 return {true,mod(I(t/c.g)*c.inv,c.m),c.m};
}
U mix(U k,U v){return (k^v)*1099511628211ULL;}
int main(int argc,char**argv){
 const int64_t N=argc>1?std::atoll(argv[1]):16000000;
 const int64_t block=100000;
 std::ofstream out("ledger.tsv"),wit("witnesses.tsv");
 out<<"start\tend_exclusive\tpass\trefused\tcounterexample\tfailed\tprime_checks\tchecksum_fnv64\n";
 wit<<"id\ts\tmode\tB\tC\tD\tE_or_witness\tstatus\n";
 U counts[4]={},bc[4]={},checksum=1469598103934665603ULL,checks=0,total_checks=0;Cong cg[3][2];
 for(int s=1;s<=2;s++){cg[s][0]=setup(s,3);cg[s][1]=setup(s,5);}
 bool printed[2][2][2]={};
 auto start=std::chrono::steady_clock::now();
 for(int64_t id=0;id<N;id++){
   Input x=make_input(id);bool ok,oracle;long long ew=x.e;Prospective q3,q5,qr;
   if(x.exists){
     ok=existence(x);Sol a=solve_cong(x,3,cg[x.s][0]),b=solve_cong(x,5,cg[x.s][1]);checks+=2;
     oracle=a.ok&&b.ok&&mod(a.r-b.r,std::gcd(a.m,b.m))==0;
     if(ok){ew=choose(x);x.e=ew;q3=direct(x,3);q5=direct(x,5);qr=direct(x,7+0);checks+=3;assert(admitted(q3,3)&&admitted(q5,5)&&admitted(qr,7));}
   }else{
     ok=primary(x);q3=direct(x,3);q5=direct(x,5);int p=7;if(id%3==1)p=11;else if(id%3==2)p=17;qr=direct(x,p);checks+=3;
     oracle=admitted(q3,3)&&admitted(q5,5);
     if(ok)assert(admitted(qr,p));
   }
   if(ok!=oracle){std::cerr<<"MISMATCH "<<id<<" "<<x.s<<" "<<x.b<<" "<<x.c<<" "<<x.d<<" "<<x.e<<" "<<ok<<" "<<oracle<<"\n";return 2;}
   int k=ok?0:2;counts[k]++;bc[k]++;
   checksum=mix(checksum,x.s);checksum=mix(checksum,x.exists);checksum=mix(checksum,x.b);checksum=mix(checksum,x.c);checksum=mix(checksum,x.d);checksum=mix(checksum,x.exists?0:x.e);checksum=mix(checksum,k);checksum=mix(checksum,ew);
   if(!printed[x.s-1][x.exists][ok]){printed[x.s-1][x.exists][ok]=true;wit<<id<<"\t"<<x.s<<"\t"<<(x.exists?"exists":"specified")<<"\t"<<x.b<<"\t"<<x.c<<"\t"<<x.d<<"\t"<<ew<<"\t"<<(ok?"pass":"counterexample")<<"\n";}
   if((id+1)%block==0||id+1==N){out<<id/ block*block<<"\t"<<id+1<<"\t"<<bc[0]<<"\t"<<bc[1]<<"\t"<<bc[2]<<"\t"<<bc[3]<<"\t"<<checks<<"\t"<<std::hex<<checksum<<std::dec<<"\n";out.flush();for(auto&v:bc)v=0;checksum=1469598103934665603ULL;total_checks+=checks;checks=0;}
 }
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
 std::ofstream summary("summary.json");summary<<"{\"count\":"<<N<<",\"pass\":"<<counts[0]<<",\"refused\":"<<counts[1]<<",\"counterexample\":"<<counts[2]<<",\"failed\":"<<counts[3]<<",\"independent_prime_checks\":"<<total_checks<<",\"seconds\":"<<sec<<"}\n";
 std::cout<<N<<" cases, pass "<<counts[0]<<", counterexamples "<<counts[2]<<", "<<total_checks<<" direct prime checks, "<<sec<<"s\n";
}
