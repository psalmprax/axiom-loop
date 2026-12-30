// Exact finite product of dual-number coordinate rings, partial module descent.
// Candidate tree holonomy + nilpotent rank; independent full-variable F2 oracle.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <string>
#include <vector>
#include <chrono>
#include <openssl/sha.h>
#include <omp.h>
using U=uint32_t;using W=uint64_t;
struct Ty{int f,t,n;U N;uint64_t aut;std::vector<U> autos,ends,sings;};
// 0 zero,1 R+k²,2 R²+k,3 R+k³,4 R+k,5 R,6 k.
std::array<Ty,7>T={Ty{0,0,0,0,0},{1,2,4,0,0},{2,1,5,0,0},{1,3,5,0,0},{1,1,3,0,0},{1,0,2,0,0},{0,1,1,0,0}};
inline U mask(int n){return (1u<<n)-1;}
inline U row(U A,int i,int n){return (A>>(i*n))&mask(n);}
inline U id(int n){U x=0;for(int i=0;i<n;++i)x|=1u<<(i*n+i);return x;}
inline U apply(U A,int r,int c,U x){U z=0;for(int i=0;i<r;++i)z|=(__builtin_parity(row(A,i,c)&x)<<i);return z;}
inline U mul(int r,int k,int c,U A,U B){U z=0;for(int i=0;i<r;++i){U a=row(A,i,k),v=0;while(a){int j=__builtin_ctz(a);a&=a-1;v^=row(B,j,c);}z|=v<<(i*c);}return z;}
inline U inverse(U A,int n){if(!n)return 0;U a[5],b[5];for(int i=0;i<n;++i){a[i]=row(A,i,n);b[i]=1u<<i;}for(int j=0;j<n;++j){int k=j;while(k<n&&!(a[k]>>j&1))++k;if(k==n)return 0;std::swap(a[j],a[k]);std::swap(b[j],b[k]);for(int i=0;i<n;++i)if(i!=j&&(a[i]>>j&1)){a[i]^=a[j];b[i]^=b[j];}}U B=0;for(int i=0;i<n;++i)B|=b[i]<<(i*n);return B;}
inline int rank_low(const W* a,int sz,int n){W piv[64]={};int r=0;for(int i=0;i<sz;++i){W x=a[i];while(x){int j=__builtin_ctzll(x);if(piv[j])x^=piv[j];else{piv[j]=x;++r;break;}}}return r;}
inline int rank_high(const W* a,int sz){W piv[64]={};int r=0;for(int i=0;i<sz;++i){W x=a[i];while(x){int j=63-__builtin_clzll(x);if(piv[j])x^=piv[j];else{piv[j]=x;++r;break;}}}return r;}
// Oracle uses explicit RREF pivot clearing (highest pivots), constructs nullspace basis.
inline int nullspace(const W* a,int sz,int n,W* basis){W piv[64]={};for(int i=0;i<sz;++i){W x=a[i];while(x){int j=63-__builtin_clzll(x);if(piv[j])x^=piv[j];else{piv[j]=x;break;}}}int d=0;for(int j=0;j<n;++j)if(!piv[j]){W x=1ull<<j;for(int k=0;k<n;++k)if(piv[k]&&__builtin_parityll(piv[k]&x))x|=1ull<<k;basis[d++]=x;}return d;}
inline bool rlin(int a,int b,U A){return mul(T[b].n,T[a].n,T[a].n,A,T[a].N)==mul(T[b].n,T[b].n,T[a].n,T[b].N,A);}
inline bool o_rlin(int a,int b,U A){for(int i=0;i<T[a].n;++i){U x=1u<<i;if(apply(A,T[b].n,T[a].n,apply(T[a].N,T[a].n,T[a].n,x))!=apply(T[b].N,T[b].n,T[b].n,apply(A,T[b].n,T[a].n,x)))return false;}return true;}
inline bool o_inv(U A,int r,int c){if(r!=c)return false;U seen=0;for(U x=0;x<(1u<<c);++x){U y=apply(A,r,c,x);if(seen>>y&1)return false;seen|=1u<<y;}return true;}
uint64_t glcount(int n){uint64_t z=1;for(int i=0;i<n;++i)z*=((1u<<n)-(1u<<i));return z;}
uint64_t formula_aut(int t){auto a=T[t];return (1ull<<(a.f*a.f+2*a.f*a.t))*glcount(a.f)*glcount(a.t);}
std::vector<U> nonlin4,nonlinend4;
// Independent R-module maps from arbitrary images of free top generators and kernel images of torsion generators.
void enum_end(int t,int j,std::vector<U>& cols){auto &q=T[t];int n=q.n;if(j==q.f+q.t){U A=0;for(int i=0;i<n;++i)for(int k=0;k<n;++k)A|=((cols[k]>>i)&1)<<(i*n+k);assert(o_rlin(t,t,A));q.ends.push_back(A);if(o_inv(A,n,n))q.autos.push_back(A);else q.sings.push_back(A);return;}
 if(j<q.f){for(U v=0;v<(1u<<n);++v){cols[j]=v;cols[q.f+j]=apply(q.N,n,n,v);enum_end(t,j+1,cols);}}
 else{int k=2*q.f+j-q.f;for(U v=0;v<(1u<<n);++v)if(!apply(q.N,n,n,v)){cols[k]=v;enum_end(t,j+1,cols);}}}
