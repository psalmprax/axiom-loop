// Fast 64-lane discovery only, never a proof. Search another current wire or
// XOR pair whose value equals the nonlinear product, under the same guard.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <random>
struct H{
 array<W,4096>key{};array<int,4096>id{};array<I,4096>stamp{};I epoch=1;
 void reset(){++epoch;}
 static W mix(W x){x^=x>>30;x*=0xbf58476d1ce4e5b9ull;x^=x>>27;x*=0x94d049bb133111ebull;return x^(x>>31);}
 void add(W k,int i){unsigned h=mix(k)&4095;while(stamp[h]==epoch&&key[h]!=k)h=(h+1)&4095;if(stamp[h]!=epoch){stamp[h]=epoch;key[h]=k;id[h]=i;}}
 int get(W k){unsigned h=mix(k)&4095;while(stamp[h]==epoch){if(key[h]==k)return id[h];h=(h+1)&4095;}return -1;}
};
int main(int argc,char**argv){try{
 require(argc==3,"SOURCE OUT");Source s(argv[1]);mt19937_64 rng(4501);W all=~W(0);
 vector<W>v(s.nq),bits(s.nb),guard{all};W off=104;for(int z=0;z<(int)u32(s.p+28);z++){
  W len=u64(s.p+off+8);const char*p=s.p+off+16;I sl=u32(p),nv=u32(p+4);
  for(I j=0;j<nv;j++){I w=u32(p+8+sl+4*j);if(w>>31)v.at(w&0x7fffffffu)=rng();}off+=16+len;
 }for(auto&b:bits)b=rng();
 H h;ofstream out(argv[2]);W scans=0,one=0,two=0;array<W,128>types{};
 for(I i=0;i<s.ops;i++){W bo=s.ofs[8],co=s.ofs[9];auto e=s.next(i);int cl=e.base&64?u32(s.sec[8]+bo):-1,c=e.op&128?u32(s.sec[9]+co):-1;W g=guard.back();if(c>=0)g&=bits[c];
  if(e.op==129){guard.push_back(g);continue;}if(e.op==1){guard.pop_back();continue;}
  auto a=e.q[0],b=e.q[1],t=e.q[2];W x=v[a],y=v[b],z=v[t];
  if(e.base==49||e.base==48){
   types[e.base]++;if(__builtin_popcountll(g)>=32){++scans;
    W p=(x&y)&g;int exclude=e.base==49?t:-1;
    if(p&&p!=(x&g)&&p!=(y&g)&&p!=g){
     h.reset();for(int j=0;j<s.nq;j++)if(j!=exclude)h.add(v[j]&g,j);
     int w=h.get(p);
     if(w>=0){out<<i<<" "<<e.op<<" "<<a<<" "<<b<<" "<<t<<" 1 "<<w<<"\n";one++;}
     else for(int j=0;j<s.nq;j++)if(j!=exclude){int k=h.get(p^(v[j]&g));if(k>=0&&k!=j){out<<i<<" "<<e.op<<" "<<a<<" "<<b<<" "<<t<<" 2 "<<j<<" "<<k<<"\n";two++;break;}}
    }
   }
  }
  switch(e.base){
   case 17:v[a]^=g;break;case 33:v[b]^=g&x;break;case 49:v[t]^=g&x&y;break;
   case 34:{W d=(x^y)&g;v[a]^=d;v[b]^=d;break;}
   case 50:{W d=(y^z)&g&x;v[b]^=d;v[t]^=d;break;}
   case 80:v[a]&=~g;bits[cl]=(bits[cl]&~g)|(rng()&g);break;
   case 64:bits[cl]&=~g;break;case 65:bits[cl]|=g;break;case 66:bits[cl]^=g;break;
   case 0:case 16:case 32:case 48:break;
   default:throw runtime_error("opcode");
  }
 }
 s.finish();cerr<<"screened "<<scans<<" single "<<one<<" pair "<<two<<" CCX "<<types[49]<<" CCZ "<<types[48]<<"\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}return 0;}
