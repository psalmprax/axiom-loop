#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
constexpr int W=15;constexpr int CONST=960-1;struct B{array<I,W> x{};bool operator==(const B&o)const{return x==o.x;}bool operator<(const B&o)const{return x<o.x;}B&operator^=(const B&o){for(int i=0;i<W;i++)x[i]^=o.x[i];return *this;}bool any()const{for(I y:x)if(y)return 1;return 0;}int hi()const{for(int j=W-1;j>=0;j--)if(x[j])return 64*j+63-__builtin_clzll(x[j]);return -1;}bool get(int j)const{return x[j/64]>>(j%64)&1;}void flip(int j){x[j/64]^=I(1)<<(j%64);}int wt()const{int n=0;for(auto y:x)n+=__builtin_popcountll(y);return n;}};
struct Hash{size_t operator()(const B&b)const{I h=0;for(auto y:b.x)h=(h^(y+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2)));return h;}};
bool dot(const B&a,const B&b){I t=0;for(int i=0;i<W;i++)t^=a.x[i]&b.x[i];return __builtin_parityll(t);}
using Pair=pair<B,B>;struct T{B a,b,v;I pos;U cond;bool valid=true,movable=true;};
void show(ostream&o,const B&b){o<<b.wt();for(int i=0;i<W*64;i++)if(b.get(i))o<<" "<<i;}
vector<Pair> compress(const vector<Pair>&v){map<int,Pair,greater<int>> left;for(auto [b,c]:v){while(b.any()){int i=b.hi();auto it=left.find(i);if(it==left.end()){left[i]={b,c};break;}b^=it->second.first;/* rewrite original b as residual + prior basis, accumulate c */it->second.second^=c;}} // BUG? transformation: term b*c = residual*c + pivot*c, yes output pivot c toggled
 map<int,Pair,greater<int>> right;for(auto [i,p]:left){auto [b,c]=p;while(c.any()){int j=c.hi();auto it=right.find(j);if(it==right.end()){right[j]={c,b};break;}c^=it->second.first;it->second.second^=b;}}vector<Pair>res;for(auto [j,p]:right)if(p.second.any())res.emplace_back(p.second,p.first);return res;}
