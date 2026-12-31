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
U key(int a,int b=0,int c=0,int d=0){for(int x:{a,b,c,d})req(x>=-1&&x<255,"template ID out of range");return U(a+1)|(U(b+1)<<8)|(U(c+1)<<16)|(U(d+1)<<24);}
using Clock=chrono::steady_clock;double sec(Clock::time_point t){return chrono::duration<double>(Clock::now()-t).count();}
struct SplitMix{U state,word=0,used=0;int left=0;explicit SplitMix(U s):state(s){}int bit(){if(!left){U z=(state+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;word=z^(z>>31);left=64;}int b=word&1;word>>=1;left--;used++;return b;}};
int sign(W a,W b){if(!a)return (b>0)-(b<0);if(!b)return (a>0)-(a<0);if((a>0)==(b>0))return (a>0)-(a<0);W aa=a<0?-a:a,bb=b<0?-b:b;bool x;if(aa<=(W(1)<<60)&&bb<=(W(1)<<60))x=aa*aa>2*bb*bb;else{throw runtime_error("exact algebraic comparison integer cap");}return x?((a>0)-(a<0)):((b>0)-(b<0));}
struct Weight{int l0,l1;I a,b,c,d;};
int choose(const Weight&w,SplitMix&rng){I c=w.a+w.c,d=w.b+w.d;req(sign(w.a,w.b)>0&&sign(w.c,w.d)>0,"bad weight");U u=0;for(int k=1;k<=60;k++){u=(u<<1)|rng.bit();W den=W(1)<<k;if(sign(W(w.a)*den-W(c)*(u+1),W(w.b)*den-W(d)*(u+1))>=0)return 0;if(sign(W(w.a)*den-W(c)*u,W(w.b)*den-W(d)*u)<=0)return 1;}throw runtime_error("exact random interval cap");}
struct T{int dl,dr,e;};struct E{int len;I a,b,c,d;};struct R{int next;I g;};struct A{int next,m,k,f;};
struct Tables{vector<T> ts;vector<E> es;vector<pair<int,int>> vs;unordered_map<U,array<int,3>> G;unordered_map<U,R> Rr;unordered_map<U,int>L;unordered_map<U,Weight> Wt;unordered_map<U,int>C;unordered_map<U,A>Amp;
 explicit Tables(string path){ifstream f(path);req(bool(f),"table open");char h;int n;while(f>>h>>n){req(n>=0&&n<256,"table size");for(int i=0;i<n;i++){int a,b,c,d;I x,y,z,w;switch(h){case 'T':{T t;f>>t.dl>>t.dr>>t.e;ts.push_back(t);break;}case 'G':{array<int,3>v;f>>a>>b>>c>>d;for(int&j:v)f>>j;req(G.emplace(key(a,b,c,d),v).second,"duplicate gate");break;}case 'E':{E e;f>>e.len>>e.a>>e.b>>e.c>>e.d;es.push_back(e);break;}case 'R':{R r;f>>a>>b>>r.next>>r.g;req(Rr.emplace(key(a,b),r).second,"duplicate R");break;}case 'L':f>>a>>b>>c>>d>>x>>y>>z>>w;req(L.emplace(key(a,b,c),d).second,"duplicate L");break;case 'W':{Weight t;f>>a>>b>>c>>t.l0>>t.l1>>t.a>>t.b>>t.c>>t.d;req(Wt.emplace(key(a,b,c),t).second,"duplicate W");break;}case 'C':f>>a>>b>>c;req(C.emplace(key(a,b),c).second,"duplicate C");break;case 'A':{A t;f>>a>>b>>c>>t.next>>t.m>>t.k>>t.f;req(Amp.emplace(key(a,b,c),t).second,"duplicate A");break;}case 'V':f>>a>>b;vs.push_back({a,b});break;default:throw runtime_error("bad table section");}req(bool(f),"bad table data");}}req(ts.size()&&es.size()&&vs.size(),"empty table");}};
template<class M> auto& lookup(M&m,U k){auto it=m.find(k);req(it!=m.end(),"uncompiled exact transition; no approximation");return it->second;}
struct State{U n,gate=0,H=0,T=0,CCX=0,CZ=0,logical=0,amplitude_visits=0,right_visits=0,left_visits=0,cut_visits=0,measurement_visits=0;int maxbond=1;Tables&t;vector<uint8_t>id;
 State(U N,Tables&tab):n(N),t(tab),id(N,0){req(n<=10000000&&n>=4,"wire cap");logical=64*n;}
 U bytes(int i){return U(t.ts[i].dl)*t.ts[i].dr*64;}
 void assign(U q,int j){req(j>=0&&j<int(t.ts.size()),"bad tensor id");logical=logical-bytes(id[q])+bytes(j);id[q]=j;maxbond=max(maxbond,max(t.ts[j].dl,t.ts[j].dr));req(maxbond<=4,"bond cap");}
 void one(U q,int op){auto v=lookup(t.G,key(op,id[q],-1,-1));assign(q,v[0]);gate++;H+=op==0;T+=op==1;}
 void two(U q){req(q+1<n&&t.ts[id[q]].dr==t.ts[id[q+1]].dl&&t.ts[id[q]].dr*2<=4,"bond cap would be exceeded before mutation");auto v=lookup(t.G,key(2,id[q],id[q+1],-1));assign(q,v[0]);assign(q+1,v[1]);gate++;CZ++;}
 void three(U q){req(q+2<n&&t.ts[id[q]].dr==t.ts[id[q+1]].dl&&t.ts[id[q+1]].dr==t.ts[id[q+2]].dl&&t.ts[id[q]].dr*2<=4&&t.ts[id[q+1]].dr*2<=4,"bond cap would be exceeded before mutation");auto v=lookup(t.G,key(3,id[q],id[q+1],id[q+2]));assign(q,v[0]);assign(q+1,v[1]);assign(q+2,v[2]);gate++;CCX++;}
 void amplitude(int mode,bool final){int v=0;U m=0,k=0,f=0,den=0;for(U i=0;i<n;i++){auto a=lookup(t.Amp,key(id[i],v,int(mode==1&&i<2)));v=a.next;m+=a.m;k+=a.k;f+=a.f;den+=t.ts[id[i]].e;amplitude_visits++;}req(t.vs[v].second==1&&k%8==U(mode?5:0)&&2*den==m+n+(final?2*(n/3):0)&&f==(final?n/3:0),"analytic global amplitude mismatch");cout<<"AMP "<<(final?"postH":"preH")<<" phase "<<(k%8)<<" sqrt2_exponent "<<m<<" local_denom_exponent "<<den<<" F_exponent "<<f<<"\n";}
 vector<uint8_t>right(){vector<uint8_t>r(n+1);U pw=0,den=0;for(U i=n;i-->0;){auto a=lookup(t.Rr,key(id[i],r[i+1]));req(a.g>0&&!(a.g&(a.g-1)),"non-dyadic norm factor");r[i]=a.next;pw+=__builtin_ctzll(a.g);den+=2*t.ts[id[i]].e;right_visits++;}E e=t.es[r[0]];req(e.len==1&&e.a>0&&!e.b&&!e.c&&!e.d&&!(e.a&(e.a-1))&&pw+__builtin_ctzll(e.a)==den,"exact norm mismatch");return r;}
 U cuts(const vector<uint8_t>&r){int l=0;U c=0;for(U i=0;i+1<n;i++){l=lookup(t.L,key(id[i],l,-1));left_visits++;c+=lookup(t.C,key(l,r[i+1]));cut_visits++;}return c;}
 struct Sample{U nonuniform=0,ones=0,bits=0,firstsite=0;Weight first{};};
 Sample measure(const vector<uint8_t>&r,U seed,string path){SplitMix rng(seed);vector<uint8_t>out(n);Sample s;int l=0;for(U i=0;i<n;i++){auto w=lookup(t.Wt,key(id[i],l,r[i+1]));if(w.a!=w.c||w.b!=w.d){if(!s.nonuniform){s.firstsite=i;s.first=w;}s.nonuniform++;}int b=choose(w,rng);out[i]=b;s.ones+=b;l=b?w.l1:w.l0;measurement_visits++;}s.bits=rng.used;ofstream f(path,ios::binary);req(bool(f),"output open");f.write(reinterpret_cast<const char*>(out.data()),out.size());req(bool(f),"output write");return s;}
};
int main(int argc,char**argv){try{if(argc!=5)return 2;U n=stoull(argv[2]),seed=stoull(argv[3]);req(n%6==4,"workload n must equal 4 mod6");Tables tab(argv[1]);State s(n,tab);auto t=Clock::now();for(U i=0;i<n;i++)s.one(i,0);for(U i=2;i<n;i+=3)s.one(i,1);for(U i=0;i+2<n;i+=3)s.three(i);for(U i=0;i+1<n;i++)s.two(i);cout<<"BUILD_PRE instructions "<<s.gate<<" seconds "<<sec(t)<<" logical_bytes "<<s.logical<<" max_bond "<<s.maxbond<<endl;
 t=Clock::now();s.amplitude(0,false);s.amplitude(1,false);cout<<"AMPLITUDE_PRE seconds "<<sec(t)<<endl;
 t=Clock::now();for(U i=2;i<n;i+=3)s.one(i,0);cout<<"BUILD_POST instructions "<<s.gate<<" H "<<s.H<<" T "<<s.T<<" CCX "<<s.CCX<<" CZ "<<s.CZ<<" seconds "<<sec(t)<<endl;
 t=Clock::now();s.amplitude(0,true);cout<<"AMPLITUDE_POST seconds "<<sec(t)<<endl;
 t=Clock::now();auto r=s.right();cout<<"NORM exact 1 seconds "<<sec(t)<<endl;
 t=Clock::now();U cuts=s.cuts(r);req(cuts==n-1,"disconnected cut");cout<<"CUTS entangled "<<cuts<<" seconds "<<sec(t)<<endl;
 t=Clock::now();auto z=s.measure(r,seed,argv[4]);req(z.nonuniform==n/3,"interference count");cout<<"SAMPLE bits "<<n<<" nonuniform "<<z.nonuniform<<" random_bits "<<z.bits<<" ones "<<z.ones<<" seconds "<<sec(t)<<" first_site "<<z.firstsite<<" first_w0a "<<z.first.a<<" first_w0b "<<z.first.b<<" first_w1a "<<z.first.c<<" first_w1b "<<z.first.d<<endl;
 ofstream statefile(string(argv[4])+".state_ids",ios::binary);req(bool(statefile),"state ID output");statefile.write(reinterpret_cast<const char*>(s.id.data()),s.id.size());req(bool(statefile),"state ID write");auto old=s.id;U oldg=s.gate;bool refused=false;try{s.two(0);}catch(const runtime_error&){refused=true;}req(refused&&old==s.id&&oldg==s.gate,"atomic refusal");old.clear();old.shrink_to_fit();U rss=0;
#ifdef __unix__
 struct rusage ru{};getrusage(RUSAGE_SELF,&ru);rss=U(ru.ru_maxrss)*1024;
#endif
 cout<<"FINAL passed 1 wires "<<n<<" gate_total "<<s.gate<<" nonclifford "<<s.T+s.CCX<<" tensor_templates "<<tab.ts.size()<<" env_templates "<<tab.es.size()<<" amp_vector_templates "<<tab.vs.size()<<" gate_transitions "<<tab.G.size()<<" amplitude_visits "<<s.amplitude_visits<<" right_visits "<<s.right_visits<<" left_visits "<<s.left_visits<<" cut_visits "<<s.cut_visits<<" measurement_visits "<<s.measurement_visits<<" site_id_bytes "<<s.id.size()<<" right_id_bytes "<<r.size()<<" measurement_bytes "<<n<<" logical_uninterned_bytes "<<s.logical<<" peak_rss_bytes "<<rss<<" atomic_refusal 1\n";return 0;}catch(exception&e){cerr<<"REFUSED "<<e.what()<<"\n";return 2;}}