void prepare(){for(int t=0;t<(int)T.size();++t){auto &q=T[t];for(int i=0;i<q.f;++i)q.N|=1u<<((q.f+i)*q.n+i);std::vector<U> c(q.n);enum_end(t,0,c);for(auto *v:{&q.ends,&q.autos,&q.sings}){std::sort(v->begin(),v->end());assert(std::adjacent_find(v->begin(),v->end())==v->end());}q.aut=q.autos.size();assert(q.aut==formula_aut(t));assert(q.ends.size()==(1ull<<(2*q.f*q.f+2*q.f*q.t+q.t*q.t)));}
 for(U A=0;A<(1u<<16);++A)if(!o_rlin(1,1,A)){if(nonlinend4.size()<100)nonlinend4.push_back(A);if(nonlin4.size()<100&&o_inv(A,4,4))nonlin4.push_back(A);}assert(nonlin4.size()==100&&nonlinend4.size()==100&&T[1].autos.size()>=100&&T[2].autos.size()>=100&&T[3].autos.size()>=100&&T[1].sings.size()>=100);}
struct Edge{uint8_t u,v;U A,B;};
struct Site{int C=0,ne=0;int t[5]={-1,-1,-1,-1,-1};Edge e[10];};
struct Input{Site s[2];bool morph=false;Site target[2];U maps[2][5]={};};
void edge(Site& s,int u,int v,U A,U B){s.e[s.ne++]={(uint8_t)u,(uint8_t)v,A,B};}
void ae(Site& s,int u,int v,U A){int n=T[s.t[u]].n;edge(s,u,v,A,inverse(A,n));}
Site mk(int C,int t,int present){Site s;s.C=C;for(int i=0;i<C;++i)if(present>>i&1)s.t[i]=t;return s;}
void sortsite(Site& s){std::sort(s.e,s.e+s.ne,[](Edge a,Edge b){return a.u*5+a.v<b.u*5+b.v;});}
U get(const Site& s,int u,int v){for(int i=0;i<s.ne;++i){auto e=s.e[i];if(e.u==u&&e.v==v)return e.A;if(e.u==v&&e.v==u)return e.B;}assert(false);return 0;}
void add_complete4(Site& s,U A,U B,U C){int n=T[s.t[0]].n;U BA=mul(n,n,n,B,A),CB=mul(n,n,n,C,B);ae(s,0,1,A);ae(s,1,2,B);ae(s,2,3,C);ae(s,0,2,BA);ae(s,1,3,CB);ae(s,0,3,mul(n,n,n,C,BA));}
void add_tree4(Site& s,U A,U B,U C){ae(s,0,1,A);ae(s,1,2,B);ae(s,2,3,C);}
Input input(int f,int i,int j,int k){Input x;int t=1,C=4;U A=T[1].autos[i],B=T[1].autos[j],D=T[1].autos[k];if(f==1||f==3){t=2;A=T[2].autos[i];B=T[2].autos[j];D=T[2].autos[k];}if(f==5||f==6||f==12)C=5;if(f>=13||f==2)C=3;x.s[0]=mk(C,t,(1<<C)-1);auto &s=x.s[0];
 switch(f){
 case 0:add_complete4(s,A,B,D);break;
 case 1:add_tree4(s,A,B,D);break;
 case 2:ae(s,0,1,A);ae(s,1,2,B);ae(s,0,2,D);break;
 case 3:add_tree4(s,A,B,D);ae(s,0,3,id(T[t].n));break;
 case 4:{add_tree4(s,A,B,D);int n=T[t].n;U P=mul(n,n,n,D,mul(n,n,n,B,A));ae(s,0,3,mul(n,n,n,P,id(n)^T[t].N));break;}
 case 5:ae(s,0,1,A);ae(s,1,2,B);ae(s,3,4,D);break;
 case 6:s=mk(C,2,7);s.t[3]=s.t[4]=3;ae(s,0,1,T[2].autos[i]);ae(s,1,2,T[2].autos[j]);ae(s,3,4,T[3].autos[k]);break;
 case 7:add_tree4(s,nonlin4[i],B,D);break;
 case 8:s=mk(C,3,15);s.t[0]=2;edge(s,0,1,T[2].autos[i],inverse(T[2].autos[i],5));ae(s,1,2,T[3].autos[j]);ae(s,2,3,T[3].autos[k]);break;
 case 9:add_tree4(s,A,B,D);s.e[0].B=mul(4,4,4,id(4)^T[1].N,s.e[0].B);break;
 case 10:edge(s,0,1,T[1].sings[i],id(4));ae(s,1,2,B);ae(s,2,3,D);break;
 case 11:add_tree4(s,A,B,D);break;
 case 12:s=mk(C,1,15);add_tree4(s,A,B,D);break;
 default:{x.morph=true;ae(s,0,1,A);ae(s,1,2,B);ae(s,0,2,mul(4,4,4,B,A));auto &q=x.target[0];q=mk(C,1,7);ae(q,0,1,id(4));ae(q,1,2,id(4));ae(q,0,2,id(4));U H=f==15?nonlinend4[k]:T[1].ends[k];x.maps[0][0]=H;x.maps[0][1]=mul(4,4,4,H,inverse(A,4));x.maps[0][2]=mul(4,4,4,H,inverse(mul(4,4,4,B,A),4));if(f==14)x.maps[0][2]^=id(4);break;}}
 // Second actual coordinate: varying support and a different nilpotent module type.
 if(f==11)x.s[1]=mk(C,4,0);else if(f==12){x.s[1]=mk(C,4,21);ae(x.s[1],0,2,T[4].autos[i%T[4].aut]);ae(x.s[1],2,4,T[4].autos[j%T[4].aut]);}else if(f>=13){x.s[1]=mk(C,4,5);ae(x.s[1],0,2,T[4].autos[i%T[4].aut]);x.target[1]=x.s[1];x.maps[1][0]=x.maps[1][2]=id(3);}else{x.s[1]=mk(C,4,1|(1<<(C-1)));ae(x.s[1],0,C-1,T[4].autos[(i+j+k)%T[4].aut]);}
 for(int l=0;l<2;++l){sortsite(x.s[l]);if(x.morph)sortsite(x.target[l]);}
 // Recover all three parameters from actual distinguished matrix fields. No family ID in semantic byte payload.
 if(f==2){assert(get(s,0,1)==A&&get(s,1,2)==B&&get(s,0,2)==D);}else if(f>=13){assert(get(s,0,1)==A&&get(s,1,2)==B&&x.maps[0][0]==(f==15?nonlinend4[k]:T[1].ends[k]));}else if(f==5){assert(get(s,0,1)==A&&get(s,1,2)==B&&get(s,3,4)==D);}else if(f==6){assert(get(s,0,1)==T[2].autos[i]&&get(s,1,2)==T[2].autos[j]&&get(s,3,4)==T[3].autos[k]);}else if(f==7){assert(get(s,0,1)==nonlin4[i]&&get(s,1,2)==B&&get(s,2,3)==D);}else if(f==8){assert(get(s,0,1)==T[2].autos[i]&&get(s,1,2)==T[3].autos[j]&&get(s,2,3)==T[3].autos[k]);}else if(f==10){assert(get(s,0,1)==T[1].sings[i]&&get(s,1,2)==B&&get(s,2,3)==D);}else {assert(get(s,0,1)==A&&get(s,1,2)==B&&get(s,2,3)==D);}return x;}
