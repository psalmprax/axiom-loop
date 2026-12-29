// R38 streaming proposer: discover stable predicates over materialized operands.
#define main prior_entry
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <map>
struct Row {int q; I a,b; string type; bool valid=false; Event def{}; vector<I> uses; }; 
vector<int> writes(Event e){
 if(e.base==17||e.base==33||e.base==49||e.base==80)return {e.q[e.k-1]};
 if(e.base==34||e.base==50)return {e.q[e.k-2],e.q[e.k-1]};return {};
}
int main(int argc,char**argv){try{
 require(argc==3,"source ledger");Source s(argv[1]);ifstream l(argv[2]);require(bool(l),"ledger");vector<Row> rows;int q;I a,b;string type;
 while(l>>q>>a>>b>>type){require(q>=0&&q<s.nq&&a<b&&b<=s.ops,"ledger bounds");rows.push_back({q,a,b,type});}
 require(l.eof(),"ledger parse");sort(rows.begin(),rows.end(),[](auto&a,auto&b){return a.a<b.a;});
 vector<int>active(s.nq,-1);vector<int64_t>last(s.nq,-1); size_t j=0;
 for(I i=0;i<s.ops;i++){
   auto e=s.next(i);while(j<rows.size()&&rows[j].a==i){auto&r=rows[j];if(active[r.q]!=-1){cerr<<"overlap at "<<i<<" q="<<r.q<<" old="<<rows[active[r.q]].a<<","<<rows[active[r.q]].b<<","<<rows[active[r.q]].type<<"\n";throw runtime_error("overlap");}active[r.q]=j;
     r.def=e;r.valid=e.op==e.base&&!e.depth&&toggle(e.base)&&e.q[e.k-1]==r.q;j++;}
   for(int k=0;k<e.k;k++){int id=active[e.q[k]];if(id<0)continue;Row&r=rows[id];
      if(i==r.a){if(i==r.b-1)active[r.q]=-1;continue;}
      if(r.valid){for(int p=0;p<r.def.k-1;p++)if(last[r.def.q[p]]>=r.a)r.valid=false;
        bool close=i==r.b-1;
        if(close){if(r.type=="ZERO")r.valid&=e.op==e.base&&!e.depth&&key(e)==key(r.def);else if(r.type=="HMR")r.valid&=e.op==80&&!e.depth;else r.valid=false;}
        else{
          bool supported=(e.base==16||e.base==32||e.base==48||(toggle(e.base)&&k<e.k-1));
          r.valid&=supported&&(r.def.k-1+e.k-1<=3);
          if(toggle(e.base))for(int p=0;p<r.def.k-1;p++)if(e.q[e.k-1]==r.def.q[p])r.valid=false;
          if(r.valid)r.uses.push_back(i);
        }
      }
      if(i==r.b-1){active[r.q]=-1;if(r.valid&&(!r.uses.empty()||r.type=="HMR")){
        cout<<r.q<<'\t'<<r.a<<'\t'<<r.b<<'\t'<<r.type<<'\t'<<r.def.base;for(int z=0;z<r.def.k-1;z++)cout<<'\t'<<r.def.q[z];cout<<'\t'<<r.uses.size();for(I u:r.uses)cout<<'\t'<<u;cout<<'\n';
      }}
   }
   for(int w:writes(e))last[w]=i;
 }
 s.finish();require(j==rows.size(),"ledger rows unvisited");for(int a:active)require(a==-1||rows[a].type=="END","ledger endpoint not touched");
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
