// Discover write-only prefixes starting from certified zero windows.
// No transformation is asserted until independent formula proof at first read.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
struct Prefix{I start=NONE;vector<I> writes;};
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE ZERO_IDLE CRITICAL_RANGES");Source s(argv[1]);ifstream l(argv[2]),u(argv[3]);require(bool(l)&&bool(u),"inputs");vector<vector<pair<I,I>>> zero(s.nq);int q;I a,b;
 while(l>>q>>a>>b){require(q>=0&&q<s.nq&&a<b&&b<=s.ops,"zero range");zero[q].emplace_back(a,b);}require(l.eof(),"zero parse");
 vector<pair<I,I>> crit;while(u>>a>>b){require(a<b&&b<=s.ops,"critical range");crit.emplace_back(a,b);}require(u.eof(),"critical parse");
 auto covers=[&](I a,I b){auto it=lower_bound(crit.begin(),crit.end(),a,[](auto x,I a){return x.second<=a;});return it!=crit.end()&&it->first<b;};
 vector<size_t>zi(s.nq,0);vector<Prefix> p(s.nq);W found=0;
 for(I i=0;i<s.ops;i++){auto e=s.next(i);
   for(int j=0;j<e.k;j++){int q=e.q[j];auto&z=zero[q];auto&k=zi[q];while(k<z.size()&&z[k].second<i)++k;
     bool at_zero_end=k<z.size()&&z[k].second==i;
     bool write=(e.base==17||e.base==33||e.base==49)&&j==e.k-1;
     auto&r=p[q];
     if(r.start!=NONE&&!write){
       if(!e.depth&&covers(r.start,i)){cout<<q<<'\t'<<r.start<<'\t'<<i<<'\t'<<r.writes.size();for(I x:r.writes)cout<<'\t'<<x;cout<<'\n';found++;}
       r.start=NONE;r.writes.clear();
     }
     if(write){
       if(r.start==NONE&&at_zero_end&&!e.depth){r.start=i;r.writes.clear();}
       if(r.start!=NONE)r.writes.push_back(i);
     }
   }
 }s.finish();cerr<<"write_only_critical_prefixes="<<found<<"\n";
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