struct IS{B v,c1,c2;};
vector<IS> intersect(const vector<B>&a,const vector<B>&b){map<int,Pair,greater<int>> basis;vector<IS> out;int n=a.size();assert(n+b.size()<960);for(int i=0;i<n+int(b.size());i++){B x=i<n?a[i]:b[i-n],tag;tag.flip(i);while(x.any()){int j=x.hi();auto it=basis.find(j);if(it==basis.end()){basis[j]={x,tag};break;}x^=it->second.first;tag^=it->second.second;}if(!x.any()){IS z;for(int j=0;j<n;j++)if(tag.get(j)){z.c1.flip(j);z.v^=a[j];}for(int j=0;j<int(b.size());j++)if(tag.get(n+j))z.c2.flip(j);assert(z.v.any()&&z.c1.any()&&z.c2.any());out.push_back(z);}}return out;}
IS combine(IS a,const IS&b){a.v^=b.v;a.c1^=b.c1;a.c2^=b.c2;return a;}
vector<B> axis(const vector<Pair>&a,bool second){vector<B>z;for(auto&p:a)z.push_back(second?p.second:p.first);return z;}
bool common_drop(const vector<Pair>&a,const vector<Pair>&b,B&u,B&v,I &rowhits,I &colhits,I &checks){auto U=intersect(axis(a,false),axis(b,false));if(U.empty())return false;rowhits++;auto V=intersect(axis(a,true),axis(b,true));if(V.empty())return false;colhits++;vector<IS> us=U,vs=V;for(int i=0;i<int(U.size());i++)for(int j=i+1;j<int(U.size());j++)us.push_back(combine(U[i],U[j]));for(int i=0;i<int(V.size());i++)for(int j=i+1;j<int(V.size());j++)vs.push_back(combine(V[i],V[j]));for(auto&x:us)for(auto&y:vs){checks++;if(dot(x.c1,y.c1)&&dot(x.c2,y.c2)){u=x.v;v=y.v;auto a2=a,b2=b;a2.emplace_back(u,v);b2.emplace_back(u,v);assert(compress(a2).size()+1==a.size()&&compress(b2).size()+1==b.size());return true;}}return false;}
int main(int argc,char**argv){if(argc!=4)return 2;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq<CONST);I pos=104;for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<B> row(nq),col(nq);vector<I> rtag(nq),ctag(nq);I epoch=1;
 auto R=[&](int i)->B&{if(rtag[i]!=epoch){row[i]=B{};row[i].flip(i);rtag[i]=epoch;}return row[i];};auto C=[&](int i)->B&{if(ctag[i]!=epoch){col[i]=B{};col[i].flip(i);ctag[i]=epoch;}return col[i];};
 vector<T>terms;vector<B>phase;I start=0,steps=0,ccx=0,segments=0,pairs=0,groups=0,rankcases=0,crosspairs=0,rowhits=0,colhits=0,compat=0,wins=0,saved=0,maxterms=0,rejected=0,barriers=0;map<int,I> hist;ofstream out(argv[2]);int cap=atoi(argv[3]);
 auto flush=[&](){if(terms.empty())return;segments++;int n=terms.size();hist[n]++;maxterms=max(maxterms,I(n));pairs+=I(n)*(n-1)/2;
  map<pair<U,B>,vector<int>> gr;for(int j=0;j<n;j++){auto&t=terms[j];if(!t.valid||!t.movable)continue;gr[{t.cond,t.a}].push_back(j);if(!(t.a==t.b))gr[{t.cond,t.b}].push_back(j);}vector<bool>used(n);bool header=false;
  vector<pair<pair<U,B>,vector<int>>> gg(gr.begin(),gr.end());
  for(int i=0;i<int(gg.size());i++)for(int j=i+1;j<int(gg.size());j++){
   auto&[ak,ai]=gg[i];auto&[bk,bi]=gg[j];if(ak.first!=bk.first||ai.size()+bi.size()<3)continue;
   vector<Pair>A,Bs;vector<int>aa,bb;bool overlap=false;
   for(int k:ai)if(!used[k]){auto&t=terms[k];A.emplace_back(t.a==ak.second?t.b:t.a,t.v);aa.push_back(k);}for(int k:bi)if(!used[k]){if(find(aa.begin(),aa.end(),k)!=aa.end()){overlap=true;break;}auto&t=terms[k];Bs.emplace_back(t.a==bk.second?t.b:t.a,t.v);bb.push_back(k);}if(overlap||A.empty()||Bs.empty()||A.size()+Bs.size()<3)continue;
   crosspairs++;auto A2=compress(A),B2=compress(Bs);if(A2.empty()||B2.empty())continue;B u,v;if(!common_drop(A2,B2,u,v,rowhits,colhits,compat))continue;
   A2.emplace_back(u,v);B2.emplace_back(u,v);A2=compress(A2);B2=compress(B2);B ab=ak.second;ab^=bk.second;
   if(!header){out<<"SEG "<<start<<" "<<terms.back().pos+1<<" "<<n<<"\n";header=true;}wins++;saved+=A.size()+Bs.size()-A2.size()-B2.size()-1;
   out<<"CROSS "<<ak.first<<" "<<A.size()<<" "<<Bs.size()<<" "<<A2.size()<<" "<<B2.size()<<"\n";show(out,ak.second);out<<" ";show(out,bk.second);out<<" ";show(out,ab);out<<"\n";
   for(int k:aa){auto&t=terms[k];out<<t.pos<<" ";show(out,t.a==ak.second?t.b:t.a);out<<" ";show(out,t.v);out<<"\n";used[k]=true;}for(int k:bb){auto&t=terms[k];out<<t.pos<<" ";show(out,t.a==bk.second?t.b:t.a);out<<" ";show(out,t.v);out<<"\n";used[k]=true;}
   for(auto [b,vv]:A2){show(out,b);out<<" ";show(out,vv);out<<"\n";}for(auto [b,vv]:B2){show(out,b);out<<" ";show(out,vv);out<<"\n";}show(out,u);out<<" ";show(out,v);out<<"\n";
  }terms.clear();phase.clear();epoch++;};
 for(I t=0;t<len[1];t++){U op=sec[1][t],arity=(op%64)/16;U q[3]{};if(arity==1)q[0]=next(7);else if(arity==2){q[0]=next(5);q[1]=next(6);}else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;U base=op&127;
  if(base==49){ccx++;if(terms.empty()){start=t;epoch++;}if(terms.size()>=size_t(cap)||t-start>65536){flush();start=t;epoch++;}
   T z{R(q[0]),R(q[1]),C(q[2]),t,cond};for(auto&x:terms){if(dot(z.a,x.v)||dot(z.b,x.v)){z.valid=false;x.movable=false;rejected++;}if(dot(x.a,z.v)||dot(x.b,z.v))z.movable=false;}for(auto &h:phase)if(dot(h,z.v)){z.movable=false;break;}assert(!dot(z.a,z.v)&&!dot(z.b,z.v));terms.push_back(z);continue;}
  if(base==16||base==32||base==48){if(terms.empty())continue;for(int j=0;j<int(arity);j++){B h=R(q[j]);phase.push_back(h);for(auto&x:terms)if(dot(h,x.v))x.movable=false;}if(phase.size()>2048)flush();continue;}
  if(!cond&&(base==33||base==34||base==17||base==0||base==6)){if(terms.empty())continue;if(base==33){R(q[1])^=R(q[0]);C(q[0])^=C(q[1]);}else if(base==34){swap(R(q[0]),R(q[1]));swap(C(q[0]),C(q[1]));}else if(base==17)R(q[0]).flip(CONST);steps++;continue;}
  if(!terms.empty()){barriers++;flush();}
 }flush();for(int k=2;k<=9;k++)assert(ix[k]==len[k]);cout<<"instructions "<<len[1]<<" ccx "<<ccx<<" segments "<<segments<<" eligible_pairs "<<pairs<<" groups "<<groups<<" crosspairs "<<crosspairs<<" row_intersections "<<rowhits<<" column_intersections "<<colhits<<" compatible_checks "<<compat<<" wins "<<wins<<" saved "<<saved<<" separation_conflicts "<<rejected<<" barriers "<<barriers<<" linear_steps "<<steps<<" maxterms "<<maxterms<<" cap "<<cap<<"\n";for(auto [n,c]:hist)cout<<n<<" "<<c<<"\n";
}
