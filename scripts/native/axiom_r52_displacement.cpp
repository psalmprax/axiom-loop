// R52: transport an omitted product's value change through affine gates;
// admit only constant displacement directions, no observed displaced phase,
// no displaced HMR or nonlinear dependency. Requires an independently exact
// duplicate-product certificate for the endpoints. No clean host required.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
#include <map>
struct D{I start,end;array<int,3>a,b;bitset<1024>v;int status=0;I stop=0;int why=0;};
using M=bitset<256>;
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE DUP_LOG OUTPUT");Source s(argv[1]);ifstream f(argv[2]);vector<D>d;string line;
 while(getline(f,line)){if(line.rfind("DUP ",0))continue;istringstream x(line.substr(4));D p;require(bool(x>>p.start>>p.end>>p.a[0]>>p.a[1]>>p.a[2]>>p.b[0]>>p.b[1]>>p.b[2]),"dup parse");require(p.start<p.end&&p.end<s.ops,"range");d.push_back(p);}
 require(d.size()&&d.size()<=256,"pair count");vector<vector<int>> edges(0);vector<pair<I,pair<int,bool>>> e;
 for(int j=0;j<(int)d.size();j++){e.push_back({d[j].start,{j,true}});e.push_back({d[j].end,{j,false}});}
 sort(e.begin(),e.end());vector<M> live(s.nq);size_t ei=0;W checked=0;ofstream out(argv[3]);
 auto flip=[&](int j,int q){d[j].v.flip(q);live[q].flip(j);};
 auto clear=[&](int j){for(int q=0;q<s.nq;q++)if(d[j].v[q])live[q].reset(j);};
 auto finish=[&](int j,int status,I i,int why){d[j].status=status;d[j].stop=i;d[j].why=why;clear(j);};
 for(I i=0;i<s.ops;i++){
  auto g=s.next(i);size_t ep=ei;while(ep<e.size()&&e[ep].first==i)ep++;
  // finish endpoints before they themselves change the baseline values.
  for(size_t p=ei;p<ep;p++)if(!e[p].second.second){int j=e[p].second.first;auto&x=d[j];
   require(g.op==49&&!g.depth&&g.q==x.b,"second endpoint");if(x.status!=1)continue;
   if(x.v[g.q[0]]||x.v[g.q[1]]){finish(j,2,i,49);continue;}
   clear(j);x.v.flip(g.q[2]);x.status=3;
   out<<x.start<<" "<<x.end<<" "<<x.b[0]<<" "<<x.b[1]<<" "<<x.v.count();
   for(int q=0;q<s.nq;q++)if(x.v[q])out<<" "<<q;out<<"\n";
  }
  M affected;
  switch(g.base){
   case 33:affected=live[g.q[0]];break;
   case 34:affected=live[g.q[0]]|live[g.q[1]];break;
   case 49:affected=live[g.q[0]]|live[g.q[1]];break;
   case 16:case 32:case 48:case 50:case 80:for(int k=0;k<g.k;k++)affected|=live[g.q[k]];break;
   default:break;
  }
  for(size_t j=affected._Find_first();j<affected.size();j=affected._Find_next(j)){
   checked++;auto&x=d[j];require(x.status==1,"active");
   if(g.base==33&&g.op==33&&!g.depth){flip(j,g.q[1]);}
   else if(g.base==34&&g.op==34&&!g.depth){if(x.v[g.q[0]]!=x.v[g.q[1]]){flip(j,g.q[0]);flip(j,g.q[1]);}}
   else finish(j,2,i,g.op);
  }
  for(size_t p=ei;p<ep;p++)if(e[p].second.second){int j=e[p].second.first;auto&x=d[j];require(g.op==49&&!g.depth&&g.q==x.a,"first endpoint");require(x.status==0,"start state");x.status=1;flip(j,g.q[2]);}
  ei=ep;
 }
 s.finish();require(ei==e.size(),"endpoints");map<int,int>reasons;int admit=0;
 for(auto&x:d){require(x.status==2||x.status==3,"unfinished");if(x.status==3)admit++;else reasons[x.why]++;cerr<<"pair "<<x.start<<" "<<x.end<<" "<<x.status<<" "<<x.stop<<" "<<x.why<<"\n";}
 cerr<<"pairs="<<d.size()<<" checks="<<checked<<" admitted="<<admit<<" reasons";for(auto[k,n]:reasons)cerr<<" "<<k<<":"<<n;cerr<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
