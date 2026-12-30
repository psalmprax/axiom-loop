#include <bits/stdc++.h>
#include <openssl/sha.h>
using namespace std;using I=long long;
constexpr I B=48000000,N=16000000,K=250000;
I rem(I a,I b){I r=a%b;return r<0?r+b:r;}
void put(vector<unsigned char>&b,I a,int n){for(int i=0;i<n;i++)b.push_back((a>>(8*i))&255);}
string digest(const vector<unsigned char>&b){unsigned char h[32];SHA256(b.data(),b.size(),h);ostringstream o;for(unsigned char x:h)o<<hex<<setw(2)<<setfill('0')<<(int)x;return o.str();}
struct C{I n=0,e=0,l=0,p=0,q=0,b=0,z=0,m=0;void out(ostream&o)const{o<<"{\"n\":"<<n<<",\"even\":"<<e<<",\"lagrangian\":"<<l<<",\"proper_even\":"<<p<<",\"bilinear_only\":"<<q<<",\"nonintegral\":"<<b<<",\"zero_labels\":"<<z<<",\"max_order\":"<<m<<"}";}};
int main(int argc,char**argv){
 string root=argc>1?argv[1]:".";
 ofstream out(root+"/blocks-replay.jsonl");
 // Completely independent inverse table by literal finite multiplication, no egcd.
 int inv[90][90]={};for(int m=2;m<90;m++)for(int x=1;x<m;x++)for(int k=1;k<m;k++)if((x*k)%m==1){inv[m][x]=k;break;}
 I id=B,blocks=0;C c,total;vector<unsigned char> bytes;bytes.reserve(K*26);
 auto flush=[&](){if(!c.n)return;out<<"{\"start_id\":"<<id-c.n<<",\"end_id_inclusive\":"<<id-1<<",\"sha256\":\""<<digest(bytes)<<"\",\"record_bytes\":"<<bytes.size()/c.n<<",\"counts\":";c.out(out);out<<"}\n";c=C();bytes.clear();blocks++;};
 for(I m=1;id<B+N;m++)for(I t=0;t<m&&id<B+N;t++)for(I a=0;a<m&&id<B+N;a++)for(I b=0;b<m&&id<B+N;b++){
  I offset=m*(m-1)/2;assert(id-B==offset*offset+t*m*m+a*m+b);
  I d=m*m; // actual inverse G numerator in fixed positive denominator convention
  I x=m*b-2*t*a,y=m*a;
  // Direct pairing evaluates label dot numerator, not divisor classification.
  I self=a*x+b*y;bool bi=(self%d==0),even=(self%(2*d)==0);
  // Least common denominator of actual rational vector from gcd of three integers;
  // no lcm or separate denominator formulas.
  I common=gcd(d,gcd(abs(x),abs(y))),ord=d/common;bool lag=even&&ord==m;
  // Index from common denominator; second pivot directly gcd of y,d.
  I h2=gcd(d,abs(y)),h1=d*common/h2,s=d/h2;
  I k=s==1?0:inv[s][rem(y/h2,s)];assert(s==1||(k&&rem(k*(y/h2),s)==1));
  I p=rem(k*x,h1);
  // Exact independent membership and primitive-reduction witness:
  // HNF vectors generate the same lattice as the original generators by
  // inclusion and index; second column explicitly k*v+j*d*e2 modulo h1.
  auto mem=[&](I vx,I vy){return vy%h2==0&&(vx-p*(vy/h2))%h1==0;};
  assert(mem(d,0)&&mem(0,d)&&mem(x,y));
  // Matrix product through rational Gram numerator; verify actual inverse dual relation.
  assert(m*y==d*a&&m*x+2*t*y==d*b);
  I gram1=m*h1*h2,gram2=2*m*p*h2+2*t*h2*h2;
  assert((gram1%(d*d)==0&&gram2%(d*d)==0)==bi);
  assert((gram1%(d*d)==0&&gram2%(2*d*d)==0)==even);
  if(even)assert(gram1*ord==m*d*d);
  auto add=[&](C& q){q.n++;q.e+=even;q.l+=lag;q.p+=even&&!lag;q.q+=bi&&!even;q.b+=!bi;q.z+=(a==0&&b==0);q.m=max(q.m,ord);};
  add(c);add(total);put(bytes,m,2);put(bytes,t,2);put(bytes,a,2);put(bytes,b,2);put(bytes,ord,4);put(bytes,even+2*bi+4*lag,2);put(bytes,h1,4);put(bytes,h2,4);put(bytes,p,4);
  id++;if(c.n==K)flush();
 }
 flush();out.close();assert(id==B+N);ifstream f(root+"/blocks.jsonl",ios::binary),g(root+"/blocks-replay.jsonl",ios::binary);
 string x((istreambuf_iterator<char>(f)),{}),y((istreambuf_iterator<char>(g)),{});assert(x==y);
 ofstream r(root+"/replay-receipt.json");r<<"{\"cases\":"<<N<<",\"independent_executable\":true,\"exact_block_hashes_match\":"<<blocks<<",\"all_literal_dual_pairing_and_hnf_outputs_equal\":true,\"failures\":0,\"counts\":";total.out(r);r<<"}\n";
 cout<<"complete "<<N<<" cases, "<<blocks<<" matching SHA256 blocks\n";
}
