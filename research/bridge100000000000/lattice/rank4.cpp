#include <bits/stdc++.h>
#include <openssl/sha.h>
using namespace std;using I=long long;
constexpr I TOTAL=16000000000LL;
constexpr int LAST=152, FULLTEST=64;
struct A{int a,b,c,d;bool operator<(const A&x)const{return tie(a,b,c,d)<tie(x.a,x.b,x.c,x.d);}bool operator==(const A&x)const{return tie(a,b,c,d)==tie(x.a,x.b,x.c,x.d);}};
I mod(I a,I m){I q=a%m;return q<0?q+m:q;}
struct E{I g,x,y;};
E eg(I a,I b){I x=1,y=0,u=0,v=1;while(b){I q=a/b,r=a%b;a=b;b=r;I z=x-q*u;x=u;u=z;z=y-q*v;y=v;v=z;}return a<0?E{-a,-x,-y}:E{a,x,y};}
I inv(I a,I m){if(m==1)return 0;auto e=eg(a,m);assert(e.g==1);return mod(e.x,m);}
struct F{int p,e,q;};
vector<F> factor(int m){vector<F> f;for(int p=2;p*p<=m;p++)if(m%p==0){int e=0,q=1;while(m%p==0){m/=p;e++;q*=p;}f.push_back({p,e,q});}if(m>1)f.push_back({m,1,m});return f;}
I phi(int m){int r=m;for(auto f:factor(m))r-=r/f.p;return r;}
I rankOf(A a,int m){return (((I)a.a*m+a.b)*m+a.c)*m+a.d;}
A decode(I v,int m){A a{};a.d=v%m;v/=m;a.c=v%m;v/=m;a.b=v%m;v/=m;a.a=v;assert(a.a<m);return a;}
I modsize(int m){return (I)m*m*m*m;}
// Direct independent pairing. q(x)+q(Ax) at e1,e2,e1+e2;
// and b on e1/e2. All conditions use original hyperbolic q and b.
int direct(A x,int m){
 I q1=(I)x.a*x.c,q2=(I)x.b*x.d;
 I qsum=1+(I)(x.a+x.b)*(x.c+x.d);
 bool even=mod(q1,m)==0&&mod(q2,m)==0&&mod(qsum,m)==0;
 I off=1+(I)x.a*x.d+(I)x.b*x.c;
 bool bil=mod(2*q1,m)==0&&mod(2*q2,m)==0&&mod(off,m)==0;
 assert(!even||bil);return even?2:bil?1:0;
}
// Primary explicit template criterion, not global matrix product.
int local(A x,F f){
 int m=f.q,a=x.a%m,b=x.b%m,c=x.c%m,d=x.d%m;
 if(f.p==2&&f.e==1){
  bool bil=((a*d-b*c)&1)!=0;
  bool even=(a==1&&d==1&&b==0&&c==0)||(b==1&&c==1&&a==0&&d==0);
  assert(!even||bil);return even?2:bil?1:0;
 }
 bool diag=(gcd(a,m)==1&&mod((I)a*d,m)==m-1);
 bool anti=(gcd(b,m)==1&&mod((I)b*c,m)==m-1);
 bool even=(diag&&b==0&&c==0)||(anti&&a==0&&d==0);
 if(f.p!=2)return even?2:0;
 int h=m/2;
 bool bil=(diag&&(b==0||b==h)&&(c==0||c==h))||(anti&&(a==0||a==h)&&(d==0||d==h));
 assert(!even||bil);return even?2:bil?1:0;
}
int primary(A x,const vector<F>&f){int z=2;for(auto a:f){z=min(z,local(x,a));if(!z)break;}return z;}
vector<A> localAllowed(F f){
 int m=f.q;vector<A> r;
 if(f.p==2&&f.e==1){
  for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++)for(int d=0;d<2;d++)if((a*d-b*c)&1)r.push_back({a,b,c,d});
 }else for(int u=0;u<m;u++)if(gcd(u,m)==1){
  int v=mod(-inv(u,m),m);
  if(f.p==2){
   for(int h:{0,m/2})for(int k:{0,m/2}){r.push_back({u,h,k,v});r.push_back({h,u,v,k});}
  }else{r.push_back({u,0,0,v});r.push_back({0,u,v,0});}
 }
 sort(r.begin(),r.end());assert(adjacent_find(r.begin(),r.end())==r.end());
 I want=(f.p==2?(f.e==1?6:8*phi(m)):2*phi(m));assert((I)r.size()==want);
 return r;
}
vector<A> allowed(int m,const vector<F>&f){
 vector<A> r{{0,0,0,0}};
 for(auto a:f){
  I e=(m/a.q)*inv(m/a.q,a.q)%m;
  vector<A> z,loc=localAllowed(a);z.reserve(r.size()*loc.size());
  for(auto x:r)for(auto y:loc)z.push_back({(int)mod(x.a+e*y.a,m),(int)mod(x.b+e*y.b,m),(int)mod(x.c+e*y.c,m),(int)mod(x.d+e*y.d,m)});
  r.swap(z);
 }
 sort(r.begin(),r.end());assert(adjacent_find(r.begin(),r.end())==r.end());return r;
}
using M=array<array<I,4>,4>;
M mul(const M&a,const M&b){M r{};for(int i=0;i<4;i++)for(int j=0;j<4;j++)for(int k=0;k<4;k++)r[i][j]+=a[i][k]*b[k][j];return r;}
M tr(M a){for(int i=0;i<4;i++)for(int j=0;j<i;j++)swap(a[i][j],a[j][i]);return a;}
I det4(M a){
 I prev=1,sign=1;
 for(int k=0;k<3;k++){
  int p=k;while(p<4&&a[p][k]==0)p++;if(p==4)return 0;
  if(p!=k){swap(a[p],a[k]);sign=-sign;}
  I pivot=a[k][k];
  for(int i=k+1;i<4;i++){for(int j=k+1;j<4;j++){I x=a[i][j]*pivot-a[i][k]*a[k][j];assert(x%prev==0);a[i][j]=x/prev;}a[i][k]=0;}prev=pivot;
 }return sign*a[3][3];
}
I dot(const M&G,const array<I,4>&u,const array<I,4>&v){I z=0;for(int i=0;i<4;i++)for(int j=0;j<4;j++)z+=u[i]*G[i][j]*v[j];return z;}
array<I,4> col(const M&A,int j){return {A[0][j],A[1][j],A[2][j],A[3][j]};}
void setcol(M&A,int j,array<I,4>v){for(int i=0;i<4;i++)A[i][j]=v[i];}
array<I,4> add(array<I,4>a,const array<I,4>&b,I k){for(int i=0;i<4;i++)a[i]+=k*b[i];return a;}
// Verify actual overlattice basis for each analytic allowed graph, and
// construct literal U⊕U isometry for every even graph.
bool literal(A x,int m,int cls){
 M G{};G[0][1]=G[1][0]=G[2][3]=G[3][2]=m;
 // Numerator columns of [J e_i; J A e_i]/m, plus original second summand.
 M N{};N[1][0]=1;N[0][1]=1;N[2][0]=x.c;N[3][0]=x.a;N[2][1]=x.d;N[3][1]=x.b;N[2][2]=m;N[3][3]=m;
 assert(abs(det4(N))==(I)m*m);
 M H=mul(mul(tr(N),G),N);
 for(auto &r:H)for(auto &u:r){assert(u%((I)m*m)==0);u/=((I)m*m);}
 assert(det4(H)==1);
 assert(H[0][0]==2LL*x.a*x.c/m&&H[1][1]==2LL*x.b*x.d/m&&H[0][1]==(1LL+(I)x.a*x.d+(I)x.b*x.c)/m);
 assert(H[0][2]==x.a&&H[0][3]==x.c&&H[1][2]==x.b&&H[1][3]==x.d&&H[2][3]==m);
 bool even=true;for(int i=0;i<4;i++)even&=H[i][i]%2==0;assert(even==(cls==2));
 assert(gcd((I)m,abs((I)x.a*x.d-(I)x.b*x.c))==1);
 // Original first/second summands embed primitively: graph projection
 // on first factors is bijective, second A invertible; explicit containment.
 array<I,4> u{0,m,-x.d,-x.b}; // e1 of original first summand
 array<I,4> v{m,0,-x.c,-x.a}; // e2 of original first summand
 assert(dot(H,u,u)==0&&dot(H,v,v)==0&&dot(H,u,v)==m);
 if(!even)return false;
 array<I,4> h{1,0,0,0};assert(dot(H,u,h)==1);
 h=add(h,u,-dot(H,h,h)/2);assert(dot(H,h,h)==0&&dot(H,u,h)==1);
 // Complete u=(0,m,-d,-b) to a basis with x1 as other vector.
 // Build unimodular 3×3 row map R reducing primitive (m,-d,-b) to e1,
 // and maintain inverse S by inverse column operations.
 array<I,3> a{m,-x.d,-x.b};array<array<I,3>,3> S{};
 for(int i=0;i<3;i++)S[i][i]=1;
 for(int i=1;i<3;i++){
  if(a[i]==0)continue;I p=a[0],q=a[i];E e=eg(p,q);I g=e.g;
  // rows transform [[x,y],[-q/g,p/g]], inverse [[p/g,-y],[q/g,x]]
  for(int k=0;k<3;k++){I z=S[k][0],w=S[k][i];S[k][0]=z*(p/g)+w*(q/g);S[k][i]=-z*e.y+w*e.x;}
  a[0]=g;a[i]=0;
 }
 assert(a[0]==1);
 for(int i=0;i<3;i++)assert(S[i][0]==u[i+1]);
 array<I,4> z1{0,S[0][1],S[1][1],S[2][1]},z2{0,S[0][2],S[1][2],S[2][2]};
 // Orthogonal projections stay integral because u·h=1 and norms vanish.
 auto proj=[&](array<I,4> z){I hu=dot(H,h,z),uu=dot(H,u,z);return add(add(z,u,-hu),h,-uu);};
 z1=proj(z1);z2=proj(z2);
 M T{};setcol(T,0,u);setcol(T,1,h);setcol(T,2,z1);setcol(T,3,z2);assert(abs(det4(T))==1);
 I aa=dot(H,z1,z1)/2,bb=dot(H,z1,z2),cc=dot(H,z2,z2)/2;
 assert(bb*bb-4*aa*cc==1);
 I r,s;if(aa==0){r=1;s=0;}else{r=-bb+1;s=2*aa;I g=gcd(abs(r),abs(s));r/=g;s/=g;}
 E e=eg(r,s);assert(e.g==1);I w=-e.y,y=e.x;
 auto U=add(array<I,4>{},z1,r);U=add(U,z2,s);
 auto V=add(array<I,4>{},z1,w);V=add(V,z2,y);
 I pair=dot(H,U,V);assert(abs(pair)==1&&dot(H,U,U)==0);
 if(pair<0)for(auto&j:V)j=-j;
 V=add(V,U,-dot(H,V,V)/2);assert(dot(H,U,V)==1&&dot(H,V,V)==0);
 setcol(T,2,U);setcol(T,3,V);assert(abs(det4(T))==1);
 M Q=mul(mul(tr(T),H),T);
 M Hyper{};Hyper[0][1]=Hyper[1][0]=Hyper[2][3]=Hyper[3][2]=1;assert(Q==Hyper);
 return true;
}
struct C{I n=0,e=0,b=0,r=0;void add(int x){n++;if(x==2)e++;else if(x==1)b++;else r++;}void out(ostream&o)const{o<<"{\"n\":"<<n<<",\"pass_even\":"<<e<<",\"counterexample_bilinear_only\":"<<b<<",\"refused_nonintegral\":"<<r<<"}";}};
int main(int argc,char**argv){
 string root=argc>1?argv[1]:".";
 ofstream atlas(root+"/analytic_fibers.tsv"),tests(root+"/executed_fibers.tsv"),witness(root+"/witnesses.jsonl");
 atlas<<"m\tcount_in_domain\teven\tbilinear_only\tnonintegral\tfull_even_formula\tfull_bilinear_formula\tcomplete\n";
 tests<<"m\tactual_matrix_tests\teven\tbilinear_only\tnonintegral\tfull_domain_test\tadmitted_literal_tests\tU2_isometries\n";
 C all,actual;I sum=0,lit=0,uiso=0,samples=0,complete=0;bool gotE=false,gotB=false,gotR=false;
 for(int m=1;sum<TOTAL;m++){
  I full=modsize(m),take=min(full,TOTAL-sum);auto f=factor(m);auto list=allowed(m,f);
  I qe=phi(m)*(1LL<<f.size()),qb=qe;for(auto p:f)if(p.p==2)qb*=p.e==1?3:4;
  assert((I)list.size()==qb);
  I eFull=0,eCount=0,bCount=0,localLit=0,localU=0;
  for(A a:list){
   int cl=direct(a,m);assert(cl>0&&cl==primary(a,f));eFull+=cl==2;
   if(rankOf(a,m)>=take)continue;
   eCount+=cl==2;bCount+=cl==1;localLit++;localU+=literal(a,m,cl);
   if((cl==2&&!gotE&&m>1)||(cl==1&&!gotB)){if(cl==2)gotE=true;else gotB=true;
    witness<<"{\"m\":"<<m<<",\"a\":"<<a.a<<",\"b\":"<<a.b<<",\"c\":"<<a.c<<",\"d\":"<<a.d<<",\"classification\":"<<cl<<",\"graph_order\":"<<(I)m*m<<",\"overlattice_det\":1}\n";}
  }
  assert(eFull==qe);
  if(take==full){assert(eCount==qe&&eCount+bCount==qb);complete++;}
  C est{take,eCount,bCount,take-eCount-bCount};
  all.n+=est.n;all.e+=est.e;all.b+=est.b;all.r+=est.r;lit+=localLit;uiso+=localU;
  atlas<<m<<"\t"<<take<<"\t"<<est.e<<"\t"<<est.b<<"\t"<<est.r<<"\t"<<qe<<"\t"<<qb<<"\t"<<(take==full)<<"\n";
  // Complete finite matrices for low m, and the final clipped prefix. High
  // complete fibers: coprime-stride sample 8192 distinct ranks; no IDs repeated.
  C observed;bool exhaustive=m<=FULLTEST||take<full;
  I count=exhaustive?take:min<I>(8192,take),step=1,start=0;
  if(!exhaustive){step=31627;while(gcd(step,full)!=1)step+=2;start=(I)m*m*271%full;samples+=count;}
  for(I i=0;i<count;i++){
   I k=exhaustive?i:(start+step*i)%full;A a=decode(k,m);assert(rankOf(a,m)==k);
   int d=direct(a,m),p=primary(a,f);assert(d==p);observed.add(d);
   if(d==0&&!gotR){gotR=true;witness<<"{\"m\":"<<m<<",\"a\":"<<a.a<<",\"b\":"<<a.b<<",\"c\":"<<a.c<<",\"d\":"<<a.d<<",\"classification\":0}\n";}
  }
  if(exhaustive)assert(observed.e==est.e&&observed.b==est.b&&observed.r==est.r&&observed.n==est.n);
  actual.n+=observed.n;actual.e+=observed.e;actual.b+=observed.b;actual.r+=observed.r;
  tests<<m<<"\t"<<observed.n<<"\t"<<observed.e<<"\t"<<observed.b<<"\t"<<observed.r<<"\t"<<exhaustive<<"\t"<<localLit<<"\t"<<localU<<"\n";
  sum+=take;
  if(m%10==0||m==LAST)cout<<"m "<<m<<" analytic "<<sum<<" actual "<<actual.n<<" literal "<<lit<<"\n"<<flush;
 }
 assert(sum==TOTAL&&all.n==TOTAL&&all.n==all.e+all.b+all.r&&lit==all.e+all.b&&uiso==all.e);
 ofstream out(root+"/receipt.json");out<<"{\"analytical_coverage\":"<<TOTAL<<",\"analytic_counts\":";all.out(out);
 out<<",\"complete_moduli\":"<<complete<<",\"partial_modulus\":"<<LAST<<",\"actual_matrix_tests\":";actual.out(out);
 out<<",\"actual_complete_low_moduli\":"<<FULLTEST<<",\"actual_high_stride_tests\":"<<samples<<",\"actual_final_prefix_tests\":"<<TOTAL-15961635596LL<<",\"actual_admitted_literal_basis_tests\":"<<lit<<",\"actual_even_U2_isometries\":"<<uiso<<",\"failures\":0}\n";
}