struct Res{int covered=0,complete=0,type=1,linear=1,invert=1,rev=1,triangle=1,valid=0,triangles=0,comp=0,dim=0,fr=0,tor=0,effective=0,exists=0;uint64_t count=0;int proj[5]={},pf[5]={};};
bool equal(const Res&a,const Res&b){return a.covered==b.covered&&a.complete==b.complete&&a.type==b.type&&a.linear==b.linear&&a.invert==b.invert&&a.rev==b.rev&&a.triangle==b.triangle&&a.valid==b.valid&&a.triangles==b.triangles&&a.comp==b.comp&&a.dim==b.dim&&a.fr==b.fr&&a.tor==b.tor&&a.effective==b.effective&&a.exists==b.exists&&a.count==b.count&&std::equal(a.proj,a.proj+5,b.proj)&&std::equal(a.pf,a.pf+5,b.pf);}
Res candidate(const Site&s){Res z;int nv=0;U M[5][5]={};bool has[5][5]={};for(int i=0;i<s.C;++i)nv+=s.t[i]>=0;z.covered=nv>0;z.complete=s.ne==nv*(nv-1)/2;
 for(int j=0;j<s.ne;++j){auto e=s.e[j];int a=s.t[e.u],b=s.t[e.v],r=T[a].n,c=T[b].n;has[e.u][e.v]=has[e.v][e.u]=true;M[e.u][e.v]=e.A;M[e.v][e.u]=e.B;z.type&=a==b;z.linear&=rlin(a,b,e.A)&&rlin(b,a,e.B);z.invert&=r==c&&(!r||inverse(e.A,r))&&(!r||inverse(e.B,r));z.rev&=mul(r,c,r,e.B,e.A)==id(r)&&mul(c,r,c,e.A,e.B)==id(c);}
 for(int u=0;u<s.C;++u)for(int v=u+1;v<s.C;++v)for(int w=v+1;w<s.C;++w)if(has[u][v]&&has[v][w]&&has[u][w]){++z.triangles;z.triangle&=mul(T[s.t[w]].n,T[s.t[v]].n,T[s.t[u]].n,M[v][w],M[u][v])==M[u][w];}
 z.valid=z.type&&z.linear&&z.invert&&z.rev&&z.triangle;if(!z.valid)return z;if(!nv){z.effective=z.exists=1;z.count=1;return z;}
 bool seen[5]={},coh=true;int rootType=-1;bool sametype=true;for(int root=0;root<s.C;++root)if(s.t[root]>=0&&!seen[root]){++z.comp;int typ=s.t[root],n=T[typ].n;if(rootType<0)rootType=typ;else sametype&=rootType==typ;U P[5]={},Pi[5]={};int q[5],h=0,t=0;bool local[5]={};P[root]=id(n);q[t++]=root;seen[root]=local[root]=true;bool tree[5][5]={};while(h<t){int u=q[h++];for(int v=0;v<s.C;++v)if(has[u][v]&&!seen[v]){seen[v]=local[v]=true;P[v]=mul(n,n,n,M[u][v],P[u]);q[t++]=v;tree[u][v]=tree[v][u]=true;}}for(int k=0;k<t;++k)Pi[q[k]]=inverse(P[q[k]],n);W rows[64];int nr=0;for(int j=0;j<s.ne;++j){auto e=s.e[j];if(local[e.u]&&!tree[e.u][e.v]){U H=mul(n,n,n,Pi[e.v],mul(n,n,n,e.A,P[e.u]))^id(n);for(int k=0;k<n;++k)rows[nr++]=row(H,k,n);}}
 int rank=rank_low(rows,nr,n),d=n-rank;for(int k=0;k<n;++k)rows[nr++]=row(T[typ].N,k,n);int f=rank_low(rows,nr,n)-rank;assert(d>=2*f);z.dim+=d;z.fr+=f;z.tor+=d-2*f;coh&=d==n;for(int k=0;k<t;++k){z.proj[q[k]]=d;z.pf[q[k]]=f;}}
 z.effective=1;for(int i=0;i<s.C;++i)if(s.t[i]>=0)z.effective&=z.proj[i]==T[s.t[i]].n&&z.dim==T[s.t[i]].n;z.exists=coh&&sametype;if(z.exists){z.count=1;for(int i=1;i<z.comp;++i)z.count*=formula_aut(rootType);}return z;}
