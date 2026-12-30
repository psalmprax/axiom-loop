#include <array>
#include <vector>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <chrono>
#include <algorithm>
#include <string>
#include <omp.h>
using I=int64_t;using U=uint64_t;
struct V{I a=0,b=0;bool operator==(const V&o)const{return a==o.a&&b==o.b;}bool operator!=(const V&o)const{return !(*this==o);}};
struct T{std::array<V,4> x{};int n=0,s0=-1,s1=-1,scale=0;bool operator==(const T&o)const{return n==o.n&&s0==o.s0&&s1==o.s1&&scale==o.scale&&x==o.x;}bool operator!=(const T&o)const{return !(*this==o);}};
using G=std::array<T,8>;using Trace=std::array<T,9>;
constexpr I INF=1000000000;
template<int D> V add(V x,V y){if constexpr(D==0)return{x.a|y.a,0};if constexpr(D==5)return{std::min(x.a,y.a),0};return{x.a+y.a,x.b+y.b};}
template<int D> V mul(V x,V y){if constexpr(D==0)return{x.a&y.a,0};if constexpr(D==5)return{x.a==INF||y.a==INF?INF:x.a+y.a,0};if constexpr(D==4)return{x.a*y.a-x.b*y.b,x.a*y.b+x.b*y.a};return{x.a*y.a,0};}
template<int D> V zero(){if constexpr(D==5)return{INF,0};return{0,0};}
template<int D> V one(){if constexpr(D==5)return{0,0};return{1,0};}
template<int D> V value(int bit,int slot){
 if constexpr(D==0)return{bit,0};if constexpr(D==1||D==2)return{1+bit,0};if constexpr(D==3)return{bit?(slot%3==0?-2:2):(slot%2?-1:1),0};
 if constexpr(D==4)return bit?V{slot%2?-1:1,1}:V{1,slot%3==0?-1:0};
 return{bit?(slot%4==0?INF:slot%5+3):slot%5-2,0};
}
template<int D> constexpr int leafscale(){return D>=2&&D<=4?1:0;}
template<int D> G graph(uint32_t key){
 G g;for(int f=0;f<8;f++){int b=f/2;g[f].n=4;g[f].s0=2*b+(f%2);g[f].s1=(f%2)?8:2*b+1;g[f].scale=leafscale<D>();for(int j=0;j<4;j++)g[f].x[j]=value<D>((key>>(4*f+j))&1,4*f+j);}return g;
}
G edit(const G&o){
 G g;g[0]=o[0];g[1]=o[1];g[1].s1=3;for(int i=2;i<7;i++)g[i]=o[i+1];g[7].n=2;g[7].s0=2;g[7].s1=-1;g[7].scale=o[2].scale;g[7].x[0]=o[2].x[0];g[7].x[1]=o[2].x[1];return g;
}
template<int D> T leaf(const T&a){T t;t.n=2;t.s0=a.s1;t.scale=a.scale;for(int z=0;z<2;z++)t.x[z]=add<D>(a.x[z],a.x[2+z]);return t;}
template<int D> T pair(const T&a,const T&b){T t;t.n=2;t.s0=b.s1;t.scale=a.scale+b.scale;for(int y=0;y<2;y++)t.x[y]=add<D>(mul<D>(a.x[0],b.x[y]),mul<D>(a.x[1],b.x[2+y]));return t;}
template<int D> T direct_pair(const T&a,const T&b){T t;t.n=2;t.s0=b.s1;t.scale=a.scale+b.scale;for(int y=0;y<2;y++){V v=zero<D>();for(int j=0;j<2;j++)for(int x=0;x<2;x++)v=add<D>(v,mul<D>(a.x[2*x+j],b.x[2*j+y]));t.x[y]=v;}return t;}
template<int D> T finish(const T&a,const T&b,const T&c,const T&d){T t;t.n=2;t.s0=8;t.scale=a.scale+b.scale+c.scale+d.scale;for(int i=0;i<2;i++)t.x[i]=mul<D>(mul<D>(mul<D>(a.x[a.n==1?0:i],b.x[b.n==1?0:i]),c.x[c.n==1?0:i]),d.x[d.n==1?0:i]);return t;}
template<int D> Trace oldprod(const G&g){Trace t;for(int j=0;j<4;j++){t[2*j]=leaf<D>(g[2*j]);t[2*j+1]=pair<D>(t[2*j],g[2*j+1]);}t[8]=finish<D>(t[1],t[3],t[5],t[7]);return t;}
template<int D> Trace oldfresh(const G&g){Trace t;for(int j=0;j<4;j++){t[2*j]=leaf<D>(g[2*j]);t[2*j+1]=direct_pair<D>(g[2*j],g[2*j+1]);}t[8]=finish<D>(t[7],t[5],t[3],t[1]);return t;}
struct R{int elim=-1;std::array<T,2>inputs{};int n=0;T out;};
R rleaf(int v,const T&a,const T&t){R r;r.elim=v;r.inputs[0]=a;r.n=1;r.out=t;return r;}
R rpair(int v,const T&a,const T&b,const T&t){R r;r.elim=v;r.inputs={a,b};r.n=2;r.out=t;return r;}
bool match(const R&r,int v,const T&a,const T*b=nullptr){if(r.elim!=v||r.n!=(b?2:1)||r.inputs[0]!=a)return false;return !b||r.inputs[1]==*b;}
template<int D> bool newprod(const G&o,const Trace&old,const G&g,Trace&t){
 // Match literal semantic scopes, exact values, scales, eliminated axes, and dependencies.
 // Unlike numeric-ID reuse, indices shift after deletion/insertion.
 R u0=rleaf(0,o[0],old[0]);if(!match(u0,0,g[0]))return false;t[0]=u0.out;
 t[1]=pair<D>(t[0],g[1]);t[2].n=1;t[2].scale=g[7].scale;t[2].x[0]=add<D>(g[7].x[0],g[7].x[1]);t[3]=pair<D>(t[1],g[2]);
 for(int j=2;j<4;j++){R u=rleaf(2*j,o[2*j],old[2*j]);if(!match(u,2*j,g[2*j-1]))return false;t[2*j]=u.out;
  R v=rpair(2*j+1,old[2*j],o[2*j+1],old[2*j+1]);if(!match(v,2*j+1,t[2*j],&g[2*j]))return false;t[2*j+1]=v.out;}
 t[8]=finish<D>(t[2],t[3],t[5],t[7]);return true;
}
template<int D> Trace newfresh(const G&g){
 Trace t;t[0]=leaf<D>(g[0]);t[1]=direct_pair<D>(g[0],g[1]);t[2].n=1;t[2].scale=g[7].scale;V s=zero<D>();for(int i=0;i<2;i++)s=add<D>(s,g[7].x[i]);t[2].x[0]=s;
 t[3].n=2;t[3].s0=8;t[3].scale=g[0].scale+g[1].scale+g[2].scale;
 for(int y=0;y<2;y++){V v=zero<D>();for(int i=0;i<2;i++)for(int j=0;j<2;j++)for(int k=0;k<2;k++)v=add<D>(v,mul<D>(g[0].x[2*i+j],mul<D>(g[1].x[2*j+k],g[2].x[2*k+y])));t[3].x[y]=v;}
 for(int j=2;j<4;j++){t[2*j]=leaf<D>(g[2*j-1]);t[2*j+1]=direct_pair<D>(g[2*j-1],g[2*j]);}
 t[8]=finish<D>(t[7],t[5],t[3],t[2]);return t;
}
template<int D> T direct(const G&g){T t;t.n=2;t.s0=8;for(auto&a:g)t.scale+=a.scale;
 for(int y=0;y<2;y++){V s=zero<D>();for(int m=0;m<256;m++){V p=one<D>();for(auto&a:g){int x=a.s0==8?y:(m>>a.s0)&1;int j=x;if(a.n==4){int z=a.s1==8?y:(m>>a.s1)&1;j=2*x+z;}p=mul<D>(p,a.x[j]);}s=add<D>(s,p);}t.x[y]=s;}return t;
}
inline void mix(U&h,U x){h^=x;h*=1099511628211ull;h^=h>>32;}
void mixT(U&h,const T&t){mix(h,t.n);mix(h,t.s0);mix(h,t.s1);mix(h,t.scale);for(int j=0;j<t.n;j++){mix(h,t.x[j].a);mix(h,t.x[j].b);}}
struct S{U n=0,fail=0,full=0,hostile=0,hin=1469598103934665603ull,hout=1099511628211ull;};
template<int D> S block(uint32_t a,uint32_t b){
 S s;for(uint32_t k=a;k<b;k++){uint32_t i=k*1000u;if(k==2999999u)i+=999;G g=graph<D>(i);Trace old=oldprod<D>(g),ot=oldfresh<D>(g);
 G ng=edit(g);Trace t,ft=newfresh<D>(ng);s.n++;
 if(old!=ot||!newprod<D>(g,old,ng,t)||t!=ft){s.fail++;break;}
 if((k&1023u)==0){if(direct<D>(g)!=old[8]||direct<D>(ng)!=t[8]){s.fail++;break;}s.full+=2;
  R bad=rleaf(4,g[4],old[4]);bad.inputs[0].s0=0;
  if(match(bad,4,ng[3])){s.fail++;break;}s.hostile++;}
 mix(s.hin,D);for(auto&f:g)mixT(s.hin,f);for(auto&f:ng)mixT(s.hin,f);for(auto&n:t)mixT(s.hout,n);
 }return s;
}
S dispatch(int d,uint32_t a,uint32_t b){switch(d){case 0:return block<0>(a,b);case 1:return block<1>(a,b);case 2:return block<2>(a,b);case 3:return block<3>(a,b);case 4:return block<4>(a,b);default:return block<5>(a,b);}}
int main(int argc,char**argv){
 uint32_t per=argc>1?std::stoul(argv[1]):3000000u,bs=argc>2?std::stoul(argv[2]):100000u;std::string file=argc>3?argv[3]:"native-blocks.tsv";int th=argc>4?std::stoi(argv[4]):3;
 if(!per||per>3000000||!bs)return 2;int nb=(per+bs-1)/bs;std::vector<S> r(6*nb);omp_set_num_threads(th);auto start=std::chrono::steady_clock::now();
 #pragma omp parallel for schedule(dynamic,1)
 for(int j=0;j<6*nb;j++){int d=j/nb;uint32_t a=(j%nb)*bs,b=std::min(per,a+bs);r[j]=dispatch(d,a,b);
 #pragma omp critical
 std::cerr<<"done "<<d<<" "<<a<<".."<<b<<" pass "<<r[j].n-r[j].fail<<" fail "<<r[j].fail<<" secs "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;}
 std::ofstream out(file);out<<"domain\tsample_start\tsample_end_exclusive\tactual_executed\tfailed\tfull_literal_checks\thostile_scope_refused\treused_nodes\trebuilt_nodes\tfresh_work\trebuilt_work\tinput_checksum\toutput_checksum\n";
 U total=0,fail=0;for(int j=0;j<6*nb;j++){int d=j/nb;uint32_t a=(j%nb)*bs,b=std::min(per,a+bs);auto&s=r[j];total+=s.n;fail+=s.fail;U p=s.n-s.fail;
 out<<d<<'\t'<<a<<'\t'<<b<<'\t'<<s.n<<'\t'<<s.fail<<'\t'<<s.full<<'\t'<<s.hostile<<'\t'<<p*5<<'\t'<<p*4<<'\t'<<p*37<<'\t'<<p*19<<'\t'<<std::hex<<s.hin<<'\t'<<s.hout<<std::dec<<'\n';}
 std::cout<<"executed "<<total<<" failed "<<fail<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;return fail?1:0;
}
