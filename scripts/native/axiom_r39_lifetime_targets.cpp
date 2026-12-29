// Actual lifetime touch census for the framed source. Output source ledger IDs.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
struct Life{int q;I a,b;string type;int id;W touch=0,writes=0,measure=0,guarded=0,maxgap=0;I previous=NONE,gapstart=0,gapend=0;int first=-1,last=-1;};
int main(int argc,char**argv){try{
 require(argc==3,"SOURCE LEDGER");Source s(argv[1]);ifstream l(argv[2]);require(bool(l),"ledger");vector<Life> rows;int q;I a,b;string type;
 while(l>>q>>a>>b>>type){require(q>=0&&q<s.nq&&a<b&&b<=s.ops,"ledger bounds");rows.push_back({q,a,b,type,(int)rows.size()});}require(l.eof(),"ledger parse");
 sort(rows.begin(),rows.end(),[](auto&a,auto&b){return a.a<b.a;});vector<int>active(s.nq,-1);size_t start=0;
 for(I i=0;i<s.ops;i++){auto e=s.next(i);while(start<rows.size()&&rows[start].a==i){auto&r=rows[start];require(active[r.q]==-1,"overlap");active[r.q]=start++;}
 for(int j=0;j<e.k;j++){int k=active[e.q[j]];if(k<0)continue;auto&r=rows[k];require(r.a<=i&&i<r.b,"inactive ledger");
   if(!r.touch)r.first=e.op;else if(i-r.previous-1>r.maxgap){r.maxgap=i-r.previous-1;r.gapstart=r.previous+1;r.gapend=i;}
   ++r.touch;r.previous=i;r.last=e.op;r.guarded+=bool(e.depth)||bool(e.op&128);
   if(e.base==80)r.measure++;
   if(((e.base==17||e.base==33||e.base==49||e.base==80)&&j==e.k-1)||((e.base==34||e.base==50)&&j>=e.k-2))r.writes++;
   if(i==r.b-1)active[r.q]=-1;
 }}s.finish();require(start==rows.size(),"unvisited starts");
 sort(rows.begin(),rows.end(),[](auto&a,auto&b){return a.id<b.id;});
 for(auto&r:rows){require(r.touch&&r.first>=0&&r.last>=0,"untouched ledger");if(r.b-r.previous-1>r.maxgap){r.maxgap=r.b-r.previous-1;r.gapstart=r.previous+1;r.gapend=r.b;}cout<<r.id<<'\t'<<r.q<<'\t'<<r.a<<'\t'<<r.b<<'\t'<<r.type<<'\t'<<r.touch<<'\t'<<r.writes<<'\t'<<r.measure<<'\t'<<r.guarded<<'\t'<<r.maxgap<<'\t'<<r.gapstart<<'\t'<<r.gapend<<'\t'<<r.first<<'\t'<<r.last<<'\n';}
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
