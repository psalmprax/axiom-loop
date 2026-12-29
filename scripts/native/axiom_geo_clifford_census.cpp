// Select physical triples from previously extracted real R39+ windows,
// then record actual local Clifford generator types and occurrence counts.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <map>
#include <set>
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE WINDOWS3 OUTPUT");Source s(argv[1]);ifstream f(argv[2]);set<array<int,3>> groups;string line;
 while(getline(f,line)){istringstream x(line);I a,b;int c,n;array<int,3>q;require(bool(x>>a>>b>>c>>n>>q[0]>>q[1]>>q[2])&&n==3,"window parse");sort(q.begin(),q.end());groups.insert(q);}
 vector<array<int,3>>g(groups.begin(),groups.end());vector<vector<pair<int,int>>> pw(s.nq);for(int j=0;j<int(g.size());j++)for(int k=0;k<3;k++)pw[g[j][k]].push_back({j,k});map<array<int,4>,W>counts;
 for(I i=0;i<s.ops;i++){auto e=s.next(i);if(e.base!=33&&e.base!=32&&e.base!=34)continue;
  for(auto [j,a]:pw[e.q[0]])for(auto [k,b]:pw[e.q[1]])if(j==k)counts[{j,e.base,a,b}]++;}
 s.finish();ofstream o(argv[3]);for(int j=0;j<int(g.size());j++)o<<"GROUP "<<j<<" "<<g[j][0]<<" "<<g[j][1]<<" "<<g[j][2]<<"\n";
 for(auto [k,v]:counts)o<<"OP "<<k[0]<<" "<<k[1]<<" "<<k[2]<<" "<<k[3]<<" "<<v<<"\n";
 cerr<<"groups="<<g.size()<<" distinct_generators="<<counts.size()<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
