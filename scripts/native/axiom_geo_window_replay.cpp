// Read literal operations of disjoint native chart windows for independent
// symbolic replay. No modifying the source or depending on detector states.
#define AXIOM_GEO_RESET_BOUNDARY
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE CHARTS OUT");Source s(argv[1]);ifstream f(argv[2]);ofstream o(argv[3]);vector<pair<I,I>>win;string line;
 while(getline(f,line)){istringstream x(line);I a,b;int c;require(bool(x>>a>>b>>c),"chart header");require(a<b&&b<=s.ops&&c>=1,"chart range");win.push_back({a,b});for(int j=0;j<c;j++)require(bool(getline(f,line)),"term");}
 sort(win.begin(),win.end());for(size_t i=1;i<win.size();i++)require(win[i].first>=win[i-1].second,"overlap");
 size_t k=0;int depth=-1;for(I i=0;i<s.ops;i++){auto e=s.next(i);if(k>=win.size())continue;auto[a,b]=win[k];if(i<a)continue;if(i==a){o<<"W "<<a<<" "<<b<<"\n";depth=e.depth;}
  require(e.op==e.base&&(e.base==17||e.base==33||e.base==34||e.base==49)&&e.depth==depth,"nonlinear boundary");
  o<<e.op;for(int j=0;j<e.k;j++)o<<" "<<e.q[j];o<<"\n";if(i+1==b)k++;}
 s.finish();require(k==win.size(),"incomplete");cerr<<"verified_windows="<<k<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
