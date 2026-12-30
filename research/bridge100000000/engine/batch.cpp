#include <array>
#include <vector>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <fstream>
#include <iomanip>
#include <chrono>
#include <algorithm>
#include <stdexcept>
#include <string>
#include <numeric>
#include <omp.h>
using I=int64_t;using U=uint64_t;
struct V{I a=0,b=0;bool operator==(const V&o)const{return a==o.a&&b==o.b;}bool operator!=(const V&o)const{return !(*this==o);}};
struct T{std::array<V,4> x{};int n=0;bool operator==(const T&o)const{return n==o.n&&x==o.x;}bool operator!=(const T&o)const{return !(*this==o);}};
using G=std::array<T,7>;using Trace=std::array<T,7>;
constexpr I INF=1000000000;
template<int D> V add(V x,V y){
 if constexpr(D==0)return {x.a|y.a,0};
 if constexpr(D==5)return {std::min(x.a,y.a),0};
 return {x.a+y.a,x.b+y.b};
}
template<int D> V mul(V x,V y){
 if constexpr(D==0)return {x.a&y.a,0};
 if constexpr(D==5)return {x.a==INF||y.a==INF?INF:x.a+y.a,0};
 if constexpr(D==4)return {x.a*y.a-x.b*y.b,x.a*y.b+x.b*y.a};
 return {x.a*y.a,0};
}
template<int D> V zero(){if constexpr(D==5)return {INF,0};return {0,0};}
template<int D> V one(){if constexpr(D==5)return {0,0};return {1,0};}
// Fixed denominator 2 for D2,D3,D4 original leaves; nodes have implicit
// product denominator by number of original factors. D5 finite cost numerator/2.
template<int D> V entry(int bit,int slot){
 if constexpr(D==0)return {bit,0};
 if constexpr(D==1||D==2)return {1+bit,0};
 if constexpr(D==3)return {bit?(slot%3==0?-2:2):(slot%2?-1:1),0};
 if constexpr(D==4)return bit?V{slot%2?-1:1,1}:V{1,slot%3==0?-1:0};
 return {bit?(slot%4==0?INF:slot%5+3):slot%5-2,0};
}
template<int D> G graph(uint32_t key){
 G g;for(int f=0;f<7;f++){g[f].n=f==6?2:4;for(int i=0;i<g[f].n;i++){int s=4*f+i;g[f].x[i]=entry<D>((key>>s)&1,s);}}return g;
}
template<int D> int64_t key_of(const G&g){
 uint32_t key=0;for(int f=0;f<7;f++){int n=f==6?2:4;if(g[f].n!=n)return -1;
 for(int i=0;i<n;i++){int s=4*f+i;if(g[f].x[i]==entry<D>(1,s))key|=1u<<s;else if(g[f].x[i]!=entry<D>(0,s))return -1;}
 for(int i=n;i<4;i++)if(g[f].x[i]!=V{})return -1;
 }return key;
}
// leaf IDs 0..6, derived IDs 7..13. Exact topological dependency DAG.
constexpr int depn[7]={1,2,1,2,1,2,4};
constexpr int deps[7][4]={{0,-1,-1,-1},{7,1,-1,-1},{2,-1,-1,-1},{9,3,-1,-1},{4,-1,-1,-1},{11,5,-1,-1},{8,10,12,6}};
constexpr int opwork[7]={2,6,2,6,2,6,6}; // actual local calls, fresh=30
struct Receipt{int node=-1,nd=0;std::array<int,4> ids{{-1,-1,-1,-1}};std::array<T,4> in{};T out{};bool operator==(const Receipt&o)const{return node==o.node&&nd==o.nd&&ids==o.ids&&in==o.in&&out==o.out;}};
struct Cache{G g;Trace t;std::array<Receipt,7> r;int domain=-1;uint32_t version=0;bool operator==(const Cache&o)const{return g==o.g&&t==o.t&&r==o.r&&domain==o.domain&&version==o.version;}};
const T&lookup(const Cache&c,int i){return i<7?c.g[i]:c.t[i-7];}
Receipt make_receipt(const Cache&c,int n){
 Receipt r;r.node=7+n;r.nd=depn[n];for(int j=0;j<r.nd;j++){r.ids[j]=deps[n][j];r.in[j]=lookup(c,r.ids[j]);}r.out=c.t[n];return r;
}
template<int D> T node(const Cache&c,int n){
 T t;t.n=2;
 if(n<6&&n%2==0){const T&a=lookup(c,deps[n][0]);for(int y=0;y<2;y++)t.x[y]=add<D>(a.x[y],a.x[2+y]);}
 else if(n<6){const T&m=lookup(c,deps[n][0]);const T&b=lookup(c,deps[n][1]);for(int y=0;y<2;y++)t.x[y]=add<D>(mul<D>(m.x[0],b.x[y]),mul<D>(m.x[1],b.x[2+y]));}
 else{for(int y=0;y<2;y++)t.x[y]=mul<D>(mul<D>(mul<D>(c.t[1].x[y],c.t[3].x[y]),c.t[5].x[y]),c.g[6].x[y]);}
 return t;
}
template<int D> Cache baseline(const G&g,uint32_t key){
 Cache c;c.g=g;c.domain=D;c.version=key;for(int n=0;n<7;n++){c.t[n]=node<D>(c,n);c.r[n]=make_receipt(c,n);}return c;
}
// Independent fresh transfer: explicit original factor pair path sums; no cached node or receipt used.
template<int D> Trace fresh(const G&g){
 Trace t{};for(int j=0;j<3;j++){int n=2*j;const T&a=g[n];const T&b=g[n+1];t[n].n=t[n+1].n=2;
 for(int z=0;z<2;z++){V q=zero<D>();for(int x=0;x<2;x++)q=add<D>(q,a.x[2*x+z]);t[n].x[z]=q;}
 for(int y=0;y<2;y++){V q=zero<D>();for(int x=0;x<2;x++)for(int z=0;z<2;z++)q=add<D>(q,mul<D>(a.x[2*x+z],b.x[2*z+y]));t[n+1].x[y]=q;}
 }t[6].n=2;for(int y=0;y<2;y++)t[6].x[y]=mul<D>(mul<D>(g[6].x[y],t[5].x[y]),mul<D>(t[3].x[y],t[1].x[y]));return t;
}
// Fully independent literal product over all 64 hidden joint assignments (sample audit).
template<int D> T direct(const G&g){
 T t;t.n=2;for(int y=0;y<2;y++){V s=zero<D>();for(int mask=0;mask<64;mask++){V p=one<D>();for(int j=0;j<3;j++){int x=(mask>>(2*j))&1,z=(mask>>(2*j+1))&1;p=mul<D>(p,g[2*j].x[2*x+z]);p=mul<D>(p,g[2*j+1].x[2*z+y]);}p=mul<D>(p,g[6].x[y]);s=add<D>(s,p);}t.x[y]=s;}return t;
}
template<int D> bool validate_cache(const Cache&c,const Trace*known=nullptr){
 if(c.domain!=D||key_of<D>(c.g)!=(int64_t)c.version)return false;
 Trace f=known?*known:fresh<D>(c.g);if(f!=c.t)return false;
 for(int n=0;n<7;n++)if(!(make_receipt(c,n)==c.r[n]))return false;return true;
}
struct Edit{int f=-1;T expected,replacement;};
struct Batch{int count=2,domain=-1;uint32_t expected_version=0;std::array<Edit,2> e;};
struct Delta{Cache cache;uint8_t mask=0;int work=0;};
template<int D> Edit toggle(const G&g,int f,int pos){
 Edit e;e.f=f;e.expected=g[f];e.replacement=g[f];int slot=4*f+pos;e.replacement.x[pos]=entry<D>(e.expected.x[pos]==entry<D>(0,slot)?1:0,slot);return e;
}
template<int D> Batch intended(const Cache&c,uint32_t i){
 int p=(i>>2)%7,q=(p+1+((i>>5)%6))%7;Batch b;b.expected_version=c.version;b.domain=c.domain;
 b.e[0]=toggle<D>(c.g,p,(i>>8)%c.g[p].n);b.e[1]=toggle<D>(c.g,q,(i>>11)%c.g[q].n);return b;
}
template<int D> bool propose(const Cache&c,const Batch&b,G&g,uint32_t&key,uint16_t&leaves){
 if(b.count<1||b.count>2||b.domain!=D||b.expected_version!=c.version)return false;
 g=c.g;leaves=0;
 for(int j=0;j<b.count;j++){const Edit&e=b.e[j];if(e.f<0||e.f>=7||(leaves&(1u<<e.f))||e.expected!=c.g[e.f]||e.expected==e.replacement||e.replacement.n!=e.expected.n)return false;leaves|=1u<<e.f;g[e.f]=e.replacement;}
 int64_t k=key_of<D>(g);if(k<0)return false;key=(uint32_t)k;return true;
}
uint8_t closure(uint16_t leaves){uint16_t all=leaves;uint8_t m=0;for(int n=0;n<7;n++){bool any=false;for(int j=0;j<depn[n];j++)any|=(all>>deps[n][j])&1;if(any){all|=1u<<(7+n);m|=1u<<n;}}return m;}
uint8_t closure_independent(uint16_t leaves){
 // Derived dependency leaf sets independently expressed by the mathematical branch graph.
 uint8_t m=0;for(int j=0;j<3;j++){if(leaves&(1u<<(2*j)))m|=1u<<(2*j);if(leaves&(3u<<(2*j)))m|=1u<<(2*j+1);}if(leaves)m|=64;return m;
}
int work_of(uint8_t m){int w=0;for(int n=0;n<7;n++)if(m&(1u<<n))w+=opwork[n];return w;}
template<int D> bool apply(const Cache&c,const Batch&b,Delta&out,bool old_verified){
 if(!old_verified&&!validate_cache<D>(c))return false;
 G g;uint16_t leaves;uint32_t key;if(!propose<D>(c,b,g,key,leaves))return false;
 Delta d;d.cache=c;d.cache.g=g;d.cache.version=key;d.mask=closure(leaves);d.work=0;
 for(int n=0;n<7;n++){if(d.mask&(1u<<n)){d.cache.t[n]=node<D>(d.cache,n);d.cache.r[n]=make_receipt(d.cache,n);d.work+=opwork[n];}
 else if(!(make_receipt(d.cache,n)==c.r[n]))return false;}
 out=d;return true;
}
template<int D> bool verify_delta(const Cache&old,const Batch&b,const Delta&d,const Trace&f){
 G g;uint16_t leaves;uint32_t key;if(!propose<D>(old,b,g,key,leaves))return false;
 uint8_t expected=closure_independent(leaves);if(d.mask!=expected||d.work!=work_of(expected)||d.cache.g!=g||d.cache.version!=key||!validate_cache<D>(d.cache,&f))return false;
 for(int n=0;n<7;n++)if(!(expected&(1u<<n))&&(d.cache.t[n]!=old.t[n]||!(d.cache.r[n]==old.r[n])))return false;
 return true;
}
template<int D> bool apply_public(const Cache&c,const Batch&b,Delta&out){return apply<D>(c,b,out,false);}
template<int D> bool verify_public(const Cache&c,const Batch&b,const Delta&d){
 if(!validate_cache<D>(c))return false;
 G g;uint16_t l;uint32_t key;if(!propose<D>(c,b,g,key,l))return false;
 return verify_delta<D>(c,b,d,fresh<D>(g));
}
std::array<I,4> norm_prob(const T&t){
 I z=t.x[0].a+t.x[1].a; if(z<=0)throw std::runtime_error("zero partition");
 I a=std::gcd(t.x[0].a,z),b=std::gcd(t.x[1].a,z);
 return {t.x[0].a/a,z/a,t.x[1].a/b,z/b};
}
struct S{
 U executed=0,pass=0,counter=0,refused=0,failed=0,fresh_checks=0,old_checks=0,direct_checks=0,strict_savings=0;
 U batch_nodes=0,seq_nodes=0,fresh_nodes=0,batch_work=0,seq_work=0,fresh_work=0;
 U hin=1469598103934665603ull,hout=1099511628211ull;
};
inline void mix(U&h,U x){h^=x;h*=1099511628211ull;h^=h>>32;}
void mix_table(U&h,const T&t){mix(h,t.n);for(int j=0;j<t.n;j++){mix(h,(U)t.x[j].a);mix(h,(U)t.x[j].b);}}
void mix_batch(U&h,const Batch&b){mix(h,b.count);mix(h,(U)b.domain);mix(h,b.expected_version);for(const auto&e:b.e){mix(h,(U)e.f);mix_table(h,e.expected);mix_table(h,e.replacement);}}
void mix_output(U&h,const Trace&t){for(auto&a:t)mix_table(h,a);}
int bits(uint8_t m){return __builtin_popcount((unsigned)m);}
template<int D> bool run_case(uint32_t i,S&s){
 // First 22 actual factor-table bits are injective in i (< 3,000,000 < 2^22).
 // Upper four actual bits are derived from the same semantic integer.
 uint32_t key=i|(((i*2654435761u)>>28)<<22);
 G g=graph<D>(key);Cache c=baseline<D>(g,key);Trace oldfresh=fresh<D>(g);s.old_checks++;
 if(!validate_cache<D>(c,&oldfresh))return false;
 Batch legit=intended<D>(c,i);G ng;uint32_t nk;uint16_t leaves;if(!propose<D>(c,legit,ng,nk,leaves))return false;
 Trace f=fresh<D>(ng);s.fresh_checks++;
 Delta d;if(!apply<D>(c,legit,d,true)||!verify_delta<D>(c,legit,d,f))return false;
 if constexpr(D==2){if(norm_prob(d.cache.t[6])!=norm_prob(f[6]))return false;}
 if((i&1023u)==0){Delta q;if(direct<D>(g)!=oldfresh[6]||direct<D>(ng)!=f[6]||!apply_public<D>(c,legit,q)||!(q.cache==d.cache)||!verify_public<D>(c,legit,d))return false;s.direct_checks+=2;}
 mix(s.hin,D);for(auto&t:g)mix_table(s.hin,t);mix_batch(s.hin,legit);mix_output(s.hout,f);mix(s.hout,d.mask);mix(s.hout,d.work);
 if(i<1800000u){
  Batch a=legit;a.count=1;Delta da;if(!apply<D>(c,a,da,true))return false;
  Batch b=legit;b.count=1;b.e[0]=legit.e[1];b.expected_version=da.cache.version;Delta db;if(!apply<D>(da.cache,b,db,true)||!(db.cache==d.cache))return false;
  Batch reverse=legit;std::swap(reverse.e[0],reverse.e[1]);Delta rev;if(!apply<D>(c,reverse,rev,true)||!(rev.cache==d.cache)||rev.mask!=d.mask||rev.work!=d.work)return false;
  int sw=da.work+db.work;if(sw<d.work)return false;
  s.pass++;s.batch_nodes+=bits(d.mask);s.seq_nodes+=bits(da.mask)+bits(db.mask);s.fresh_nodes+=7;s.batch_work+=d.work;s.seq_work+=sw;s.fresh_work+=30;s.strict_savings+=sw>d.work;
  mix(s.hout,0);mix(s.hout,sw);return true;
 }
 if(i<2400000u){
  int mode=i%4;mix(s.hin,mode);Delta sentinel=d;
  if(mode<2){Cache bad=c;if(mode==0)bad.t[(i>>4)%7].x[0].a^=1;else bad.r[(i>>4)%7].in[0].x[0].a^=1;
   if(validate_cache<D>(bad)||apply_public<D>(bad,legit,sentinel)||!(sentinel.cache==d.cache)||sentinel.mask!=d.mask||sentinel.work!=d.work)return false;
  }else{Delta bad=d;if(mode==2)bad.mask^=1u<<(__builtin_ctz((unsigned)d.mask));else bad.cache.r[__builtin_ctz((unsigned)d.mask)].in[0].x[0].a^=1;
   if(verify_public<D>(c,legit,bad))return false;
  }s.counter++;mix(s.hout,1);return true;
 }
 Batch bad=legit;int mode=i%7;mix(s.hin,mode);
 if(mode==0)bad.e[1].f=bad.e[0].f;
 if(mode==1)bad.e[0].expected.x[0].a^=1;
 if(mode==2)bad.expected_version^=1;
 if(mode==3)bad.e[0].replacement.n=3;
 if(mode==4)bad.e[0].replacement=bad.e[0].expected;
 if(mode==5)bad.e[0].f=7;
 if(mode==6)bad.domain=(D+1)%6;
 mix_batch(s.hin,bad);
 Delta sentinel=d;if(apply<D>(c,bad,sentinel,true)||!(sentinel.cache==d.cache)||sentinel.mask!=d.mask||sentinel.work!=d.work)return false;
 s.refused++;mix(s.hout,2);return true;
}
template<int D> S run_block(uint32_t a,uint32_t b){
 S s;for(uint32_t i=a;i<b;i++){s.executed++;if(!run_case<D>(i,s)){s.failed++;break;}}return s;
}
S dispatch(int d,uint32_t a,uint32_t b){switch(d){case 0:return run_block<0>(a,b);case 1:return run_block<1>(a,b);case 2:return run_block<2>(a,b);case 3:return run_block<3>(a,b);case 4:return run_block<4>(a,b);default:return run_block<5>(a,b);}}
int main(int argc,char**argv){
 uint32_t per=argc>1?std::stoul(argv[1]):3000000u;uint32_t block=argc>2?std::stoul(argv[2]):100000u;std::string path=argc>3?argv[3]:"blocks.tsv";int threads=argc>4?std::stoi(argv[4]):3;
 if(per>3000000||!per||!block)return 2;
 int nb=(per+block-1)/block;std::vector<S> rows(6*nb);auto start=std::chrono::steady_clock::now();omp_set_num_threads(threads);
 #pragma omp parallel for schedule(dynamic,1)
 for(int j=0;j<6*nb;j++){int d=j/nb;uint32_t a=(j%nb)*block,b=std::min(per,a+block);rows[j]=dispatch(d,a,b);
 #pragma omp critical
 {std::cerr<<"complete d="<<d<<" "<<a<<".."<<b<<" pass "<<rows[j].pass<<" counter "<<rows[j].counter<<" refused "<<rows[j].refused<<" failed "<<rows[j].failed<<" sec "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;}
 }
 std::ofstream out(path);out<<"domain\tstart_id\tend_id_exclusive\texecuted\tpass\tcounterexample\trefused\tfailed\tfresh_checks\told_checks\tdirect_checks\tstrict_batch_vs_seq\tbatch_nodes\tseq_nodes\tfresh_nodes\tbatch_work\tseq_work\tfresh_work\tinput_checksum\toutput_checksum\n";
 U fails=0,total=0;
 for(int j=0;j<6*nb;j++){int d=j/nb;U a=(j%nb)*block,b=std::min<U>(per,a+block),base=64000000ull+d*3000000ull;auto&s=rows[j];fails+=s.failed;total+=s.executed;
 out<<d<<'\t'<<base+a<<'\t'<<base+b<<'\t'<<s.executed<<'\t'<<s.pass<<'\t'<<s.counter<<'\t'<<s.refused<<'\t'<<s.failed<<'\t'<<s.fresh_checks<<'\t'<<s.old_checks<<'\t'<<s.direct_checks<<'\t'<<s.strict_savings<<'\t'<<s.batch_nodes<<'\t'<<s.seq_nodes<<'\t'<<s.fresh_nodes<<'\t'<<s.batch_work<<'\t'<<s.seq_work<<'\t'<<s.fresh_work<<'\t'<<std::hex<<s.hin<<'\t'<<s.hout<<std::dec<<'\n';}
 std::cout<<"executed "<<total<<" failed "<<fails<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;return fails?1:0;
}
