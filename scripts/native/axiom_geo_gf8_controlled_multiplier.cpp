// Exact meet-in-the-middle search for the scalar-conditioned in-place
// multiplication family over GF(8). The zero-scalar action is unconstrained
// because x=0 whenever the inverse norm is zero in the admitted parent.
// Normalize scalar v=1 to identity: all predicates are parity(v xor 1).
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <unordered_map>
#include <vector>
#include <stdexcept>
using U=uint64_t;
static int pc(int x){return __builtin_popcount((unsigned)x);}
static int apply(int m,int x){int y=0;for(int i=0;i<3;i++)if(pc(((m>>(3*i))&7)&x)&1)y|=1<<i;return y;}
static int matrix_mul(int a,int b){int m=0;for(int j=0;j<3;j++){int y=apply(a,apply(b,1<<j));for(int i=0;i<3;i++)if(y>>i&1)m|=1<<(3*i+j);}return m;}
static int gf(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&8)a^=11;}return z;}
static int identity=1|(2<<3)|(4<<6);
struct Gen{int u,l,m,mask;};
struct Node{U parent;uint16_t gen;uint8_t depth;};
int main(int argc,char**argv){try{
 if(argc!=3)throw std::runtime_error("output depth");int limit=std::stoi(argv[2]);if(limit<1||limit>3)throw std::runtime_error("depth 1..3");
 std::vector<int> matrices;std::array<int,512> idx;idx.fill(-1);
 for(int m=0;m<512;m++){int seen=0;for(int x=0;x<8;x++)seen|=1<<apply(m,x);if(seen==255){idx[m]=matrices.size();matrices.push_back(m);}}
 if(matrices.size()!=168)throw std::runtime_error("GL size");
 std::vector<Gen> gs;for(int u=1;u<8;u++)for(int l=1;l<8;l++)if(!(pc(u&l)&1)){int m=identity;for(int i=0;i<3;i++)if(u>>i&1)m^=l<<(3*i);for(int a=1;a<8;a++)gs.push_back({u,l,m,a});}
 std::vector<std::array<uint8_t,168>> mult(gs.size());
 for(size_t g=0;g<gs.size();g++)for(int i=0;i<168;i++)mult[g][i]=idx[matrix_mul(gs[g].m,matrices[i])];
 auto step=[&](U x,int j){U y=x;for(int v=2;v<8;v++)if(pc(gs[j].mask&(v^1))&1){int s=8*(v-2);auto a=(x>>s)&255;y=(y&~(255ULL<<s))|(U(mult[j][a])<<s);}return y;};
 U start=0,target=0;for(int v=2;v<8;v++){start|=U(idx[identity])<<(8*(v-2));int m=0;for(int j=0;j<3;j++){int y=gf(v,1<<j);for(int i=0;i<3;i++)if(y>>i&1)m|=1<<(3*i+j);}target|=U(idx[m])<<(8*(v-2));}
 std::unordered_map<U,Node> left,right;left.reserve(1000000);right.reserve(1000000);
 std::vector<U> front{start};left.emplace(start,Node{start,0,0});std::vector<U> counts{1};
 for(int d=1;d<=limit;d++){std::vector<U> nxt;for(U s:front)for(int j=0;j<int(gs.size());j++){U t=step(s,j);if(left.emplace(t,Node{s,(uint16_t)j,(uint8_t)d}).second)nxt.push_back(t);}counts.push_back(nxt.size());front.swap(nxt);std::cerr<<"left "<<d<<" "<<front.size()<<"\n";}
 int best=2*limit+1;U meet=0;
 auto consider=[&](U x,int d){auto it=left.find(x);if(it!=left.end()&&d+it->second.depth<best){best=d+it->second.depth;meet=x;std::cerr<<"found "<<best<<"\n";}};
 right.emplace(target,Node{target,0,0});front={target};consider(target,0);std::vector<U> rc{1};
 for(int d=1;d<=limit;d++){std::vector<U> nxt;for(U s:front)for(int j=0;j<int(gs.size());j++){U t=step(s,j);if(right.emplace(t,Node{s,(uint16_t)j,(uint8_t)d}).second){nxt.push_back(t);consider(t,d);}}rc.push_back(nxt.size());front.swap(nxt);std::cerr<<"right "<<d<<" "<<front.size()<<"\n";}
 std::ofstream f(argv[1]);f<<"{\"generators\":"<<gs.size()<<",\"depth\":"<<limit<<",\"left_counts\":[";for(size_t i=0;i<counts.size();i++){if(i)f<<",";f<<counts[i];}f<<"],\"right_counts\":[";for(size_t i=0;i<rc.size();i++){if(i)f<<",";f<<rc[i];}f<<"],\"found\":"<<(best<=2*limit?"true":"false");
 if(best<=2*limit){std::vector<int> seq,a;U p=meet;while(p!=start){auto q=left.at(p);a.push_back(q.gen);p=q.parent;}std::reverse(a.begin(),a.end());seq=a;p=meet;while(p!=target){auto q=right.at(p);seq.push_back(q.gen);p=q.parent;}
  U v=start;for(int j:seq)v=step(v,j);if(v!=target)throw std::runtime_error("bad word");
  f<<",\"count\":"<<seq.size()<<",\"gates\":[";for(size_t i=0;i<seq.size();i++){if(i)f<<",";auto g=gs[seq[i]];f<<"["<<g.u<<","<<g.l<<","<<g.mask<<"]";}f<<"]";}
 f<<"}\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
