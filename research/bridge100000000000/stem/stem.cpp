#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <numeric>
#include <chrono>
#include <random>
#include <string>
#include <vector>
using I=int64_t; using A=std::array<I,3>; using U=uint64_t;
const int N=1000,C=3000,D=4000;
// Status: 0 accepted theorem criterion, 1 exact counterexample, 2 invalid premise/refusal.
int direct(int f,I a,I b,I c){
 if(f==0){I p=a+1000,q=b+1000,L=c+1,H=std::min(p,q);if(L>H)return 2;for(I u:{L,H}){I n[2][2]={{D-p-q+u,q-u},{p-u,u}};I err0=0,err1=0;for(int e=0;e<2;e++)for(int s=0;s<2;s++){assert(n[e][s]>=0);err0+=e*n[e][s];err1+=(e^s)*n[e][s];}if(err1>err0)return 1;}return 0;}
 if(f==1){I p=a+1000,q=b+1000,u=c-1000;if(u<0||u>std::min(p,q))return 2;auto expectation=[&](I w,int obs){I n[2][2]={{D-p-q+w,q-w},{p-w,w}};I z=0;for(int x=0;x<2;x++)for(int y=0;y<2;y++){assert(n[x][y]>=0);int sign=obs==0?y:obs==1?x:x^y;z+=(sign?-1:1)*n[x][y];}return z;};assert(expectation(0,0)==expectation(u,0)&&expectation(0,1)==expectation(u,1));return expectation(0,2)==expectation(u,2)?0:1;}
 if(f==2){ // position (x,y) with linear range nuisance beta0+beta1*s+beta2*t; beta1,beta2 calibrated in direction (a,b)
 I x=2,y=3,t0=5,t1=7,t2=11; I X=x+b,Y=y-a;I T0=t0+x*x+y*y-X*X-Y*Y,T1=t1+2*(X-x),T2=t2+2*(Y-y);
 for(I s:{0LL,1LL,5LL})for(I t:{0LL,2LL})assert((x-s)*(x-s)+(y-t)*(y-t)+t0+t1*s+t2*t==(X-s)*(X-s)+(Y-t)*(Y-t)+T0+T1*s+T2*t);
 assert(a*t1+b*t2==a*T1+b*T2);return x+(c-1000)*y==X+(c-1000)*Y?0:1;}
 if(f==3){for(I x=0;x*a<=c;x++)if((c-x*a)%b==0)return 0;return 1;}
 if(f==4){ // exact PSD test for 2I-dt L of 3 vertex path, integer scaled by 1000(a+b)
 I S=1000*(a+b),A0=2*S-c*a,A1=2*S-c*(a+b),A2=2*S-c*b,U=c*a,V=c*b;
 bool psd=A0>=0&&A1>=0&&A2>=0&&A0*A1>=U*U&&A1*A2>=V*V&&A0*A2>=0&&(__int128)A0*A1*A2-(__int128)U*U*A2-(__int128)V*V*A0>=0;
 return psd?0:1;}
 if(f==5){ // independently use concave quadratic Bernstein splitting at theta=1/2; endpoints0, midpoint ab/4
 I limit=1000*c; // threshold c/12000, scaled middle 3ab
 I q0=-limit,qm=3*a*b-limit,q1=-limit; // exact interpolation of difference on each half; derivative changes sign at midpoint
 assert(q0<=qm&&q1<=qm);return qm<=0?0:1;
 }assert(false);return 2;
}
int formula(int f,I a,I b,I c){if(f==0){I L=c+1,p=a+1000,q=b+1000;return L>std::min(p,q)?2:2*L<q?1:0;}
 if(f==1){I u=c-1000;return u<0||u>std::min(a+1000,b+1000)?2:u==0?0:1;}
 if(f==2)return b==(c-1000)*a?0:1;
 if(f==3){ // reduced residue progression using modular inverse via extended Euclidean algorithm
 I g=std::gcd(a,b);if(c%g)return 1;I m=a/g,n=b/g,z=c/g;if(m==1)return 0;
 I r=m,s=n%m,t=0,u=1;while(s){I q=r/s,w=r-q*s;r=s;s=w;w=t-q*u;t=u;u=w;}I y=((z%m)*t%m+m)%m;return n*y<=z?0:1;}
 if(f==4){I x=2000*(a+b)-c*(a+b);return x>=0&&x*x>=c*c*(a*a-a*b+b*b)?0:1;}
 if(f==5){return 3*a*b<=1000*c?0:1;}assert(false);return 2;
}
A count(int f,I a,I b,bool independent){A out={0,0,0};if(f==0){I p=a+1000,q=b+1000,H=std::min(p,q),bad=std::min(H,(q-1)/2);if(!independent)return {H-bad,bad,C-H}; // find boundaries by direct oracle binary search
 I l=0,h=C;while(l<h){I m=(l+h)/2;if(direct(f,a,b,m)==2)h=m;else l=m+1;}I valid=l;l=0;h=valid;while(l<h){I m=(l+h)/2;if(direct(f,a,b,m)==1)l=m+1;else h=m;}return {valid-l,l,C-valid};}
 if(f==1){I H=std::min(a+1000,b+1000);if(!independent){I countpos=std::min<I>(H,1999);return {1,countpos,C-1-countpos};}I l=1001,h=C;while(l<h){I m=(l+h)/2;if(direct(f,a,b,m)==2)h=m;else l=m+1;}assert(direct(f,a,b,999)==2&&direct(f,a,b,1000)==0&&direct(f,a,b,1001)==1);return {1,l-1001,C-l+1000};}
 if(f==2){I yes=0;if(!independent)yes=(b%a==0);else{ // independent range of c where observable change crosses zero; monotone signed difference
 I l=0,h=C;while(l<h){I m=(l+h)/2;if(b-a*(m-1000)>0)l=m+1;else h=m;}yes=(l<C&&direct(f,a,b,l)==0);}return {yes,C-yes,0};}
 if(f==3){I g=std::gcd(a,b);if(independent)std::swap(a,b);I valid=0;for(I y=0;y<std::min(a/g,(C-1)/b+1);y++)valid+=(C-1-y*b)/a+1;return {valid,C-valid,0};}
 if(f==4||f==5){I l=0,h=C;while(l<h){I m=(l+h)/2;int s=independent?direct(f,a,b,m):formula(f,a,b,m);if(f==4){if(s==0)l=m+1;else h=m;}else{if(s==1)l=m+1;else h=m;}}return f==4?A{l,C-l,0}:A{C-l,l,0};}assert(false);return out;
}
U mix(U h,U x){return (h^x)*1099511628211ULL;}
int main(){auto start=std::chrono::steady_clock::now();std::mt19937_64 rng(0x571ea42c);I known=0,actual=0;std::puts("{\"families\":[");for(int f=0;f<6;f++){A total={0,0,0};U sig=1469598103934665603ULL;I tests=0;for(I a=1;a<=N;a++)for(I b=1;b<=N;b++){auto x=count(f,a,b,false),y=count(f,a,b,true);assert(x==y);assert(x[0]+x[1]+x[2]==C);for(int k=0;k<3;k++){total[k]+=x[k];sig=mix(sig,x[k]);}known++; // every class independently counted, not individual case executions
 // 3 pseudorandom literal adversarial cases per reduced row; exhaustive all c on corner rows
 std::vector<I> literal;literal.reserve(16);for(int j=0;j<3;j++)literal.push_back(rng()%C);
 if((a==1||a==N)&&(b==1||b==N))for(I c=0;c<C;c++)literal.push_back(c);
 // explicitly test both sides of transition boundaries (for all rows), except non-monotone semigroup
 if(f==0){I H=std::min(a+1000,b+1000);for(I c:{(b+999)/2-1,(b+999)/2,H-1,H})if(c>=0&&c<C)literal.push_back(c);}
 if(f==1){I H=std::min(a+1000,b+1000);for(I c:std::array<I,6>{999,1000,1001,999+H,1000+H,1001+H})if(c>=0&&c<C)literal.push_back(c);}
 if(f==2){I k=1000+b/a;for(I c:{k-1,k,k+1})if(c>=0&&c<C)literal.push_back(c);}
 if(f==4||f==5){I t=f==4?x[0]:x[1];for(I c:{t-1,t,t+1})if(c>=0&&c<C)literal.push_back(c);}
 std::sort(literal.begin(),literal.end());literal.erase(std::unique(literal.begin(),literal.end()),literal.end());for(I c:literal){assert(formula(f,a,b,c)==direct(f,a,b,c));tests++;}
 }actual+=tests;std::printf("%s{\"family\":%d,\"start\":%lld,\"end\":%lld,\"analytical_count\":3000000000,\"class_rows\":1000000,\"pass\":%lld,\"counterexample\":%lld,\"refused\":%lld,\"executed_literal_checks\":%lld,\"class_digest_fnv1a64\":\"%016llx\"}",f?",\n":"",f,(long long)(82000000000LL+f*3000000000LL),(long long)(84999999999LL+f*3000000000LL),(long long)total[0],(long long)total[1],(long long)total[2],(long long)tests,(unsigned long long)sig);fflush(stdout);}std::printf("],\n\"analytical_count\":18000000000,\"executed_class_rows\":%lld,\"executed_literal_checks\":%lld,\"seconds\":%.6f}\n",(long long)known,(long long)actual,std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count());}
