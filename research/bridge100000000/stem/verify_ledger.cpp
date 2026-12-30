/* Independent full checksum replay for all 18M actual STEM inputs and
   certificates. No include/import of stem.cpp. Different oracle: conditional
   gains, process parity, range subtraction, expanded influence coefficients,
   interval arithmetic, modal conservation. */
#include <openssl/sha.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using I=long long;using W=__int128_t;
constexpr I R0=82000000,N=3000000,B=10000;
const char* nm[]={"rectangular-qec-uncertainty","temporal-pauli-channel","squared-range-bias-localization","temporal-affine-reachability","bounded-integer-moment-inversion","composed-diffusion-energy"};
struct Row {std::vector<I> x,z;int state;};
static void ok(bool p){if(!p)throw std::runtime_error("independent oracle mismatch");}
I ab(I x){return x<0?-x:x;}
int kind(I j){return j<1500000?0:j<2500000?1:2;}

Row qec2(I j){
 const I P=20000000,K=101;int k=kind(j);I p=j+101,t=p+3+j%5,q=t+5,s=q+9,f=j%100;
 if(k==1){t=p+100;q=p+10;s=t+20;}else if(k==2)t=P+j-2499999;
 Row r{{P,K,p,t,q,s,f},{},-1};
 if(!(0<=p&&p<=t&&t<=P&&0<=q&&q<=s&&s<=P&&0<=f&&f<=K)){r.state=2;r.z={t-P};return r;}
 // Compute gain directly as probability of no-error/report error minus
 // error/report-correct under successful recovery only (integer numerator).
 for(I a:{p,t})for(I b:{q,s})r.z.push_back(((P-a)*b-a*(P-b))*(K-f));
 I low=*std::min_element(r.z.begin(),r.z.end());I w=1+j%11,v=1+j%7;
 ok(r.z[0]>=0&&r.z[3]>=0);
 I mixed=w*r.z[0]+v*r.z[3];ok(mixed>=0);
 r.z.insert(r.z.end(),{w,v,mixed,low});r.state=low<0?1:0;return r;
}

