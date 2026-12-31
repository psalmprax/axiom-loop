#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
constexpr int AN=840,W=14;struct F{array<I,W>a{};vector<U>b;bool c=false;bool operator==(const F&o)const{return a==o.a&&b==o.b&&c==o.c;}bool isconst()const{for(I z:a)if(z)return false;return b.empty();}F operator^(const F&o)const{F r;for(int i=0;i<W;i++)r.a[i]=a[i]^o.a[i];set_symmetric_difference(b.begin(),b.end(),o.b.begin(),o.b.end(),back_inserter(r.b));r.c=c^o.c;return r;}F flip()const{F z=*this;z.c^=1;return z;}bool at(int j)const{return j<AN?((a[j/64]>>(j%64))&1):binary_search(b.begin(),b.end(),j);}};
F constant(bool c){F f;f.c=c;return f;}I products=0;F product(const F&a,const F&b){products++;if(a.isconst())return a.c?b:constant(0);if(b.isconst())return b.c?a:constant(0);if(a==b)return a;if(a==b.flip())return constant(0);throw runtime_error("nonlinear affine product");}
U mulraw(U a,U b){U r=0;while(b){if(b&1)r^=a;b>>=1;a<<=1;if(a&4096)a^=4179;}return r;}
int trace(U a){U r=a;for(int i=1;i<12;i++){a=mulraw(a,a);r^=a;}assert(r<2);return r;}
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};vector<F> bits(r4(p+24)),phase(840);for(int j=0;j<49140;j++){if(j<AN)bits[j].a[j/64]=I(1)<<(j%64);else bits[j].b.push_back(j);}vector<F> gs{constant(1)};int nphase=0;
 for(I t=0;t<2854759;t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U b=0,c=0;if(g&64)b=next(8);if(g&128)c=next(9);if(t>=2338604&&t<2563996){assert(arity==0);if(g&64)assert(b>=49140);continue;}if(t>=2563996){assert(g==194&&b<49140&&c<49140);} F act=gs.back();try{if(g&128)act=product(act,bits[c]);if(g==129){gs.push_back(act);continue;}if(g==1){gs.pop_back();continue;}if(g==144){assert(a[0]<840);phase[a[0]]=phase[a[0]]^act;nphase++;continue;}int base=g&127;assert(base>=64&&base<=66);if(base==64)bits[b]=product(bits[b],act.flip());else if(base==65)bits[b]=bits[b]^act^product(bits[b],act);else bits[b]=bits[b]^act;}catch(exception&e){cerr<<"at "<<t<<" op "<<g<<" b "<<b<<" c "<<c<<" "<<e.what()<<"\n";return 2;}}
 assert(gs.size()==1&&nphase==840);for(auto f:phase){assert(!f.c&&f.b.empty());}
 // Extract for each of the 840 anchor basis inputs the polynomial selected by literal phase, via trace pairing.
 vector<U>A(4095),L(4096),du(4096),forward(4096);A[0]=1;for(int j=1;j<4095;j++)A[j]=mulraw(A[j-1],2);for(int j=0;j<4095;j++)L[A[j]]=j;for(int j=0;j<4096;j++){U mask=0;for(int k=0;k<12;k++)mask|=trace(mulraw(j,1<<k))<<k;du[mask]=j;forward[j]=mask;}auto mul=[&](U x,U y){return x&&y?A[(L[x]+L[y])%4095]:0u;};auto div=[&](U x,U y){assert(y);return x?A[(L[x]+4095-L[y])%4095]:0u;};vector<array<U,71>> polys(840);for(int p=0;p<840;p++)for(int k=0;k<70;k++){U mask=0;for(int j=0;j<12;j++)mask|=phase[k*12+j].at(p)<<j;polys[p][k+1]=du[mask];}
 auto eval=[&](auto&c,U x){U a=0;for(int i=70;i>=0;i--)a=mul(a,x)^c[i];return a;};I anchor_checks=0,normalized_checks=0,nonanchor_checks=0;
 for(int p=0;p<840;p++)for(int j=0;j<70;j++){U expect=j==p/12?du[1<<(p%12)]:0;assert(eval(polys[p],A[j])==expect);anchor_checks++;}
 for(int i=0;i<69;i++)for(int j=0;j<12;j++){auto &f=bits[i*12+j];assert(f.isconst()&&!f.c);}
 for(int i=69;i<4095;i++){U x=A[i],B=x;for(int j=0;j<69;j++)B=mul(B,x^A[j]);assert(B);for(int p=0;p<840;p++){U got=0;for(int z=0;z<12;z++)got|=bits[i*12+z].at(p)<<z;U e=eval(polys[p],x);if(i==p/12)e^=du[1<<(p%12)];assert(got==div(e,B));normalized_checks++;}
  for(int z=0;z<12;z++){auto &f=bits[i*12+z];assert(!f.c);for(U j:f.b)assert(j/12==i);if(i>=70)for(int j=0;j<12;j++){bool want=(div(du[1<<j],B)>>z)&1;assert(f.at(i*12+j)==want);nonanchor_checks++;}else assert(f.b.empty());}
 }
 cout<<"passed affine products "<<products<<" anchor evaluations "<<anchor_checks<<" normalized anchor coefficients "<<normalized_checks<<" local nonanchor coefficients "<<nonanchor_checks<<" phase Z "<<nphase<<"\n";
}
