/* Native exact 18M STEM proof-guard campaign, IDs82000000..99999999.
   Six disjoint typed analytic families. Every case constructs a certificate
   then independently checks direct finite event/geometry/count/state oracle.
   No input ID nonce; physical p/R/N/M or recoverable localization coordinate
   proves injectivity within typed domain. No raw case dump. */
#include <openssl/sha.h>
#include <array>
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
using I=int64_t;using W=__int128_t;
static constexpr I ROOT=82000000, N=3000000,BLOCK=10000;
static constexpr const char* names[]={
 "rectangular-qec-uncertainty","temporal-pauli-channel","squared-range-bias-localization",
 "temporal-affine-reachability","bounded-integer-moment-inversion","composed-diffusion-energy"};
struct Rec{
 std::array<I,40> in{},out{};int ni=0,no=0,status=-1;
 void put(I x){if(ni>=40)throw std::runtime_error("input count");in[ni++]=x;}
 void cert(I x){if(no>=40)throw std::runtime_error("output count");out[no++]=x;}
};
void need(bool x,const char* why){if(!x)throw std::runtime_error(why);}
I ceil2(I x){return x>=0?(x+1)/2:x/2;}
I floor2(I x){return x>=0?x/2:(x-1)/2;}
I absI(I x){return x<0?-x:x;}
int mode(I j){return j<1500000?0:j<2500000?1:2;} // valid, counterexample, refused

// 1: actual restricted 3-bit repetition-code error masks 0,1. Syndrome
// parity(first,second) is e; other report bit fixed0. Bas corrects mask1 when
// report1; candidate no-ops. Recovery omission independent, fixed r.
constexpr I PD=20000000,RD=101;
struct Rates{I rest0=0,rest1=0,logical0=0,logical1=0;};
Rates qec_oracle(I p,I q,I r){
 Rates z;
 for(int e=0;e<2;e++)for(int f=0;f<2;f++)for(int failed=0;failed<2;failed++){
  I w=(e?p:PD-p)*(f?q:PD-q)*(failed?r:RD-r);
  // Actual classical 3-bit error syndrome mapping (mask e=0 or1).
  int s=((e&1)^((e>>1)&1)),reported=s^f;
  int correction=(reported&&!failed)?1:0;
  int rz0=e^correction,rz1=e;
  z.rest0+=w*(rz0==0);z.rest1+=w*(rz1==0);
  z.logical0+=w*(__builtin_popcount((unsigned)rz0)>=2);
  z.logical1+=w*(__builtin_popcount((unsigned)rz1)>=2);
 }
 return z;
}
Rec qec(I j){
 Rec c;int m=mode(j);I p0=j+101,p1=p0+3+j%5,q0=p1+5,q1=q0+9,r=j%100;
 if(m==1){p1=p0+100;q0=p0+10;q1=p1+20;}
 if(m==2)p1=PD+(j-2500000)+1;
 for(I x:{PD,RD,p0,p1,q0,q1,r})c.put(x);
 need(p0==j+101,"qec injective p0");
 bool good=p0>=0&&p0<=p1&&p1<=PD&&q0>=0&&q0<=q1&&q1<=PD&&r>=0&&r<=RD;
 if(m==2){need(!good,"qec refused malformed interval");c.status=2;c.cert(p1-PD);return c;}
 need(good,"qec legal inputs");
 // Candidate theorem: all rectangle corners nonnegative iff q_low>=p_high;
 // fixed joint mixture uses only diagonal corners and linearity.
 std::array<I,4> dif{};int k=0;
 I P[]={p0,p1},Q[]={q0,q1};I mins=std::numeric_limits<I>::max();
 for(I p:P)for(I q:Q){
  Rates z=qec_oracle(p,q,r);I direct=z.rest1-z.rest0;
  I formula=PD*(q-p)*(RD-r);
  need(direct==formula&&z.logical0==0&&z.logical1==0,"qec oracle");
  dif[k++]=direct;mins=std::min(mins,direct);
 }
 // Independent direct convex mixture of the two JOINT laws, integer weights
 // 1+... and 1+...; numerator sum computed without rounding. Fix r.
 I w0=1+j%11,w1=1+j%7;
 Rates a=qec_oracle(p0,q0,r),b=qec_oracle(p1,q1,r);
 I joint_gain=w0*(a.rest1-a.rest0)+w1*(b.rest1-b.rest0);
 need(joint_gain==w0*dif[0]+w1*dif[3]&&dif[0]>=0&&dif[3]>=0,"qec convex joint");
 if(m==0)need(q0>=p1&&mins>=0,"qec rectangle guard");
 else need(q0<p1&&dif[2]<0,"qec cross-corner counterexample");
 c.status=m;for(I x:dif)c.cert(x);c.cert(w0);c.cert(w1);c.cert(joint_gain);c.cert(mins);
 return c;
}