Res oracle(const Site&s){Res z;int nv=0,off[5]={},dim=0,par[5];for(int i=0;i<s.C;++i){par[i]=i;if(s.t[i]>=0){++nv;off[i]=dim;dim+=T[s.t[i]].n;}}z.covered=nv>0;z.complete=s.ne==nv*(nv-1)/2;auto find=[&](int a){while(par[a]!=a)a=par[a];return a;};U M[5][5]={};bool has[5][5]={};W rows[128];int nr=0;
 for(int j=0;j<s.ne;++j){auto e=s.e[j];int a=s.t[e.u],b=s.t[e.v],r=T[a].n,c=T[b].n;has[e.u][e.v]=has[e.v][e.u]=true;M[e.u][e.v]=e.A;M[e.v][e.u]=e.B;z.type&=a==b;z.linear&=o_rlin(a,b,e.A)&&o_rlin(b,a,e.B);z.invert&=o_inv(e.A,c,r)&&o_inv(e.B,r,c);for(int k=0;k<r;++k)z.rev&=apply(e.B,r,c,apply(e.A,c,r,1u<<k))==(1u<<k);for(int k=0;k<c;++k)z.rev&=apply(e.A,c,r,apply(e.B,r,c,1u<<k))==(1u<<k);for(int k=0;k<c;++k)rows[nr++]=(1ull<<(off[e.v]+k))^(W(row(e.A,k,r))<<off[e.u]);for(int k=0;k<r;++k)rows[nr++]=(1ull<<(off[e.u]+k))^(W(row(e.B,k,c))<<off[e.v]);par[find(e.u)]=find(e.v);}
 for(int u=0;u<s.C;++u)for(int v=u+1;v<s.C;++v)for(int w=v+1;w<s.C;++w)if(has[u][v]&&has[v][w]&&has[u][w]){++z.triangles;int a=T[s.t[u]].n,b=T[s.t[v]].n,c=T[s.t[w]].n;for(int k=0;k<a;++k)z.triangle&=apply(M[v][w],c,b,apply(M[u][v],b,a,1u<<k))==apply(M[u][w],c,a,1u<<k);}
 z.valid=z.type&&z.linear&&z.invert&&z.rev&&z.triangle;if(!z.valid)return z;W basis[64],images[64];int d=nullspace(rows,nr,dim,basis);z.dim=d;
 for(int j=0;j<d;++j){W x=0;for(int u=0;u<s.C;++u)if(s.t[u]>=0){int n=T[s.t[u]].n;x|=W(apply(T[s.t[u]].N,n,n,(basis[j]>>off[u])&mask(n)))<<off[u];}images[j]=x;for(int k=0;k<nr;++k)assert(!__builtin_parityll(x&rows[k]));}
 z.fr=rank_high(images,d);z.tor=d-2*z.fr;assert(z.tor>=0);z.effective=1;bool coh=true,sametype=true;int rootType=-1;bool done[5]={};
 for(int u=0;u<s.C;++u)if(s.t[u]>=0){int n=T[s.t[u]].n;W a[64],b[64];for(int j=0;j<d;++j){a[j]=(basis[j]>>off[u])&mask(n);b[j]=apply(T[s.t[u]].N,n,n,a[j]);}z.proj[u]=rank_high(a,d);z.pf[u]=rank_high(b,d);z.effective&=z.proj[u]==n&&d==n;int r=find(u);if(done[r])continue;done[r]=true;++z.comp;if(rootType<0)rootType=s.t[u];else sametype&=rootType==s.t[u];W cm=0;for(int v=0;v<s.C;++v)if(s.t[v]>=0&&find(v)==r)cm|=W(mask(T[s.t[v]].n))<<off[v];for(int j=0;j<d;++j)a[j]=basis[j]&cm;int dc=rank_high(a,d);for(int v=0;v<s.C;++v)if(s.t[v]>=0&&find(v)==r){int nv=T[s.t[v]].n;for(int j=0;j<d;++j)a[j]=(basis[j]>>off[v])&mask(nv);coh&=rank_high(a,d)==nv&&dc==nv;}}
 z.exists=coh&&sametype;if(z.exists){z.count=1;for(int i=1;i<z.comp;++i)z.count*=T[rootType].aut;}return z;}
