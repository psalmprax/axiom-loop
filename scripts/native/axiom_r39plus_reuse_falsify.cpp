// Falsify prior 64-lane discovery proposals on fresh signed-compatible
// basis-path trajectories. One enabled mismatch is a counterexample.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <random>
int gf(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&4096)a^=4179;}return z;}
struct P{I pos;int op,a,b,t,k,u,v=-1;unsigned mismatch=0,enabled=0;};
int main(int argc,char**argv){try{
 require(argc==4||argc==5,"source proposals runs [valid]");bool valid=argc==5;ifstream f(argv[2]);vector<P> ps;P z{};while(f>>z.pos>>z.op>>z.a>>z.b>>z.t>>z.k>>z.u){z.v=-1;if(z.k==2)f>>z.v;ps.push_back(z);}require(!ps.empty(),"empty proposals");sort(ps.begin(),ps.end(),[](auto&a,auto&b){return a.pos<b.pos;});int runs=stoi(argv[3]);W all=~W(0);
 for(int r=0;r<runs;r++){Source s(argv[1]);mt19937_64 rng(394601+r);vector<W>v(s.nq),bits(s.nb),guard{all};W off=104;vector<vector<int>>syndrome;for(int z=0;z<(int)u32(s.p+28);z++){
  W len=u64(s.p+off+8);const char*p=s.p+off+16;I sl=u32(p),nv=u32(p+4);vector<int>qreg;for(I j=0;j<nv;j++){I w=u32(p+8+sl+4*j);if(w>>31){qreg.push_back(w&0x7fffffffu);if(!valid)v.at(w&0x7fffffffu)=rng();}else bits.at(w)=rng();}if(!qreg.empty())syndrome.push_back(qreg);off+=16+len;}
  if(valid){require(syndrome.size()==70,"syndrome layout");vector<int>points(4095);points[0]=1;for(int j=1;j<4095;j++)points[j]=gf(points[j-1],2);auto check=points;sort(check.begin(),check.end());require(adjacent_find(check.begin(),check.end())==check.end(),"primitive");for(int l=0;l<64;l++){
   vector<int>ss(70);vector<int>js(4095);for(int j=0;j<4095;j++)js[j]=j;int w=1+rng()%35;
   for(int j=0;j<w;j++){int k=j+rng()%(4095-j);swap(js[j],js[k]);int x=points[js[j]],e=1+rng()%4095,t=e;for(int i=0;i<70;i++){t=gf(t,x);ss[i]^=t;}}
   for(int i=0;i<70;i++)for(int j=0;j<12;j++)if(ss[i]>>j&1)v[syndrome[i][j]]|=W(1)<<l;
  }} size_t k=0;
  for(I i=0;i<s.ops;i++){W bo=s.ofs[8],co=s.ofs[9];auto e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,c=e.op&128?u32(s.sec[9]+co):-1;W g=guard.back();if(c>=0)g&=bits[c];if(e.op==129){guard.push_back(g);continue;}if(e.op==1){guard.pop_back();continue;}
   auto a=e.q[0],b=e.q[1],t=e.q[2];W x=v[a],y=v[b],zz=v[t];
   if(k<ps.size()&&i==ps[k].pos){auto &p=ps[k++];require(e.op==p.op&&a==p.a&&b==p.b&&t==p.t,"proposal mismatch");W ref=v[p.u]^(p.v<0?0:v[p.v]);p.mismatch+=__builtin_popcountll((x&y^ref)&g);p.enabled+=__builtin_popcountll(g);}
   switch(e.base){case 17:v[a]^=g;break;case 33:v[b]^=g&x;break;case 49:v[t]^=g&x&y;break;case 34:{W d=(x^y)&g;v[a]^=d;v[b]^=d;break;}case 50:{W d=(y^zz)&g&x;v[b]^=d;v[t]^=d;break;}case 80:v[a]&=~g;bits[cl]=(bits[cl]&~g)|(rng()&g);break;case 64:bits[cl]&=~g;break;case 65:bits[cl]|=g;break;case 66:bits[cl]^=g;break;case 0:case 16:case 32:case 48:break;default:throw runtime_error("opcode");}
  }s.finish();require(k==ps.size(),"missing proposals");cerr<<"run "<<r+1<<" done\n";
 }
 for(auto&p:ps)cout<<p.pos<<" "<<p.enabled<<" "<<p.mismatch<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