// 2: two time steps Z Pauli noise. Explicit probability table in order
// (00,01,10,11), joint CPTP with shared/noisy temporal dependence.
constexpr I TD=10000000;
struct Pauli{I zero=0,one=0,diag0=0,diag1=0,coh=0;};
Pauli temporal_oracle(const std::array<I,4>& a){
 Pauli o;
 for(int u=0;u<2;u++)for(int v=0;v<2;v++){
  I w=a[2*u+v];
  // Independent direct 2x2 ordered matrix-unit action Z^v Z^u.
  // Both diagonals keep sign +1, offdiag sign product of two Z phases.
  int s=(u?-1:1)*(v?-1:1);
  o.diag0+=w;o.diag1+=w;o.coh+=s*w;
  if(u==v)o.zero+=w;else o.one+=w;
 }
 return o;
}
Rec pauli(I j){
 Rec c;int m=mode(j);I p=j+100;
 if(m==0){
  I b=17+j%100,d=23+j%47;std::array<I,4> a{TD-p-b-d,b,d,p};
  c.put(TD);for(I x:a)c.put(x);need(a[3]==p,"pauli injective joint atom");
  need(*std::min_element(a.begin(),a.end())>=0,"pauli valid joint");
  Pauli z=temporal_oracle(a);I odd=b+d,even=TD-odd;
  need(z.zero==even&&z.one==odd&&z.diag0==TD&&z.diag1==TD&&z.coh==even-odd,"pauli direct matrix units");
  c.status=0;c.cert(odd);c.cert(even);c.cert(z.coh);return c;
 }
 if(m==1){
  I den=TD*TD,t=TD-p;std::array<I,4> shared{t*TD,0,0,p*TD},ind{t*t,t*p,t*p,p*p};
  c.put(den);for(I x:shared)c.put(x);for(I x:ind)c.put(x);
  need(shared[3]/TD==p&&shared[3]%TD==0,"pauli injective shared diagonal");
  need(shared[2]+shared[3]==ind[2]+ind[3]&&shared[1]+shared[3]==ind[1]+ind[3],"pauli same marginals");
  Pauli A=temporal_oracle(shared),B=temporal_oracle(ind);
  need(A.diag0==den&&B.diag0==den&&A.coh==den&&B.coh==den-4*p*t&&A.coh!=B.coh,"pauli correlated counterexample");
  // Plus state future + measurement numerator (diag+coh)/2den.
  c.status=1;c.cert(A.coh);c.cert(B.coh);c.cert(A.diag0+A.coh);c.cert(B.diag0+B.coh);c.cert(2*den);return c;
 }
 I neg=-(j-2500000+1);std::array<I,4>a{TD-p,p+(-neg),neg,p?0:0};
 c.put(TD);for(I x:a)c.put(x);
 need(a[1]+a[2]==p&&a[0]+a[1]+a[2]+a[3]==TD&&a[2]==neg&&neg<0,"pauli refused joint");
 c.status=2;c.cert(2);c.cert(neg);return c;
}

