// Recover native commuting quadratic arithmetic chart across affine gates.
// Every control covector annihilates every nonlinear displacement direction;
// this is an exact certificate for the factored quadratic operator.
#define AXIOM_GEO_RESET_BOUNDARY
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
#include <deque>
#include <map>
#include <set>
using B=bitset<256>;
struct Basis{array<B,256> r{},m{};int rank=0;
 pair<B,B> reduce(B x,B y={})const{for(int j=255;j>=0;j--)if(x[j]&&r[j].any()){x^=r[j];y^=m[j];}return {x,y};}
 bool add(B x,B y={}){auto[v,w]=reduce(x,y);for(int k=255;k>=0;k--)if(v[k]){r[k]=v;m[k]=w;rank++;return true;}return false;}
};
struct R{I pos;Event e;};
struct N{B a,b,v;bool ac,bc;};
bool allowed(Event e){return e.op==e.base&&(e.base==17||e.base==33||e.base==34||e.base==49);}
int main(int argc,char**argv){try{
 require(argc==5,"SOURCE OUTPUT GROUP MAXSPAN");int group=stoi(argv[3]),maxspan=stoi(argv[4]);require(group>=0&&group<=200&&maxspan>=2,"bounds");
 Source s(argv[1]);ofstream o(argv[2]);deque<R>w;int nc=0;W windows=0,large=0,noncommute=0,eligible=0,too_many=0;map<int,W>counts;map<pair<int,int>,W>ranks;
 auto inspect=[&](){
  if(nc<6||nc>200)return;windows++;counts[nc]++;
  vector<int>ids;for(auto&r:w)for(int j=0;j<r.e.k;j++)ids.push_back(r.e.q[j]);sort(ids.begin(),ids.end());ids.erase(unique(ids.begin(),ids.end()),ids.end());int d=ids.size();if(d>256){large++;return;}
  auto ix=[&](int q){return int(lower_bound(ids.begin(),ids.end(),q)-ids.begin());};vector<B>L(d),Li(d);vector<bool>c(d);for(int i=0;i<d;i++){L[i].set(i);Li[i].set(i);}
  vector<N>ops;vector<B>A,V;Basis rows,dirs;
  auto push=[&](B row){B mask;mask.set(A.size());if(rows.add(row,mask))A.push_back(row);};
  for(auto&r:w){
   auto e=r.e;int a=ix(e.q[0]),b=e.k>1?ix(e.q[1]):-1,t=e.k>2?ix(e.q[2]):-1;
   if(e.base==17)c[a]=!c[a];
   else if(e.base==33){L[b]^=L[a];c[b]=bool(c[b])^bool(c[a]);Li[a]^=Li[b];}
   else if(e.base==34){swap(L[a],L[b]);swap(Li[a],Li[b]);bool h=c[a];c[a]=c[b];c[b]=h;}
   else{
    N z{L[a],L[b],Li[t],c[a],c[b]};push(z.a);push(z.b);B mask;mask.set(V.size());if(dirs.add(z.v,mask))V.push_back(z.v);ops.push_back(z);
   }
   if(A.size()>48||V.size()>24){too_many++;return;}
  }
  for(auto a:A)for(auto v:V)if((a&v).count()%2){noncommute++;return;}
  int na=A.size(),nv=V.size();ranks[{na,nv}]++;
  if(na!=2*nv||!(nv==3||nv==4||nv==6||nv==8||nv==12||nv==16||nv==24))return;
  eligible++;
  o<<w.front().pos<<" "<<w.back().pos+1<<" "<<nc<<" "<<d<<" "<<na<<" "<<nv;
  for(int q:ids)o<<" "<<q;
  for(auto a:A)o<<" "<<a;for(auto v:V)o<<" "<<v;o<<"\n";
  for(auto z:ops){auto[a,am]=rows.reduce(z.a);auto[b,bm]=rows.reduce(z.b);auto[v,vm]=dirs.reduce(z.v);require(a.none()&&b.none()&&v.none(),"unresolved tensor");o<<am.to_ullong()<<" "<<bm.to_ullong()<<" "<<vm.to_ullong()<<" "<<z.ac<<" "<<z.bc<<"\n";}
 };
 for(I i=0;i<s.ops;i++){
  auto e=s.next(i);if(!allowed(e)){if(group==0)inspect();w.clear();nc=0;continue;}
  if(w.empty()&&e.base!=49)continue;w.push_back({i,e});nc+=e.base==49;
  if(group==0){
   if(w.back().pos-w.front().pos>=I(maxspan)||nc>=200){inspect();w.clear();nc=0;}
  }else{
   while(!w.empty()&&w.back().pos-w.front().pos>=I(maxspan)){nc-=w.front().e.base==49;w.pop_front();while(!w.empty()&&w.front().e.base!=49)w.pop_front();}
   if(nc==group){inspect();nc--;w.pop_front();while(!w.empty()&&w.front().e.base!=49)w.pop_front();}
  }
 }
 if(group==0)inspect();s.finish();
 cerr<<"windows="<<windows<<" too_large="<<large<<" excessive_dimension="<<too_many<<" noncommuting="<<noncommute<<" eligible="<<eligible<<"\n";
 for(auto[k,v]:counts)cerr<<"cost "<<k<<" "<<v<<"\n";for(auto[k,v]:ranks)cerr<<"rank "<<k.first<<" "<<k.second<<" "<<v<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
