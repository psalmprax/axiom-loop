#include <bits/stdc++.h>
#include <openssl/sha.h>
using namespace std; using U=uint64_t;
struct M{int a,b,c,d;};
M I{1,0,0,1}; 
int rm(int x,int y){int r=0; for(int j=0;j<3;j++)if(y>>j&1)r^=x<<j; return r&7;}
M mm(M x,M y){return {rm(x.a,y.a)^rm(x.b,y.c),rm(x.a,y.b)^rm(x.b,y.d),rm(x.c,y.a)^rm(x.d,y.c),rm(x.c,y.b)^rm(x.d,y.d)};}
int enc(M x){return x.a|(x.b<<3)|(x.c<<6)|(x.d<<9);}
M dec(int x){return {x&7,x>>3&7,x>>6&7,x>>9&7};}
int det(M x){return rm(x.a,x.d)^rm(x.b,x.c);}
M inv(M x){int k=1;while(rm(k,det(x))!=1)++k;return {rm(k,x.d),rm(k,x.b),rm(k,x.c),rm(k,x.a)};}
int brank(vector<U> a){U piv[64]{};int r=0;for(U x:a)while(x){int k=63-__builtin_clzll(x);if(piv[k])x^=piv[k];else{piv[k]=x;r++;break;}}return r;}
vector<U> ker(vector<U> a,int d){int r=0; vector<int> p; for(int j=0;j<d;j++){int k=r;while(k<(int)a.size()&&!(a[k]>>j&1))k++;if(k==(int)a.size())continue;swap(a[r],a[k]);for(int i=0;i<(int)a.size();i++)if(i!=r&&(a[i]>>j&1))a[i]^=a[r];p.push_back(j);r++;} vector<U> out;for(int j=0;j<d;j++)if(find(p.begin(),p.end(),j)==p.end()){U z=1ULL<<j;for(int i=0;i<r;i++)if(a[i]>>j&1)z|=1ULL<<p[i];out.push_back(z);}return out;}
int applyN(int x,int t){int y=0;for(int j=0;j<2;j++)y|=((x>>(3*j)&3)<<1)<<(3*j);for(int j=0;j<t;j++)y|=((x>>(6+2*j)&1)<<1)<<(6+2*j);return y;}
// Independent oracle: literal coefficient index, no ring multiplication or inverse in construction.
int basis(M x,int j,int d){if(j>=6)return 1<<j;int s=j/3,k=j%3,p[2][2]={{x.a,x.b},{x.c,x.d}},y=0;for(int r=0;r<2;r++)for(int l=0;l<3-k;l++)if(p[r][s]>>l&1)y|=1<<(3*r+k+l);return y;}
array<int,3> direct(M A,M B,M C,M D,int t){int d=6+2*t;M ms[]={A,B,C,D};vector<U> rows; for(int q=0;q<4;q++){auto x=ms[q];vector<U> eq(d);for(int j=0;j<d;j++)eq[j]=1ULL<<(((q+1)%4)*d+j);
for(int j=0;j<d;j++){int w=basis(x,j,d);for(int k=0;k<d;k++)if(w>>k&1)eq[k]^=1ULL<<(q*d+j);}
rows.insert(rows.end(),eq.begin(),eq.end());}
auto K=ker(rows,4*d);
for(U x:K){
 U nx=0; for(int ch=0;ch<4;ch++) nx|=U(applyN((x>>(ch*d))&((1<<d)-1),t))<<(ch*d);
 for(U row:rows){assert(!__builtin_parityll(row&x));assert(!__builtin_parityll(row&nx));}
}
vector<U> P,N,N2;for(U x:K){int z=x&((1<<d)-1);P.push_back(z);N.push_back(applyN(z,t));N2.push_back(applyN(applyN(z,t),t));}
assert(brank(P)==(int)K.size());
for(int ch=0;ch<4;ch++){vector<U> z;for(U x:K)z.push_back((x>>(ch*d))&((1<<d)-1));assert(brank(z)==(int)K.size());}
return {(int)K.size(),brank(N),brank(N2)};}
string hexhash(unsigned char *x){ostringstream s;for(int j=0;j<32;j++)s<<hex<<setfill('0')<<setw(2)<<(int)x[j];return s.str();}
int main(int argc,char**argv){int N=argc>1?atoi(argv[1]):10000;assert(N>0&&N<=1000000000);vector<M> g;int verified=0;for(int i=0;i<4096;i++){M x=dec(i);vector<U> z;for(int j=0;j<6;j++)z.push_back(basis(x,j,6));bool valid=brank(z)==6;assert(valid==(bool)(det(x)&1));if(valid){assert(enc(mm(x,inv(x)))==enc(I));g.push_back(x);verified++;}}
assert(g.size()==1536); M H[]={I,{3,0,0,3},{5,0,0,5},{1,2,0,1}};
long long pass=0,counter=0;ofstream out("receipts.jsonl");auto start=chrono::steady_clock::now();
for(int t=0;t<4;t++)for(int h=0;h<4;h++){
SHA256_CTX sh,so;SHA256_Init(&sh);SHA256_Init(&so);int p=0,c=0;array<int,3> expected;
if(h==0)expected={6+2*t,4+t,2};if(h==1)expected={2+2*t,t,0};if(h==2)expected={4+2*t,2+t,0};if(h==3)expected={4+2*t,2+t,1};
for(int i=0;i<N;i++){const uint64_t k=(uint64_t(i)*999983+uint64_t(t*4+h)*32452843)%1000000000; M A=g[k/1000000],B=g[k/1000%1000],C=g[k%1000];M D=mm(H[h],inv(mm(C,mm(B,A))));assert(enc(mm(D,mm(C,mm(B,A))))==enc(H[h]));
auto got=direct(A,B,C,D,t);if(got!=expected){cerr<<"FAIL "<<t<<" "<<h<<" "<<k<<endl;return 1;} // exact raw kernel and all projection ranks
uint16_t inp[]={uint16_t(t),uint16_t(enc(A)),uint16_t(enc(B)),uint16_t(enc(C)),uint16_t(enc(D))};SHA256_Update(&sh,inp,sizeof inp);unsigned char result[]={uint8_t(got[0]),uint8_t(got[1]),uint8_t(got[2]),uint8_t(h==0)};SHA256_Update(&so,result,sizeof result);
if(h==0)p++;else c++;
}unsigned char shh[32],soh[32];SHA256_Final(shh,&sh);SHA256_Final(soh,&so);pass+=p;counter+=c;
out<<"{\"module_t\":"<<t<<",\"holonomy\":"<<h<<",\"domain_count\":1000000000,\"executed\":"<<N<<",\"pass\":"<<p<<",\"counterexample\":"<<c<<",\"failure\":0,\"raw_rank\":["<<expected[0]<<","<<expected[1]<<","<<expected[2]<<"],\"input_sha256\":\""<<hexhash(shh)<<"\",\"result_sha256\":\""<<hexhash(soh)<<"\"}\n";out.flush();
}
cout<<"{\"analytic_domain\":16000000000,\"executed\":"<<16LL*N<<",\"pass\":"<<pass<<",\"counterexamples\":"<<counter<<",\"failed\":0,\"catalogue_checked\":4096,\"catalogue_valid\":"<<verified<<",\"seconds\":"<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<"}\n";
}