// 3: squared ranges with one unknown common additive offset.
// Four sensors, point solved from first 3 noncollinear beacons, then 4th
// consistency. For collinear inputs a vertical reflection/offset alias.
I range(I x,I y,I beta,I ax,I ay){return (x-ax)*(x-ax)+(y-ay)*(y-ay)+beta;}
Rec locate(I j){
 Rec c;int m=mode(j);I A=7+j%5,B=11+j%7,x=j+10,y=7+j%41,beta=10000+j%67;
 std::array<I,4> ax{0,A,0,A},ay{0,0,B,B};
 if(m==1){ax={0,A,2*A,3*A};ay={0,0,0,0};}
 std::array<I,4> rs{};
 for(int t=0;t<4;t++)rs[t]=range(x,y,beta,ax[t],ay[t]);
 if(m==2)rs[3]++;
 for(int t=0;t<4;t++){c.put(ax[t]);c.put(ay[t]);c.put(rs[t]);}
 I numx=rs[0]-rs[1]+A*A;
 need(numx%(2*A)==0&&numx/(2*A)==x,"range injective x reading");
 if(m==1){
  I y2=y+1,b2=beta+y*y-y2*y2;
  need(y2!=y&&b2>=0,"range second admissible point");
  for(int t=0;t<4;t++)need(range(x,y2,b2,ax[t],ay[t])==rs[t],"range ambiguity direct");
  c.status=1;for(I t:{x,y,beta,x,y2,b2})c.cert(t);return c;
 }
 I numy=rs[0]-rs[2]+B*B;
 need(numy%(2*B)==0&&numy/(2*B)==y,"range y inverse");
 I xx=numx/(2*A),yy=numy/(2*B),bb=rs[0]-xx*xx-yy*yy;
 need(bb==beta&&bb>=0,"range bias");
 int agrees=0;for(int t=0;t<4;t++)agrees+=(range(xx,yy,bb,ax[t],ay[t])==rs[t]);
 if(m==0)need(agrees==4,"range direct all beacons");
 else need(agrees==3&&range(xx,yy,bb,ax[3],ay[3])-rs[3]==-1,"range incompatible fourth reading");
 c.status=m;c.cert(xx);c.cert(yy);c.cert(bb);c.cert(agrees);c.cert(range(xx,yy,bb,ax[3],ay[3])-rs[3]);return c;
}

// 4: four-step affine reachability. Shared uncertain theta vs independent
// temporal disturbances; exact scalar ranges from all admissible corners.
I runstate(I x,const std::array<I,4>&a,const std::array<I,4>&b,const std::array<I,4>&d){
 for(int i=0;i<4;i++){x=a[i]*x+b[i]*d[i];}return x;
}
Rec reach(I j){
 Rec c;int m=mode(j);I R=j+2,l=-2-j%7,h=3+j%5;
 std::array<I,4>a{2,-1,2,-1},b{1+j%3,2+j%5,-2-j%4,1+j%7};
 if(m==1){I K=0;for(int i=0;i<3;i++)K=a[i]*K+b[i];b[3]=-a[3]*K;}
 I dl=-R,dh=R;if(m==2){dl=R;dh=-R;}
 c.put(l);c.put(h);c.put(dl);c.put(dh);for(int i=0;i<4;i++){c.put(a[i]);c.put(b[i]);}
 need(absI(dh)==R,"reach injective actual radius");
 if(m==2){need(dl>dh,"reach invalid disturbance interval");c.status=2;c.cert(dl-dh);return c;}
 I A=1,K=0;for(int i=0;i<4;i++){A*=a[i];K=a[i]*K+b[i];}
 I sharedlo=std::min(A*l,A*h)-absI(K)*R,sharedhi=std::max(A*l,A*h)+absI(K)*R;
 I slo=std::numeric_limits<I>::max(),shi=std::numeric_limits<I>::min();
 for(I x:{l,h})for(I e:{dl,dh}){
  I z=runstate(x,a,b,{e,e,e,e});slo=std::min(slo,z);shi=std::max(shi,z);
 }
 need(slo==sharedlo&&shi==sharedhi,"reach shared exact corners");
 I W=0,prod=1;for(int i=3;i>=0;i--){W+=absI(b[i]*prod);prod*=a[i];}
 I ilo=std::numeric_limits<I>::max(),ihi=std::numeric_limits<I>::min();int winmask=0;I winx=0;
 for(I x:{l,h})for(int mask=0;mask<16;mask++){
  std::array<I,4>d{};for(int i=0;i<4;i++)d[i]=(mask>>i&1)?dh:dl;
  I z=runstate(x,a,b,d);ilo=std::min(ilo,z);if(z>ihi){ihi=z;winmask=mask;winx=x;}
 }
 need(ilo==std::min(A*l,A*h)-W*R&&ihi==std::max(A*l,A*h)+W*R,"reach independent exact corners");
 if(m==1)need(K==0&&ihi>sharedhi,"reach false shared-cancellation safety");
 c.status=m;for(I x:{A,K,sharedlo,sharedhi,ilo,ihi,winx,I(winmask)})c.cert(x);return c;
}