Row pauli2(I j){
 const I D=10000000;int k=kind(j);I p=j+100;
 if(k==0){
  I x=17+j%100,y=23+j%47;std::array<I,4>M{D-p-x-y,x,y,p};ok(*std::min_element(M.begin(),M.end())>=0);
  // Odd parity of the two Pauli controls is XOR; direct signed coherence
  // is a dot product with [+1,-1,-1,+1], trace total exact.
  I odd=M[1]+M[2],even=M[0]+M[3];ok(odd+even==D);
  return {{D,M[0],M[1],M[2],M[3]},{odd,even,M[0]-M[1]-M[2]+M[3]},0};
 }
 if(k==1){I t=D-p,z=D*D;std::array<I,4>A{t*D,0,0,p*D},C{t*t,t*p,t*p,p*p};
  ok(A[0]+A[1]==C[0]+C[1]&&A[0]+A[2]==C[0]+C[2]);
  I x=A[0]-A[1]-A[2]+A[3],y=C[0]-C[1]-C[2]+C[3];ok(x!=y);
  return {{z,A[0],A[1],A[2],A[3],C[0],C[1],C[2],C[3]},{x,y,z+x,z+y,2*z},1};
 }
 I a=j-2499999;ok(a>0);return {{D,D-p,p+a,-a,0},{2,-a},2};
}
Row range2(I j){
 int k=kind(j);I A=7+j%5,B=11+j%7,x=j+10,y=7+j%41,z=10000+j%67;
 I u=x*x+y*y+z;
 // Construct observations through expanded quadratic difference equations,
 // not Euclidean distance evaluator used by the producer.
 std::array<I,4>X{0,A,0,A},Y{0,0,B,B};
 if(k==1){X={0,A,2*A,3*A};Y={0,0,0,0};}
 Row out;std::array<I,4>rs{};
 for(int t=0;t<4;t++){I obs=u+X[t]*X[t]+Y[t]*Y[t]-2*(x*X[t]+y*Y[t]);if(k==2&&t==3)obs++;rs[t]=obs;out.x.insert(out.x.end(),{X[t],Y[t],obs});}
 I xx=(rs[0]+A*A-rs[1])/(2*A);ok(xx==x);
 if(k==1){
  I vv=y+1,zz=u-xx*xx-vv*vv;ok(vv!=y&&zz>=0);
  // Collinear observations determine x and the combined y²+beta only.
  ok(zz+vv*vv==z+y*y);out.state=1;out.z={xx,y,z,xx,vv,zz};return out;
 }
 I yy=(rs[0]+B*B-rs[2])/(2*B),bb=u-xx*xx-yy*yy;
 I expectedFourth=rs[1]+rs[2]-rs[0]; // additive rectangular cross relation
 I err=expectedFourth-rs[3];ok(bb>=0&&yy==y);
 out.state=err==0?0:2;out.z={xx,yy,bb,err==0?4:3,err};return out;
}
Row reach2(I j){
 int k=kind(j);I R=j+2,l=-2-j%7,h=3+j%5;std::array<I,4>a{2,-1,2,-1},b{1+j%3,2+j%5,-2-j%4,1+j%7};
 // Expanded influence weights, independent of generator's state recursion.
 if(k==1)b[3]=-((-a[2]*b[0]+a[2]*b[1]+b[2])*a[3]); 
 I dl=k==2?R:-R,dh=-dl;Row out{{l,h,dl,dh},{},-1};
 for(int t=0;t<4;t++)out.x.insert(out.x.end(),{a[t],b[t]});
 if(dl>dh){out.state=2;out.z={dl-dh};return out;}
 std::array<I,4>w{b[0]*a[1]*a[2]*a[3],b[1]*a[2]*a[3],b[2]*a[3],b[3]};I A=a[0]*a[1]*a[2]*a[3],K=0,L=0;int mask=0;
 for(int t=0;t<4;t++){K+=w[t];L+=ab(w[t]);if(w[t]>0)mask|=1<<t;}
 I sl=std::min(A*l,A*h)-ab(K)*R,sh=std::max(A*l,A*h)+ab(K)*R,il=std::min(A*l,A*h)-L*R,ih=std::max(A*l,A*h)+L*R;
 I wx=A>0?h:l;I maxcorner=A*wx;for(int t=0;t<4;t++)maxcorner+=w[t]*((mask>>t&1)?R:-R);ok(maxcorner==ih);
 if(k==1)ok(K==0&&ih>sh);
 out.state=k;out.z={A,K,sl,sh,il,ih,wx,I(mask)};return out;
}
Row mom2(I j){
 int k=kind(j);I N0=j+100,n2=N0/4,n1=N0/3,m=n1+2*n2,s=n1+4*n2,l=s-j%4,h=s+j%5;
 if(k==1)l=h=s+1;else if(k==2){l=s+1;h=s;}
 Row out{{N0,m,l,h},{},-1};
 if(l>h){out.state=2;out.z={l-h};return out;}
 // Feasible real second moment interval from nonnegative histogram.
 I low=std::max(l,m+2*std::max(I(0),m-N0)), high=std::min(h,2*m);
 I lo=(l-m+1)/2; // l-m positive in this concrete family
 I hi=(h-m)/2;
 lo=std::max({lo,I(0),m-N0});hi=std::min(hi,m/2);
 // Independently use allowed parity in the real second-moment interval.
 I cnt=0;if(low<=high){
  I first=low+((low-m)&1),last=high-((high-m)&1);
  if(first<=last)cnt=(last-first)/2+1;
 }
 ok(cnt==std::max(I(0),hi-lo+1));
 if(k==1){
  I a=l-m,b=4*m-2*l,c=2*N0-a-b;ok(low<=high&&cnt==0&&a%2!=0&&a>=0&&b>=0&&c>=0);
  out.z={a,b,c};
 }else ok(cnt>0);
 out.state=k;out.z.insert(out.z.end(),{lo,hi,cnt});return out;
}
Row diffusion2(I j){
 int s=kind(j);I m=j+2,k=2+j%3,u=2+j%11,v=-1-j%7;
 std::array<I,4>h{1+j%8,1+j%7,1+j%6,1+j%5};
 if(s==1)h={12,3,2,6};else if(s==2)h[0]=-1-j%7;
 Row r{{m,k,u,v,h[0],h[1],h[2],h[3]},{},-1};
 if(h[0]<0){r.state=2;r.z={h[0]};return r;}
 I L=4*(k+1),D=1,P=1,p4=1,grows=0;
 I sum=u+k*v,delta=u-v; // weighted conserved mean numerator
 // Modal solution at each endpoint, not producer's cell update recursion.
 W Eprev=W(u)*u+W(k)*v*v;I Dprev=1;I U=u,V=v;
 for(I n:h){
  P*=4-n;p4*=4;D*=L;
  I dif=delta*P*(D/p4);ok((sum*D+k*dif)%(k+1)==0&&(sum*D-dif)%(k+1)==0);
  U=(sum*D+k*dif)/(k+1);V=(sum*D-dif)/(k+1);
  W E=W(U)*U+W(k)*V*V;
  grows+=E*Dprev*Dprev>Eprev*D*D;
  Eprev=E;Dprev=D;
 }
 ok(Eprev<(W(u)*u+W(k)*v*v)*D*D);
 r.state=grows?1:0;r.z={U,V,D,P,p4,grows};return r;
}
using Fun=Row(*)(I);
Fun fn[]={qec2,pauli2,range2,reach2,mom2,diffusion2};
void hashvec(SHA256_CTX&s,const std::vector<I>&v,bool len){
 unsigned char bytes[8*50];size_t pos=0;
 auto push=[&](I x){uint64_t y=(uint64_t)x;for(int k=0;k<8;k++)bytes[pos++]=(unsigned char)(y>>(8*k));};
 if(len)push(v.size());
 for(I x:v)push(x);SHA256_Update(&s,bytes,pos);
}
std::string finish(SHA256_CTX&s){unsigned char h[32];SHA256_Final(h,&s);const char*hex="0123456789abcdef";std::string o;for(unsigned char x:h){o+=hex[x>>4];o+=hex[x&15];}return o;}
int main(){
 std::ifstream original("ledger.jsonl");std::ofstream summary("independent-summary.json",std::ios::trunc);
 ok(original.good()&&summary.good());I executed=0;std::array<I,3>total{};std::string line;auto start=std::chrono::steady_clock::now();
 try{
 for(I lo=0;lo<6*N;lo+=B){int f=lo/N;SHA256_CTX a,b;SHA256_Init(&a);SHA256_Init(&b);hashvec(a,{f},false);hashvec(b,{f},false);std::array<I,3>counts{};
  for(I i=lo;i<lo+B;i++){
   try{
    I j=i-f*N;Row r=fn[f](j);ok(r.state==kind(j));
    hashvec(a,r.x,true);hashvec(b,{r.state},false);hashvec(b,r.z,true);counts[r.state]++;total[r.state]++;executed++;
   }catch(const std::exception&e){std::cerr<<"case "<<R0+i<<" "<<e.what()<<"\n";throw;}
  }
  std::ostringstream s;s<<"{\"start\":"<<R0+lo<<",\"end\":"<<R0+lo+B-1<<",\"family\":\""<<nm[f]<<"\",\"pass\":"<<counts[0]<<",\"counterexample\":"<<counts[1]<<",\"refused\":"<<counts[2]<<",\"input_sha256\":\""<<finish(a)<<"\",\"certificate_sha256\":\""<<finish(b)<<"\"}";
  ok(bool(std::getline(original,line)));
  if(line!=s.str()){std::cerr<<"Mismatch block "<<lo<<"\nexpected "<<line<<"\nactual "<<s.str()<<"\n";throw std::runtime_error("ledger mismatch");}
  if((lo+B)%N==0)std::cout<<"checked family "<<f<<" "<<executed<<"\n"<<std::flush;
 }
 ok(!std::getline(original,line)&&executed==6*N);
 }catch(const std::exception&e){std::cerr<<"ABORT independently checked "<<executed<<" "<<e.what()<<"\n";return 1;}
 auto sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
 summary<<"{\"verified_cases\":"<<executed<<",\"verified_blocks\":"<<executed/B<<",\"all_input_and_certificate_sha256_match\":true,\"pass\":"<<total[0]<<",\"counterexample\":"<<total[1]<<",\"refused\":"<<total[2]<<",\"failed\":0,\"seconds\":"<<sec<<"}\n";
 std::cout<<"all "<<executed<<" independent checksum records match, "<<sec<<"s\n";
}