// Direct independent Hom coefficient rank for valid complete source/target systems.
int homdim(const Site&a,const Site&b){int off[5]={},dim=0;W rows[512];int nr=0;for(int i=0;i<a.C;++i)if(a.t[i]>=0){off[i]=dim;int r=T[a.t[i]].n,s=T[b.t[i]].n;dim+=r*s;assert(dim<64);U N=T[a.t[i]].N,K=T[b.t[i]].N;for(int u=0;u<s;++u)for(int v=0;v<r;++v){W z=0;for(int j=0;j<r;++j)if(row(N,j,r)>>v&1)z^=1ull<<(off[i]+u*r+j);for(int j=0;j<s;++j)if(row(K,u,s)>>j&1)z^=1ull<<(off[i]+j*r+v);rows[nr++]=z;}}
 for(int l=0;l<a.ne;++l){auto e=a.e[l];int i=e.u,j=e.v,r=T[a.t[i]].n,s=T[b.t[i]].n;assert(T[a.t[j]].n==r&&T[b.t[j]].n==s);U A=e.A,B=get(b,i,j);for(int u=0;u<s;++u)for(int v=0;v<r;++v){W z=0;for(int k=0;k<r;++k)if(row(A,k,r)>>v&1)z^=1ull<<(off[j]+u*r+k);for(int k=0;k<s;++k)if(row(B,u,s)>>k&1)z^=1ull<<(off[i]+k*r+v);rows[nr++]=z;}}
 return dim-rank_high(rows,nr);}