// 5: nonnegative integer histogram n0,n1,n2, total N, first moment m,
// second moment in interval [l,h]. Candidate bound formula vs direct
// enumeration of each observed second-moment integer (interval width <=8).
Rec moments(I j){
 Rec c;int m=mode(j);I N0=j+100,n2=N0/4,n1=N0/3,first=n1+2*n2,s=n1+4*n2;
 I l=s-j%4,h=s+j%5;
 if(m==1)l=h=s+1;
 if(m==2){l=s+1;h=s;}
 c.put(N0);c.put(first);c.put(l);c.put(h);need(N0==j+100,"moments injective physical total");
 if(m==2){need(l>h,"moment malformed interval");c.status=2;c.cert(l-h);return c;}
 I kl=std::max({I(0),first-N0,ceil2(l-first)}),kh=std::min(floor2(first),floor2(h-first));
 I cnt=0,kmin=std::numeric_limits<I>::max(),kmax=std::numeric_limits<I>::min();
 for(I z=l;z<=h;z++){
  // Independent reconstruction from n1=2m-z, n0=... and parity.
  if((z-first)%2!=0)continue;
  I a=(z-first)/2,b=2*first-z,d=N0-a-b;
  if(a<0||b<0||d<0)continue;
  need(a+b+d==N0&&b+2*a==first&&b+4*a==z,"moment direct integer reconstruction");
  cnt++;kmin=std::min(kmin,a);kmax=std::max(kmax,a);
 }
 I expected=std::max(I(0),kh-kl+1);need(cnt==expected,"moment exact cardinality");
 if(m==0)need(cnt>0&&kmin==kl&&kmax==kh,"moment valid endpoints");
 else{
  // Doubled real/rational histogram satisfies all equations despite parity.
  I A=l-first,B=4*first-2*l,C=2*N0-A-B;
  need(A>=0&&B>=0&&C>=0&&(A&1)&&A+B+C==2*N0&&B+2*A==2*first&&B+4*A==2*l&&cnt==0,"moment rational-only alias");
  c.cert(A);c.cert(B);c.cert(C);
 }
 c.status=m;c.cert(kl);c.cert(kh);c.cert(cnt);return c;
}

// 6: two-cell weighted mass conservation and explicit diffusion update.
// h_i = dt_i*kappa*(1/m1+1/m2)=n_i/4, m1=M,m2=k M,kappa=1.
Rec diffusion(I j){
 Rec c;int mode0=mode(j);I M=j+2,k=2+j%3,u0=2+j%11,v0=-1-j%7;
 std::array<I,4>h{1+j%8,1+j%7,1+j%6,1+j%5};
 if(mode0==1)h={12,3,2,6}; // first amplifies, later contract
 if(mode0==2)h[0]=-1-j%7;
 c.put(M);c.put(k);c.put(u0);c.put(v0);for(I n:h)c.put(n);
 need(M==j+2,"diffusion injective actual cell measure");
 if(mode0==2){need(h[0]<0,"diffusion refused negative timestep");c.status=2;c.cert(h[0]);return c;}
 I L=4*(k+1),U=u0,V=v0,D=1,P=1,p4=1;W initE=W(U)*U+W(k)*V*V,prevE=initE;I prevD=1;int grows=0;
 for(int t=0;t<4;t++){
  I n=h[t],delta=U-V;
  // Independent finite-volume updates in scaled integer coordinates.
  I un=L*U-n*k*delta,vn=L*V+n*delta,dn=L*D;
  need(W(un+k*vn)*D==W(U+k*V)*dn,"diffusion direct mass balance");
  P*=4-n;p4*=4;
  need(W(un-vn)*p4==W(u0-v0)*dn*P,"diffusion exact modal factor");
  W en=W(un)*un+W(k)*vn*vn;
  bool grow=en*prevD*prevD>prevE*dn*dn;
  need(grow==((n>8)&&delta!=0),"diffusion direct weighted energy criterion");
  grows+=grow;U=un;V=vn;D=dn;prevE=en;prevD=dn;
 }
 need(prevE<initE*D*D,"diffusion terminal contraction");
 if(mode0==0)need(grows==0,"diffusion every step dissipates");
 else need(grows==1,"diffusion terminal-only false safety");
 c.status=mode0;for(I x:{U,V,D,P,p4,I(grows)})c.cert(x);return c;
}

