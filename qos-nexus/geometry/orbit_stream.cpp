#include <array>
#include <vector>
#include <unordered_map>
#include <fstream>
#include <iostream>
#include <chrono>
#include <stdexcept>
#include <cstdint>
#include <cstring>
#include <string>
#ifdef __unix__
#include <sys/resource.h>
#endif
using namespace std;using U=uint64_t;using I=int64_t;using W=__int128_t;
void req(bool v,const char*s){if(!v)throw runtime_error(s);}
U key(int a,int b=0,int c=0,int d=0){for(int x:{a,b,c})req(x>=-1&&x<15,"template ID out of range");req(d==0||d==-1,"unexpected fourth key");return U(a+1)|(U(b+1)<<4)|(U(c+1)<<8);}
using Clock=chrono::steady_clock;double sec(Clock::time_point t){return chrono::duration<double>(Clock::now()-t).count();}
struct SplitMix{U state,word=0,used=0;int left=0;explicit SplitMix(U s):state(s){}int bit(){if(!left){U z=(state+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;word=z^(z>>31);left=64;}int b=word&1;word>>=1;left--;used++;return b;}};
int sign(W a,W b){if(!a)return (b>0)-(b<0);if(!b)return (a>0)-(a<0);if((a>0)==(b>0))return (a>0)-(a<0);W aa=a<0?-a:a,bb=b<0?-b:b;bool x;if(aa<=(W(1)<<60)&&bb<=(W(1)<<60))x=aa*aa>2*bb*bb;else{throw runtime_error("exact algebraic comparison integer cap");}return x?((a>0)-(a<0)):((b>0)-(b<0));}
struct Weight{int l0,l1;I a,b,c,d;};
// Exact thresholds for all admitted weight classes. For an irrational p the
// interval decision occurs at the first differing binary digit, identically
// to the baseline's interval algorithm; no approximate floating comparison.
U threshold(const Weight&w){I c=w.a+w.c,d=w.b+w.d;
 req(c>0&&d==0&&2*w.a==c&&4*w.b==c* ((w.b>0)-(w.b<0)),"unsupported threshold");
 W a=W(1)<<58, z=0;for(int i=59;i>=0;i--){W q=z+(W(1)<<i);if(q*q<=2*a*a)z=q;}
 U p=U((W(1)<<59)+(w.b>0?z:-z-1));
 req(z*z<2*a*a&&(z+1)*(z+1)>2*a*a,"bad exact prefix");
 return p;}
int choose(const Weight&w,SplitMix&rng){if(w.a==w.c&&w.b==w.d)return rng.bit();
 static const U hi=threshold(Weight{0,0,2,1,2,-1}),lo=threshold(Weight{0,0,2,-1,2,1});
 U p=w.b>0?hi:lo;
 req(w.a==w.c&&w.b==-w.d&&w.a==2*(w.b<0?-w.b:w.b),"unsupported nonuniform branch");
 for(int k=59;k>=0;k--){int b=rng.bit(),x=(p>>k)&1;if(b!=x)return b;}
 throw runtime_error("exact random interval cap");}
struct T{int dl,dr,e;};struct E{int len;I a,b,c,d;};struct R{int next;I g;};struct A{int next,m,k,f;};
template<class V>struct Dense{
 struct Item{U first;V second;bool valid=false;};array<Item,4096>x{};
 pair<Item*,bool> emplace(U k,V v){req(k<x.size(),"dense key range");auto&i=x[k];if(i.valid)return {&i,false};i={k,v,true};return {&i,true};}
 Item* find(U k){if(k>=x.size()||!x[k].valid)return nullptr;return &x[k];}
 Item* end(){return nullptr;}
};
struct Tables{vector<T> ts;vector<E> es;vector<pair<int,int>> vs;Dense<array<int,3>> G;Dense<R> Rr;Dense<int>L;Dense<Weight> Wt;Dense<int>C;Dense<A>Amp;
 explicit Tables(string path){ifstream f(path);req(bool(f),"table open");char h;int n;while(f>>h>>n){req(n>=0&&n<256,"table size");for(int i=0;i<n;i++){int a,b,c,d;I x,y,z,w;switch(h){case 'T':{T t;f>>t.dl>>t.dr>>t.e;ts.push_back(t);break;}case 'G':{req(n==0,"unexpected gate table");array<int,3>v;f>>a>>b>>c>>d;for(int&j:v)f>>j;req(G.emplace(key(a,b,c,d),v).second,"duplicate gate");break;}case 'E':{E e;f>>e.len>>e.a>>e.b>>e.c>>e.d;es.push_back(e);break;}case 'R':{R r;f>>a>>b>>r.next>>r.g;req(Rr.emplace(key(a,b),r).second,"duplicate R");break;}case 'L':f>>a>>b>>c>>d>>x>>y>>z>>w;req(L.emplace(key(a,b,c),d).second,"duplicate L");break;case 'W':{Weight t;f>>a>>b>>c>>t.l0>>t.l1>>t.a>>t.b>>t.c>>t.d;req(Wt.emplace(key(a,b,c),t).second,"duplicate W");break;}case 'C':f>>a>>b>>c;req(C.emplace(key(a,b),c).second,"duplicate C");break;case 'A':{A t;f>>a>>b>>c>>t.next>>t.m>>t.k>>t.f;req(Amp.emplace(key(a,b,c),t).second,"duplicate A");break;}case 'V':f>>a>>b;vs.push_back({a,b});break;default:throw runtime_error("bad table section");}req(bool(f),"bad table data");}}req(ts.size()&&es.size()&&vs.size(),"empty table");}};
template<class M> auto& lookup(M&m,U k){auto it=m.find(k);req(it!=m.end(),"uncompiled exact transition; no approximation");return it->second;}
// 3-position normal-basis chart; cyclic Frobenius address, not amplitudes.
struct Cursor{
 int x;explicit Cursor(int v=1):x(v){req(v==1||v==2||v==4,"bad orbit code");}
 void next(){x=((x<<1)|(x>>2))&7;}
 void prev(){x=((x>>1)|(x<<2))&7;}
};
struct Orbit{U n,amplitude_visits=0,right_visits=0,cut_visits=0,measurement_visits=0,build_visits=0,logical=0,h_updates=0;Tables&t;int a,ai,b,c,ch,tail;string mode;
 Orbit(U N,Tables&tab,string m,string layout,string chart):n(N),t(tab),mode(m){
 req(n>=4&&n<=10000000&&n%6==4,"width cap/shape");req(mode=="all"||mode=="single"||mode=="none","H mode");ifstream f(layout);f>>a>>ai>>b>>c>>ch>>tail;req(bool(f),"layout");ifstream g(chart);int x,y,z;g>>x>>y>>z;req(bool(g)&&x==1&&y==2&&z==4,"unsupported normal orbit");}
 int id(U i,int q,bool post){if(i==0){req(q==1,"first");return a;}if(i==n-1){req(q==1,"tail");return tail;}
 if(q==1)return ai;if(q==2)return b;req(q==4,"invalid code");return post&&(mode=="all"||(mode=="single"&&i==n/2))?ch:c;}
 int right_at(U i,int code){if(i==0||i==n)return 0;return code==2?2:1;}
 U build(bool post){Cursor q;int prev=1;U bytes=0,updates=0;for(U i=0;i<n;i++,q.next()){
  int x=id(i,q.x,post);auto y=t.ts.at(x);req(y.dl==prev&&y.dr<=2,"dimension/chart mismatch");prev=y.dr;bytes+=U(y.dl)*y.dr*64;updates+=x==ch;build_visits++;
 }req(prev==1,"terminal dimension");logical=bytes;h_updates=updates;return bytes;}
 void amplitude(int mode_amp,bool post){Cursor q;int v=0;U m=0,k=0,f=0,den=0;for(U i=0;i<n;i++,q.next()){
  int x=id(i,q.x,post);auto z=lookup(t.Amp,key(x,v,int(mode_amp==1&&i<2)));v=z.next;m+=z.m;k+=z.k;f+=z.f;den+=t.ts[x].e;amplitude_visits++;}
  req(t.vs[v].second==1&&k%8==U(mode_amp?5:0)&&2*den==m+n+(post?2*(n/3):0)&&f==(post?n/3:0),"analytic amplitude mismatch");
  cout<<"AMP "<<(post?"postH":"preH")<<" phase "<<(k%8)<<" sqrt2_exponent "<<m<<" local_denom_exponent "<<den<<" F_exponent "<<f<<"\n";
 }
 void norm(){Cursor q(1),next(2);U pw=0,den=0;for(U i=n;i-->0;q.prev(),next.prev()){
   int x=id(i,q.x,true);auto r=lookup(t.Rr,key(x,right_at(i+1,next.x)));req(r.next==right_at(i,q.x)&&r.g>0&&!(r.g&(r.g-1)),"right orbit recurrence mismatch");pw+=__builtin_ctzll(r.g);den+=2*t.ts[x].e;right_visits++;
 }E e=t.es[right_at(0,1)];req(e.len==1&&e.a>0&&!e.b&&!e.c&&!e.d&&!(e.a&(e.a-1))&&pw+__builtin_ctzll(e.a)==den,"exact norm mismatch");}
 U cuts(){Cursor q;int l=0;U count=0;for(U i=0;i+1<n;i++){int x=id(i,q.x,true);l=lookup(t.L,key(x,l,-1));q.next();count+=lookup(t.C,key(l,right_at(i+1,q.x)));cut_visits++;}return count;}
 // Output all raw physical measurement bytes using a bounded 64KiB buffer.
 struct Sample{U nonuniform=0,ones=0,bits=0;};Sample measure(U seed,string path){SplitMix rng(seed);array<uint8_t,65536>out{};size_t fill=0;ofstream f(path,ios::binary);req(bool(f),"output open");Cursor q;int l=0;Sample s;
 for(U i=0;i<n;i++){int x=id(i,q.x,true);q.next();auto w=lookup(t.Wt,key(x,l,right_at(i+1,q.x)));s.nonuniform+=w.a!=w.c||w.b!=w.d;int bit=choose(w,rng);out[fill++]=bit;s.ones+=bit;l=bit?w.l1:w.l0;measurement_visits++;if(fill==out.size()){f.write((char*)out.data(),fill);fill=0;}}
 if(fill)f.write((char*)out.data(),fill);req(bool(f),"output write");s.bits=rng.used;return s;}
 void export_state(string path){ofstream f(path,ios::binary);req(bool(f),"state open");array<uint8_t,65536>out{};size_t fill=0;Cursor q;for(U i=0;i<n;i++,q.next()){out[fill++]=id(i,q.x,true);if(fill==out.size()){f.write((char*)out.data(),fill);fill=0;}}if(fill)f.write((char*)out.data(),fill);req(bool(f),"state write");}
};
int main(int argc,char**argv){try{if(argc!=8)return 2;U n=stoull(argv[2]),seed=stoull(argv[3]);Tables tab(argv[1]);Orbit s(n,tab,argv[5],argv[6],argv[7]);auto t=Clock::now();
 s.build(false);cout<<"BUILD_PRE local_sites "<<n<<" seconds "<<sec(t)<<" logical_bytes "<<s.logical<<endl;
 t=Clock::now();s.amplitude(0,false);s.amplitude(1,false);cout<<"AMPLITUDE_PRE seconds "<<sec(t)<<endl;
 t=Clock::now();s.build(true);req(s.h_updates==(s.mode=="all"?n/3:s.mode=="single"?1:0),"H count mismatch");cout<<"BUILD_POST local_updates "<<s.h_updates<<" seconds "<<sec(t)<<endl;
 if(s.mode=="all"){t=Clock::now();s.amplitude(0,true);cout<<"AMPLITUDE_POST seconds "<<sec(t)<<endl;}
 t=Clock::now();s.norm();cout<<"NORM exact 1 seconds "<<sec(t)<<endl;
 t=Clock::now();U cuts=s.cuts();req(cuts==n-1,"cut proof failed");cout<<"CUTS entangled "<<cuts<<" seconds "<<sec(t)<<endl;
 t=Clock::now();auto z=s.measure(seed,argv[4]);req(z.nonuniform==s.h_updates,"conditional count mismatch");cout<<"SAMPLE bits "<<n<<" nonuniform "<<z.nonuniform<<" random_bits "<<z.bits<<" ones "<<z.ones<<" seconds "<<sec(t)<<endl;
 t=Clock::now();s.export_state(string(argv[4])+".state_ids");cout<<"EXPORT seconds "<<sec(t)<<endl;U rss=0;
#ifdef __unix__
 struct rusage ru{};getrusage(RUSAGE_SELF,&ru);rss=U(ru.ru_maxrss)*1024;
#endif
 cout<<"FINAL passed 1 wires "<<n<<" max_bond 2 source_gates "<<2*n+2*(n/3)-1+s.h_updates<<" amplitude_visits "<<s.amplitude_visits<<" right_visits "<<s.right_visits<<" cut_visits "<<s.cut_visits<<" measurement_visits "<<s.measurement_visits<<" build_visits "<<s.build_visits<<" site_id_array_bytes 0 right_id_array_bytes 0 output_buffer_bytes 65536 state_export_bytes "<<n<<" logical_uninterned_bytes "<<s.logical<<" peak_rss_bytes "<<rss<<endl;return 0;
 }catch(exception&e){cerr<<"REFUSED "<<e.what()<<endl;return 2;}}