int hom_cache[100][100],hom_secondary[100];
void prepare_hom(){for(int i=0;i<100;++i){Input x=input(13,i,0,0);hom_secondary[i]=homdim(x.s[1],x.target[1]);assert(hom_secondary[i]==5);for(int j=0;j<100;++j){Input x=input(13,i,j,0);hom_cache[i][j]=homdim(x.s[0],x.target[0]);assert(hom_cache[i][j]==10);}}}
struct Morph{bool linear=true,compatible=true;int dim=0;};
Morph morph_candidate(const Input&x){Morph z;for(int l=0;l<2;++l){auto &a=x.s[l],&b=x.target[l];int root=-1;for(int v=0;v<a.C;++v)if(a.t[v]>=0){if(root<0)root=v;z.linear&=rlin(a.t[v],b.t[v],x.maps[l][v]);}auto r=T[a.t[root]],s=T[b.t[root]];z.dim+=2*r.f*s.f+r.f*s.t+r.t*s.f+r.t*s.t;for(int i=0;i<a.ne;++i){auto e=a.e[i];int u=e.u,v=e.v;U B=get(b,u,v);z.compatible&=mul(s.n,r.n,r.n,x.maps[l][v],e.A)==mul(s.n,s.n,r.n,B,x.maps[l][u]);}}return z;}
Morph morph_oracle(const Input&x,int i,int j){Morph z; // exact cached full constraint dimensions keyed by recovered A,B; local maps checked directly per input.
 assert(get(x.s[0],0,1)==T[1].autos[i]&&get(x.s[0],1,2)==T[1].autos[j]&&get(x.s[0],0,2)==mul(4,4,4,T[1].autos[j],T[1].autos[i]));assert(get(x.s[1],0,2)==T[4].autos[i%T[4].aut]);z.dim=hom_cache[i][j]+hom_secondary[i];
 for(int l=0;l<2;++l){auto &a=x.s[l],&b=x.target[l];for(int v=0;v<a.C;++v)if(a.t[v]>=0)z.linear&=o_rlin(a.t[v],b.t[v],x.maps[l][v]);for(int h=0;h<a.ne;++h){auto e=a.e[h];int u=e.u,v=e.v,r=T[a.t[u]].n,s=T[b.t[u]].n;U B=get(b,u,v),Bi=get(b,v,u);for(int k=0;k<r;++k){z.compatible&=apply(x.maps[l][v],s,r,apply(e.A,r,r,1u<<k))==apply(B,s,s,apply(x.maps[l][u],s,r,1u<<k));z.compatible&=apply(x.maps[l][u],s,r,apply(e.B,r,r,1u<<k))==apply(Bi,s,s,apply(x.maps[l][v],s,r,1u<<k));}}}return z;}
struct Receipt{uint8_t status;Res r[2];Morph m;};
Receipt evaluate(const Input&x,int i,int j){Receipt q{};bool local=true,full=true;for(int l=0;l<2;++l){q.r[l]=candidate(x.s[l]);Res z=oracle(x.s[l]);if(!equal(q.r[l],z)){q.status=3;return q;}local&=z.valid;full&=z.covered&&z.effective;if(x.morph){Res a=candidate(x.target[l]),b=oracle(x.target[l]);if(!equal(a,b)||!a.valid||!a.effective||!z.valid||!z.effective){q.status=3;return q;}}}
 if(x.morph){q.m=morph_candidate(x);Morph m=morph_oracle(x,i,j);if(q.m.linear!=m.linear||q.m.compatible!=m.compatible||q.m.dim!=m.dim){q.status=3;return q;}q.status=q.m.linear&&q.m.compatible?0:1;}else q.status=!local?1:full?0:2;return q;}
