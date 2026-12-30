#include <bits/stdc++.h>
#include <openssl/sha.h>
using namespace std;
using i64=long long;
constexpr i64 BEGIN=48000000, TOTAL=16000000, BLOCK=250000;
struct E{ i64 g,x,y; };
E egcd(i64 a,i64 b){
 i64 x=1,y=0,u=0,v=1;
 while(b){i64 q=a/b,r=a%b;a=b;b=r; i64 z=x-q*u;x=u;u=z;z=y-q*v;y=v;v=z;}
 if(a<0)return {-a,-x,-y};return {a,x,y};
}
i64 mod(i64 a,i64 m){assert(m>0);i64 b=a%m;return b<0?b+m:b;}
int phi(int n){int r=n;for(int p=2;p*p<=n;p++)if(n%p==0){r-=r/p;while(n%p==0)n/=p;}if(n>1)r-=r/n;return r;}
pair<i64,i64> predicted(int m,int t){
 // Refined divisor theorem for isotropic elements and cyclic Lagrangian generators.
 i64 iso=0,lag=0;
 for(int d=1;d<=m;d++)if(m%d==0&&t%d==0){
  int g=m/d,z=t/d;iso+=(i64)phi(d)*g;
  if(gcd(gcd(g,d),z)!=1)continue;
  int q=g,c=g;
  for(int p=2;p*p<=q;p++)if(q%p==0){if(d%p)c-=c/p;while(q%p==0)q/=p;}
  if(q>1&&d%q)c-=c/q;
  lag+=(i64)phi(d)*c;
 }
 return {iso,lag};
}
struct CaseResult{
 int order; bool even,bilinear,lag;
 i64 h1,h2,c,gram12n,gram22n,den;
};
CaseResult classify(int m,int t,int a,int b){
 i64 d=(i64)m*m;
 // Main valuation/divisor classification uses a=g*a', m=g*s.
 int g=gcd(m,a),s=m/g,aa=a/g;
 bool even=(t%s==0 && mod(b-(i64)(t/s)*aa,s)==0);
 bool lag=even && gcd((i64)g,mod(b-2*(i64)(t/s)*aa,g))==1;
 // Independent direct dual label: G^-1(a,b)=((m b-2t a)/m^2,a/m).
 i64 vx=(i64)m*b-2LL*t*a,vy=(i64)m*a;
 i64 qnum=(i64)a*(m*(i64)b-(i64)t*a);
 bool ev2=mod(qnum,d)==0,bi=mod(2*qnum,d)==0;
 assert(even==ev2);
 i64 o1=d/gcd(d,abs(vx)),o2=m/gcd(m,a),ord=lcm(o1,o2);
 // Independent gcd of all maximal minors of [dI|v].
 i64 gi=gcd(d*d,gcd(abs(d*vx),abs(d*vy)));assert(gi>0&&d*d/gi==ord);
 assert(lag==(ev2&&ord==m));
 // Explicit HNF of dL_H, using extended gcd in bottom row.
 E z=egcd(d,vy);i64 h2=z.g;
 assert(z.x*d+z.y*vy==h2);
 i64 h1=gcd(d,abs(vx*(d/h2))),c=mod(z.y*vx,h1);
 // Independent literal inclusion of all 3 generators, determinant matches minor oracle.
 auto in=[&](i64 x,i64 y){return y%h2==0&&mod(x-c*(y/h2),h1)==0;};
 assert(in(d,0)&&in(0,d)&&in(vx,vy));
 assert(h1*h2==gi);
 // Actual Gram B^T G B / d^2 for B=[[h1,c],[0,h2]].
 i64 den=d*d, p=(i64)m*h1*h2, q=2*((i64)m*c*h2+(i64)t*h2*h2);
 bool intG=(p%den==0&&q%den==0),evenG=intG&&(q%(2*den)==0);
 assert(intG==bi && evenG==ev2);
 if(ev2){
  i64 k=p/den,norm=q/(2*den);assert(k*ord==m);
  assert(-k*k*ord*ord==-d);
  if(lag){
   // Integral basis shear v -> v-norm*u makes Gram exactly hyperbolic plane.
   assert(k==1&&2*norm-2*norm*k==0);
  }
 }
 return {(int)ord,ev2,bi,lag,h1,h2,c,p,q,den};
}
// Fixed little-endian 16/32-bit bytes, input and literal outputs only; no ID nonce.
void put16(vector<unsigned char>&b,uint16_t x){b.push_back(x&255);b.push_back(x>>8);}
void put32(vector<unsigned char>&b,uint32_t x){for(int k=0;k<4;k++)b.push_back((x>>(8*k))&255);}
string hashbytes(const vector<unsigned char>&b){
 unsigned char h[SHA256_DIGEST_LENGTH];SHA256(b.data(),b.size(),h);ostringstream o;
 for(auto x:h)o<<hex<<setw(2)<<setfill('0')<<(int)x;return o.str();
}
struct Count{
 i64 n=0,even=0,lag=0,proper=0,bilinear=0,bad=0,zero=0,maxorder=0;
 void add(const CaseResult&r,int a,int b){n++;even+=r.even;lag+=r.lag;proper+=r.even&&!r.lag;bilinear+=r.bilinear&&!r.even;bad+=!r.bilinear;zero+=(a==0&&b==0);maxorder=max(maxorder,(i64)r.order);}
 void print(ostream&o)const{o<<"{\"n\":"<<n<<",\"even\":"<<even<<",\"lagrangian\":"<<lag<<",\"proper_even\":"<<proper<<",\"bilinear_only\":"<<bilinear<<",\"nonintegral\":"<<bad<<",\"zero_labels\":"<<zero<<",\"max_order\":"<<maxorder<<"}";}
};
int main(int argc,char**argv){
 string root=argc>1?argv[1]:".";
 ofstream blocks(root+"/blocks.jsonl"),fib(root+"/fibers.tsv"),witness(root+"/witnesses.jsonl");
 fib<<"m\tt\tcases\tq_isotropic\tcyclic_lagrangian_generators\tpredicted_q\tpredicted_lag\tcomplete\n";
 vector<unsigned char> bytes;bytes.reserve(BLOCK*32);
 Count all,block; i64 id=BEGIN,hashes=0,fullfib=0,partialfib=0,genformula=0,splitformula=0;
 bool gotlag=false,gotproper=false,gotbil=false,gotbad=false;
 auto emitWitness=[&](int m,int t,int a,int b,const CaseResult&r,const string&kind){
  witness<<"{\"id\":"<<id<<",\"m\":"<<m<<",\"t\":"<<t<<",\"a\":"<<a<<",\"b\":"<<b<<",\"order\":"<<r.order<<",\"kind\":\""<<kind<<"\",\"even\":"<<r.even<<",\"bilinear\":"<<r.bilinear<<",\"lagrangian\":"<<r.lag<<",\"hnf\":["<<r.h1<<","<<r.c<<","<<r.h2<<"],\"gram_numer\":["<<r.gram12n<<","<<r.gram22n<<"],\"gram_den\":"<<r.den<<"}\n";
 };
 auto flush=[&](){
  if(!block.n)return;
  blocks<<"{\"start_id\":"<<(id-block.n)<<",\"end_id_inclusive\":"<<(id-1)<<",\"sha256\":\""<<hashbytes(bytes)<<"\",\"record_bytes\":"<<(bytes.size()/block.n)<<",\"counts\":";
  block.print(blocks);blocks<<"}\n";hashes++;bytes.clear();block=Count();
 };
 for(int m=1;id<BEGIN+TOTAL;m++){
  for(int t=0;t<m&&id<BEGIN+TOTAL;t++){
   Count f;
   for(int a=0;a<m&&id<BEGIN+TOTAL;a++)for(int b=0;b<m&&id<BEGIN+TOTAL;b++){
    auto r=classify(m,t,a,b);
    all.add(r,a,b);block.add(r,a,b);f.add(r,a,b);
    if(!gotlag&&r.lag&&m>1){gotlag=true;emitWitness(m,t,a,b,r,"even_unimodular");}
    if(!gotproper&&r.even&&!r.lag&&r.order>1){gotproper=true;emitWitness(m,t,a,b,r,"proper_isotropic_not_unimodular");}
    if(!gotbil&&r.bilinear&&!r.even){gotbil=true;emitWitness(m,t,a,b,r,"bilinear_not_even");}
    if(!gotbad&&!r.bilinear){gotbad=true;emitWitness(m,t,a,b,r,"nonintegral_pairing");}
    put16(bytes,m);put16(bytes,t);put16(bytes,a);put16(bytes,b);
    put32(bytes,r.order);put16(bytes,(int)r.even|((int)r.bilinear<<1)|((int)r.lag<<2));
    put32(bytes,r.h1);put32(bytes,r.h2);put32(bytes,r.c); // 26 bytes each
    id++;if(block.n==BLOCK)flush();
   }
   auto [q,l]=predicted(m,t);bool complete=f.n==(i64)m*m;
   if(complete){assert(f.even==q&&f.lag==l);assert(l%phi(m)==0);fullfib++;genformula++;
    if(t==0){int x=m,w=0;for(int p=2;p*p<=x;p++)if(x%p==0){w++;while(x%p==0)x/=p;}if(x>1)w++;
     assert(l/phi(m)==(1LL<<w));splitformula++;
    }
   }else partialfib++;
   fib<<m<<"\t"<<t<<"\t"<<f.n<<"\t"<<f.even<<"\t"<<f.lag<<"\t"<<q<<"\t"<<l<<"\t"<<complete<<"\n";
  }
 }
 flush();
 assert(id==BEGIN+TOTAL&&all.n==TOTAL&&all.even==all.lag+all.proper&&all.even+all.bilinear+all.bad==TOTAL);
 ofstream out(root+"/receipt.json");out<<"{\"start_id\":"<<BEGIN<<",\"end_id_inclusive\":"<<(id-1)<<",\"cases\":"<<TOTAL<<",\"failures\":0,\"block_hashes\":"<<hashes<<",\"complete_fibers\":"<<fullfib<<",\"partial_fibers\":"<<partialfib<<",\"divisor_formula_checks\":"<<genformula<<",\"split_unitary_divisor_checks\":"<<splitformula<<",\"counts\":";all.print(out);
 out<<",\"independent_dual_denominator_checks\":"<<TOTAL<<",\"independent_maximal_minor_checks\":"<<TOTAL<<",\"literal_hnf_gram_checks\":"<<TOTAL<<",\"hyperbolic_unimodular_basis_checks\":"<<all.lag<<"}\n";
 all.print(cout);cout<<" fullfib "<<fullfib<<" partialfib "<<partialfib<<" hashes "<<hashes<<"\n";
}