using Func=Rec(*)(I);
Func fs[]={qec,pauli,locate,reach,moments,diffusion};
std::string hexdigest(SHA256_CTX &s){unsigned char h[32];SHA256_Final(h,&s);std::ostringstream o;for(int i=0;i<32;i++)o<<std::hex<<std::setfill('0')<<std::setw(2)<<(int)h[i];return o.str();}
void addhash(SHA256_CTX &s,I x){unsigned char b[8];uint64_t u=(uint64_t)x;for(int i=0;i<8;i++)b[i]=(unsigned char)(u>>(8*i));SHA256_Update(&s,b,8);}
void record(SHA256_CTX &s,const std::array<I,40>&a,int n){addhash(s,n);for(int i=0;i<n;i++)addhash(s,a[i]);}
void arr(std::ostream&o,const std::array<I,40>&v,int n){o<<'[';for(int i=0;i<n;i++){if(i)o<<',';o<<v[i];}o<<']';}
int main(int argc,char**argv){
 I begin=0,end=6*N;if(argc==3){begin=std::stoll(argv[1]);end=std::stoll(argv[2]);}
 need(0<=begin&&begin<end&&end<=6*N&&begin%BLOCK==0&&end%BLOCK==0,"range/block alignment");
 std::ofstream led("ledger.jsonl",std::ios::trunc),examples("witnesses.jsonl",std::ios::trunc);
 need(led.good()&&examples.good(),"outputs");
 auto t0=std::chrono::steady_clock::now();std::array<I,3>total{};I executed=0;;
 std::array<std::array<I,3>,6> by{};
 try{
 for(I lo=begin;lo<end;lo+=BLOCK){
  int fam=lo/N;need((lo+BLOCK-1)/N==fam,"block crosses family");
  SHA256_CTX in,res;SHA256_Init(&in);SHA256_Init(&res);addhash(in,fam);addhash(res,fam);
  std::array<I,3>counts{};
  for(I q=lo;q<lo+BLOCK;q++){
   I j=q-fam*N,id=ROOT+q;
   try{
    Rec c=fs[fam](j);need(c.status==mode(j),"status mismatch");need(c.ni>0&&c.no>0,"empty mathematical record");
    record(in,c.in,c.ni);addhash(res,c.status);record(res,c.out,c.no);
    counts[c.status]++;by[fam][c.status]++;total[c.status]++;executed++;
    if(j==0||j==1499999||j==1500000||j==2499999||j==2500000||j==2999999){
     examples<<"{\"id\":"<<id<<",\"family\":\""<<names[fam]<<"\",\"status\":"<<c.status<<",\"input\":";arr(examples,c.in,c.ni);examples<<",\"certificate\":";arr(examples,c.out,c.no);examples<<"}\n";
    }
   }catch(const std::exception&e){std::cerr<<"FAIL CASE "<<id<<" "<<names[fam]<<" "<<e.what()<<"\n";throw;}
  }
  led<<"{\"start\":"<<ROOT+lo<<",\"end\":"<<ROOT+lo+BLOCK-1<<",\"family\":\""<<names[fam]<<"\",\"pass\":"<<counts[0]<<",\"counterexample\":"<<counts[1]<<",\"refused\":"<<counts[2]<<",\"input_sha256\":\""<<hexdigest(in)<<"\",\"certificate_sha256\":\""<<hexdigest(res)<<"\"}\n";
  led.flush();
  if((lo+BLOCK)%N==0){auto sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();std::cout<<"family "<<fam<<" "<<names[fam]<<" total "<<executed<<" in "<<sec<<"s\n"<<std::flush;}
 }
 }catch(const std::exception&e){std::cerr<<"ABORT actual executed "<<executed<<" "<<e.what()<<"\n";return 1;}
 std::ofstream sum("summary.json",std::ios::trunc);
 auto sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
 sum<<"{\"start\":"<<ROOT+begin<<",\"end\":"<<ROOT+end-1<<",\"executed\":"<<executed<<",\"blocks\":"<<(end-begin)/BLOCK<<",\"pass\":"<<total[0]<<",\"counterexample\":"<<total[1]<<",\"refused\":"<<total[2]<<",\"failed\":0,\"oracle_checks\":"<<executed<<",\"input_injectivity_certified\":true,\"seconds\":"<<sec<<",\"families\":[";
 for(int i=0;i<6;i++){if(i)sum<<',';sum<<"{\"name\":\""<<names[i]<<"\",\"pass\":"<<by[i][0]<<",\"counterexample\":"<<by[i][1]<<",\"refused\":"<<by[i][2]<<"}";}
 sum<<"]}\n";std::cout<<"complete "<<executed<<" in "<<sec<<" seconds\n";return 0;
}