// Canonical little-endian semantic byte stream excludes family and numeric case ID.
void put8(std::vector<unsigned char>& b,int v){b.push_back(v&255);}void put32(std::vector<unsigned char>&b,U v){for(int i=0;i<4;++i)b.push_back((v>>(8*i))&255);}void put64(std::vector<unsigned char>&b,W v){for(int i=0;i<8;++i)b.push_back((v>>(8*i))&255);}
void encode_site(std::vector<unsigned char>&b,const Site&s){put8(b,s.C);for(int i=0;i<s.C;++i)put8(b,s.t[i]+1);put8(b,s.ne);for(int j=0;j<s.ne;++j){auto e=s.e[j];put8(b,e.u);put8(b,e.v);put32(b,e.A);put32(b,e.B);}}
void semantic(std::vector<unsigned char>&b,const Input&x){b.clear();put8(b,2);put8(b,x.morph);for(int l=0;l<2;++l){encode_site(b,x.s[l]);if(x.morph){encode_site(b,x.target[l]);for(int v=0;v<x.s[l].C;++v)if(x.s[l].t[v]>=0)put32(b,x.maps[l][v]);}}}
void encode_res(std::vector<unsigned char>&b,const Receipt&q){b.clear();put8(b,q.status);for(auto &z:q.r){for(int a:{z.covered,z.complete,z.type,z.linear,z.invert,z.rev,z.triangle,z.valid,z.triangles,z.comp,z.dim,z.fr,z.tor,z.effective,z.exists})put8(b,a);put64(b,z.count);for(int i=0;i<5;++i){put8(b,z.proj[i]);put8(b,z.pf[i]);}}put8(b,q.m.linear);put8(b,q.m.compatible);put8(b,q.m.dim);}
std::string hex(const unsigned char*x,int n){std::string s;const char*h="0123456789abcdef";for(int i=0;i<n;++i){s+=h[x[i]>>4];s+=h[x[i]&15];}return s;}
const char*names[]={"mixed_complete","mixed_tree","triangle_sample","square_sample","torsion_holonomy","disconnected_equal","disconnected_type","wrong_linearity","wrong_type_edge","reverse_defect","singular_map","uncovered","mixed_product","valid_morphism","invalid_morphism","nonlinear_morphism"};
struct Tot{uint64_t status[4]={},local=0,covered=0,complete=0,effective=0,completable=0,unique=0,field_flattening_reject=0,typed_raw=0;std::map<std::pair<int,int>,uint64_t>hist;};
void add(Tot&t,const Receipt&q,bool morph){++t.status[q.status];bool l=q.r[0].valid&&q.r[1].valid,c=q.r[0].covered&&q.r[1].covered,ce=q.r[0].complete&&q.r[1].complete,e=q.r[0].effective&&q.r[1].effective,p=q.r[0].exists&&q.r[1].exists;t.local+=l;t.covered+=c;t.complete+=l&&c&&ce;t.effective+=l&&c&&e;t.completable+=l&&p;t.unique+=l&&p&&q.r[0].count==1&&q.r[1].count==1;t.field_flattening_reject+=(!q.r[0].linear&&q.r[0].invert&&q.r[0].rev)|| (morph&&!q.m.linear&&q.m.compatible);if(q.r[0].valid){++t.typed_raw;++t.hist[{q.r[0].fr,q.r[0].tor}];}}
void merge(Tot&a,const Tot&b){for(int i=0;i<4;++i)a.status[i]+=b.status[i];a.local+=b.local;a.covered+=b.covered;a.complete+=b.complete;a.effective+=b.effective;a.completable+=b.completable;a.unique+=b.unique;a.field_flattening_reject+=b.field_flattening_reject;a.typed_raw+=b.typed_raw;for(auto [k,v]:b.hist)a.hist[k]+=v;}
void print_tot(std::ostream&o,const Tot&t){o<<"{\"pass\":"<<t.status[0]<<",\"refused\":"<<t.status[1]<<",\"counterexample\":"<<t.status[2]<<",\"failed\":"<<t.status[3]<<",\"locally_valid_sites\":"<<t.local<<",\"covered\":"<<t.covered<<",\"actual_complete_cech\":"<<t.complete<<",\"effective\":"<<t.effective<<",\"completable\":"<<t.completable<<",\"unique_completion\":"<<t.unique<<",\"field_flattening_false_accept\":"<<t.field_flattening_reject<<",\"typed_raw_histogram\":[";bool first=true;for(auto [k,v]:t.hist){if(!first)o<<",";first=false;o<<"["<<k.first<<","<<k.second<<","<<v<<"]";}o<<"]}";}
void print_input(std::ostream&o,const Input&x){o<<"{\"ring\":\"F2[e]/e² product coordinate cover\",\"morphism\":"<<(x.morph?"true":"false")<<",\"sites\":[";auto site=[&](const Site&s){o<<"{\"types\":[";for(int i=0;i<s.C;++i){if(i)o<<",";o<<s.t[i];}o<<"],\"edges\":[";for(int i=0;i<s.ne;++i){if(i)o<<",";auto e=s.e[i];o<<"["<<int(e.u)<<","<<int(e.v)<<","<<e.A<<","<<e.B<<"]";}o<<"]}";};for(int l=0;l<2;++l){if(l)o<<",";site(x.s[l]);}o<<"]";if(x.morph){o<<",\"target\":[";for(int l=0;l<2;++l){if(l)o<<",";site(x.target[l]);}o<<"],\"maps\":[";for(int l=0;l<2;++l){if(l)o<<",";o<<"[";for(int i=0;i<x.s[l].C;++i){if(i)o<<",";o<<x.maps[l][i];}o<<"]";}o<<"]";}o<<"}";}
int main(int argc,char**argv){int limit=100,threads=3,lo=0,hi=16;if(argc>1)limit=atoi(argv[1]);if(argc>2)threads=atoi(argv[2]);if(argc>3)lo=atoi(argv[3]);if(argc>4)hi=atoi(argv[4]);assert(limit>0&&limit<=100&&lo>=0&&hi<=16&&lo<hi);prepare();prepare_hom();std::cerr<<"catalogs";for(int t=0;t<7;++t)std::cerr<<" "<<t<<":"<<T[t].ends.size()<<","<<T[t].aut;std::cerr<<"\n";auto start=std::chrono::steady_clock::now();std::array<Tot,16> all;
 #pragma omp parallel for schedule(dynamic,1) num_threads(threads)
 for(int f=lo;f<hi;++f){std::ofstream blocks("blocks-"+std::to_string(f)+".jsonl"),status("status-"+std::to_string(f)+".bin",std::ios::binary),samples("samples-"+std::to_string(f)+".jsonl");std::vector<unsigned char> in,out;in.reserve(512);out.reserve(128);Tot total;unsigned char byte=0;int bp=0;bool sample[4]={};for(int i=0;i<limit;++i){Tot block;SHA256_CTX ih,oh;SHA256_Init(&ih);SHA256_Init(&oh);for(int j=0;j<limit;++j)for(int k=0;k<limit;++k){Input x=input(f,i,j,k);Receipt q=evaluate(x,i,j);add(block,q,x.morph);semantic(in,x);encode_res(out,q);SHA256_Update(&ih,in.data(),in.size());SHA256_Update(&oh,out.data(),out.size());byte|=(q.status&3)<<(2*bp);if(++bp==4){status.put(byte);byte=0;bp=0;}if(!sample[q.status]){sample[q.status]=true;samples<<"{\"id\":"<<32000000+f*1000000+i*10000+j*100+k<<",\"status\":"<<int(q.status)<<",\"input\":";print_input(samples,x);samples<<",\"input_hex\":\""<<hex(in.data(),in.size())<<"\",\"receipt_hex\":\""<<hex(out.data(),out.size())<<"\"}\n";}}
 unsigned char a[32],b[32];SHA256_Final(a,&ih);SHA256_Final(b,&oh);blocks<<"{\"family\":"<<f<<",\"i\":"<<i<<",\"first_id\":"<<32000000+f*1000000+i*10000<<",\"actual_cases\":"<<limit*limit<<",\"input_sha256\":\""<<hex(a,32)<<"\",\"receipt_sha256\":\""<<hex(b,32)<<"\",\"metrics\":";print_tot(blocks,block);blocks<<"}\n";blocks.flush();merge(total,block);if(i%10==9){
#pragma omp critical
 {std::cerr<<names[f]<<" i="<<i+1<<" cases="<<(i+1)*limit*limit<<"\n";}}}if(bp)status.put(byte);all[f]=total;
#pragma omp critical
 {std::cerr<<"DONE "<<f<<" "<<names[f]<<" ";print_tot(std::cerr,total);std::cerr<<"\n";}}
 Tot t;for(int f=lo;f<hi;++f)merge(t,all[f]);double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();std::ofstream o("summary.json");o<<"{\"limit\":"<<limit<<",\"families\":[";for(int f=lo;f<hi;++f){if(f>lo)o<<",";o<<"{\"family\":"<<f<<",\"name\":\""<<names[f]<<"\",\"metrics\":";print_tot(o,all[f]);o<<"}";}o<<"],\"actual_cases\":"<<uint64_t(hi-lo)*limit*limit*limit<<",\"seconds\":"<<sec<<",\"aggregate\":";print_tot(o,t);o<<"}\n";std::cout<<"seconds "<<sec<<" cases "<<uint64_t(hi-lo)*limit*limit*limit<<" ";print_tot(std::cout,t);std::cout<<"\n";return t.status[3]?1:0;}
