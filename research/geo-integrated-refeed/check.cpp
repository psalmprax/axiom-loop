#define main archived_main
#include "parser.cpp"
#undef main
#include <bitset>
struct E{int op,a,b,c;};
struct Plan{I lo,hi;int guard;vector<E>v;};
using Matrix=vector<bitset<1024>>;
Matrix ident(int n){Matrix t(n);for(int i=0;i<n;i++)t[i].set(i);return t;}
void apply(Matrix&t,E e,bool active){
 if(e.c>=0&&!active)return;
 int b=e.op&127;
 if(b==33)t[e.b]^=t[e.a];else if(b==34)swap(t[e.a],t[e.b]);else throw runtime_error("invalid linear");
}
int cost(E e){return (e.op&127)==34?3:1;}
int main(int argc,char**argv){try{
 require(argc==3,"source plan");Source s(argv[1]);ifstream f(argv[2]);require(bool(f),"plan");
 vector<Plan>p;string l;
 while(getline(f,l)){istringstream q(l);Plan a;int n;require(bool(q>>a.lo>>a.hi>>a.guard>>n),"fields");require(a.lo<a.hi&&a.hi<=s.ops&&n>=0&&I(n)<a.hi-a.lo&&a.guard>=0&&a.guard<s.nb,"range");
  if(!p.empty())require(p.back().hi<=a.lo,"overlap");
  for(int j=0;j<n;j++){string z;require(bool(q>>z),"gate");replace(z.begin(),z.end(),',',' ');istringstream r(z);E e;require(bool(r>>e.op>>e.a>>e.b>>e.c),"parse");require(e.op==33||e.op==34||e.op==161||e.op==162,"op");require(e.a>=0&&e.b>=0&&e.a<s.nq&&e.b<s.nq&&e.a!=e.b,"qubit");require(e.c==(e.op&128?a.guard:-1),"guard");a.v.push_back(e);}
  string extra;require(!(q>>extra),"extra");p.push_back(move(a));
 }
 size_t j=0;W saved=0,z0=0,z1=0,basis=0;
 for(I i=0;i<s.ops;){if(j<p.size()&&i==p[j].lo){auto& a=p[j];auto A=ident(s.nq),B=A,C=A,D=A;int c0=0,c1=0,n0=0,n1=0;int depth=-1;
   for(;i<a.hi;i++){auto e=s.next(i);require(e.base==33||e.base==34,"source non-linear");int q=e.op&128?u32(s.sec[9]+s.ofs[9]-4):-1;require(q==-1||q==a.guard,"source guard");if(depth<0)depth=e.depth;require(e.depth==depth,"source scope");E r{e.op,e.q[0],e.q[1],q};apply(A,r,false);apply(B,r,true);c1+=cost(r);if(q<0)c0+=cost(r);}
   for(auto r:a.v){apply(C,r,false);apply(D,r,true);n1+=cost(r);if(r.c<0)n0+=cost(r);}
   require(A==C&&B==D,"exact branch mismatch");require(n0<=c0&&n1<=c1,"branch cost increase");z0+=c0-n0;z1+=c1-n1;saved+=a.hi-a.lo-a.v.size();basis+=2*s.nq;++j;
  }else{s.next(i);++i;}}
 s.finish();require(j==p.size(),"unconsumed");
 cout<<"{\"verified\":true,\"windows\":"<<j<<",\"full_900_wire_basis_checks\":"<<basis<<",\"literal_saved\":"<<saved<<",\"branch0_CX_equiv_saved\":"<<z0<<",\"branch1_CX_equiv_saved\":"<<z1<<",\"phase_unchanged\":true,\"guard_invariant\":true}\n";
}catch(exception&e){cerr<<e.what();return 1;}}
