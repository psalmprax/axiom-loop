#include <bits/stdc++.h>
#include <openssl/sha.h>
using namespace std;using I=long long;
constexpr I TOTAL=16000000000LL;
I mod(I a,I m){I z=a%m;return z<0?z+m:z;}
I inv(I a,I m){if(m==1)return 0;for(I x=1;x<m;x++)if(a*x%m==1)return x;assert(false);return 0;}
struct C{I n=0,e=0,b=0,r=0;void add(int x){n++;if(x==2)e++;else if(x==1)b++;else r++;}};
struct A{int a,b,c,d;};
A dec(I r,int m){A x;x.d=r%m;r/=m;x.c=r%m;r/=m;x.b=r%m;r/=m;x.a=r;return x;}
I rankOf(A x,int m){return (((I)x.a*m+x.b)*m+x.c)*m+x.d;}
// Independent global row congruence generator: no factorization/CRT forms.
map<I,int> row(int m,I take){
 map<I,int> S;
 for(I a=0;a<m;a++)for(I b=0;b<m;b++){
  I gc=gcd(2*a,(I)m),gd=gcd(2*b,(I)m),cs=m/gc,ds=m/gd;
  I h=gcd(a*ds,(I)m),per=m/h;assert(gd%per==0);
  I iv=inv(a*ds/h,per);
  for(I c=0;c<m;c+=cs){
   I rhs=-1-b*c;if(rhs%h)continue;I k0=mod(rhs/h*iv,per);
   for(I k=k0;k<gd;k+=per){
    I d=k*ds,r=((a*m+b)*m+c)*m+d;if(r>=take)continue;
    int cls=(a*c%m==0&&b*d%m==0)?2:1;
    assert(S.emplace(r,cls).second);
   }
  }
 }
 return S;
}
int main(int argc,char**argv){
 string root=argc>1?argv[1]:".";
 ifstream source(root+"/executed_fibers.tsv");string header;getline(source,header);
 ofstream out(root+"/executed_hashes.tsv");out<<"m\tcount\teven\tbilinear_only\tnonintegral\tsha256_rank4_class1_byte_stream\n";
 I sum=0,checked=0;int m=0;C total;
 while(sum<TOTAL){
  m++;I full=(I)m*m*m*m,take=min(full,TOTAL-sum);
  bool exhaustive=m<=64||take<full;I n=exhaustive?take:8192,step=1,start=0;
  if(!exhaustive){step=31627;while(gcd(step,full)!=1)step+=2;start=(I)m*m*271%full;}
  auto S=row(m,take);
  vector<uint8_t> expected;
  if(exhaustive){expected.resize(take);for(auto [k,v]:S)expected[k]=v;}
  SHA256_CTX ctx;SHA256_Init(&ctx);vector<unsigned char> bytes;bytes.reserve(1<<20);C c;
  for(I i=0;i<n;i++){
   I k=exhaustive?i:(start+step*i)%full;A a=dec(k,m);assert(rankOf(a,m)==k);
   // Direct self-pairing from explicit two input basis vectors and their
   // sum: q(e1)=0, q(e2)=0, q(e1+e2)=1.
   I q1=(I)a.a*a.c,q2=(I)a.b*a.d,cross=1+(I)a.a*a.d+(I)a.b*a.c;
   bool b=(2*q1%m==0&&2*q2%m==0&&cross%m==0);
   bool e=(q1%m==0&&q2%m==0&&cross%m==0);
   int actual=e?2:b?1:0;
   int ref=0;if(exhaustive)ref=expected[k];else{auto j=S.find(k);if(j!=S.end())ref=j->second;}
   assert(actual==ref);c.add(actual);
   for(int j=0;j<4;j++)bytes.push_back((k>>(8*j))&255);bytes.push_back(actual);
   if(bytes.size()>=(1<<20)){SHA256_Update(&ctx,bytes.data(),bytes.size());bytes.clear();}
  }
  if(!bytes.empty())SHA256_Update(&ctx,bytes.data(),bytes.size());unsigned char h[32];SHA256_Final(h,&ctx);
  I sm,sn,se,sb,sr,sf,sl,su;source>>sm>>sn>>se>>sb>>sr>>sf>>sl>>su;
  assert(sm==m&&sn==c.n&&se==c.e&&sb==c.b&&sr==c.r);
  out<<m<<"\t"<<c.n<<"\t"<<c.e<<"\t"<<c.b<<"\t"<<c.r<<"\t";
  for(unsigned char x:h)out<<hex<<setw(2)<<setfill('0')<<(int)x;out<<std::dec<<setfill(' ')<<"\n";
  total.n+=c.n;total.e+=c.e;total.b+=c.b;total.r+=c.r;sum+=take;checked++;
  if(m%20==0||m==152)cout<<"m "<<m<<" actual "<<total.n<<"\n"<<flush;
 }
 ofstream rec(root+"/replay-receipt.json");rec<<"{\"actual_matrix_cases_replayed\":"<<total.n<<",\"exact_fiber_counts_equal\":"<<checked<<",\"actual_rank_class_hashes\":"<<checked<<",\"even\":"<<total.e<<",\"bilinear_only\":"<<total.b<<",\"nonintegral\":"<<total.r<<",\"failures\":0}\n";
}
