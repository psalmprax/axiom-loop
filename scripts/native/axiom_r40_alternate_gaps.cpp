// Sweep all scratch lifetimes for untouched depth-zero gaps intersecting the
// uncovered critical coordinates of the nine-target cover.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
struct Life{int id,q;I a,b,last=NONE,free=NONE;};
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE LEDGER UNCOVERED");Source s(argv[1]);ifstream l(argv[2]),u(argv[3]);require(bool(l)&&bool(u),"inputs");vector<Life> rows;int q;I a,b;string type;
 while(l>>q>>a>>b>>type){require(q>=0&&q<s.nq&&a<b&&b<=s.ops,"ledger bounds");rows.push_back({(int)rows.size(),q,a,b});}require(l.eof(),"ledger parse");
 vector<pair<I,I>> missing;while(u>>a>>b){require(a<b&&b<=s.ops&&(missing.empty()||missing.back().second<=a),"missing range");missing.emplace_back(a,b);}require(u.eof(),"missing parse");
 sort(rows.begin(),rows.end(),[](auto&a,auto&b){return a.a<b.a;});vector<int>active(s.nq,-1),pending;vector<bool>flag(s.nq);size_t start=0;I last_free=0;
 for(I i=0;i<s.ops;i++){auto e=s.next(i);
   while(start<rows.size()&&rows[start].a==i){auto&r=rows[start];require(active[r.q]==-1,"overlap");active[r.q]=start++;}
   if(!e.depth){last_free=i;for(int q:pending){int id=active[q];if(id>=0){auto&r=rows[id];if(r.last!=NONE&&r.last<i&&r.free==NONE)r.free=i;}flag[q]=false;}pending.clear();}
   for(int j=0;j<e.k;j++){int q=e.q[j],id=active[q];if(id<0)continue;auto&r=rows[id];
     if(r.last!=NONE&&r.free!=NONE&&r.free<last_free){
       auto it=lower_bound(missing.begin(),missing.end(),r.free,[](auto x,I a){return x.second<=a;});
       if(it!=missing.end()&&it->first<last_free)cout<<r.id<<'\t'<<q<<'\t'<<r.free<<'\t'<<last_free<<'\t'<<r.last<<'\t'<<i<<'\n';
     }
     r.last=i;r.free=NONE;if(!flag[q]){pending.push_back(q);flag[q]=true;}
     if(i==r.b-1)active[q]=-1;
   }
 }
 s.finish();require(start==rows.size(),"unvisited starts");
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
