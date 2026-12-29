// Extract complete signed permutations of bounded-width native windows.
// All operations and enclosing classical scope are preserved. No measured
// or explicitly conditioned operation is admitted inside a window.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <map>
#include <set>
struct Window{I start;vector<Event>ops;vector<int>ws;int cost=0;};
bool allowed(Event e){return e.op==e.base&&(e.base==0||unitary(e.base));}
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE OUTPUT WIDTH");int cap=stoi(argv[3]);require(cap>=3&&cap<=5,"width");
 Source s(argv[1]);ofstream o(argv[2]);vector<Window>w;W starts=0,eligible=0,span=0,total=0;
 auto finish=[&](Window&x,I stop){if(x.cost<2)return;eligible++;span+=stop-x.start;total+=x.cost;
  sort(x.ws.begin(),x.ws.end());int n=x.ws.size();vector<int>perm(1<<n);W phase=0;
  for(unsigned i=0;i<perm.size();i++){unsigned state=i;bool sign=false;
   for(auto e:x.ops){if(e.base==0){sign=!sign;continue;}array<int,3>q{};for(int j=0;j<e.k;j++)q[j]=lower_bound(x.ws.begin(),x.ws.end(),e.q[j])-x.ws.begin();auto t=apply(e.base,q,e.k,state,sign);state=t.first;sign=t.second;}
   perm[i]=state;if(sign)phase|=W(1)<<i;
  }
  o<<x.start<<" "<<stop<<" "<<x.cost<<" "<<n;for(int q:x.ws)o<<" "<<q;o<<" "<<phase;for(int p:perm)o<<" "<<p;o<<"\n";
 };
 for(I i=0;i<s.ops;i++){
  auto e=s.next(i);bool ok=allowed(e);
  for(size_t j=0;j<w.size();){
   auto&x=w[j];auto ws=x.ws;for(int k=0;k<e.k;k++)if(find(ws.begin(),ws.end(),e.q[k])==ws.end())ws.push_back(e.q[k]);
   if(!ok||int(ws.size())>cap||x.ops.size()>=256){finish(x,i);w[j]=move(w.back());w.pop_back();}
   else{x.ws=move(ws);x.ops.push_back(e);x.cost+=e.base==48||e.base==49||e.base==50;j++;}
  }
  if(ok&&(e.base==48||e.base==49||e.base==50)){starts++;Window x;x.start=i;x.ops={e};x.cost=1;x.ws.assign(e.q.begin(),e.q.begin()+e.k);w.push_back(move(x));}
 }
 for(auto&x:w)finish(x,s.ops);s.finish();cerr<<"starts="<<starts<<" eligible="<<eligible<<" sum_nonindependent_window_cost="<<total<<" span="<<span<<" width="<<cap<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
