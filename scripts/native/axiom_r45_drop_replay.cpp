#include <map>
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE CANDIDATE PLAN");Source a(argv[1]),b(argv[2]);ifstream in(argv[3]);map<I,array<int,3>>ds;I i;string type;int op,x,y,z;
 while(in>>i>>type>>op>>x>>y>>z){require(type=="DROP"&&op==49&&ds.emplace(i,array<int,3>{x,y,z}).second,"plan");}
 require(in.eof()&&a.nq==b.nq&&a.nb==b.nb,"plan/interface");
 W ar=104,br=104;for(int k=0;k<(int)u32(a.p+28);k++){ar+=16+u64(a.p+ar+8);br+=16+u64(b.p+br+8);}
 require(ar==br&&!memcmp(a.p+104,b.p+104,ar-104),"register");
 require(!memcmp(a.p,b.p,32)&&!memcmp(a.p+48,b.p+48,56),"header");
 for(int k=5;k<=11;k++)require(a.len[k]==b.len[k]&&!memcmp(a.sec[k],b.sec[k],a.len[k]),"unchanged column");
 I j=0;W n=0;for(I i=0;i<a.ops;i++){auto e=a.next(i);auto it=ds.find(i);
  if(it!=ds.end()){require(e.op==49&&e.q==it->second,"deletion mismatch");n++;continue;}
  auto f=b.next(j++);require(e.op==f.op&&e.q==f.q&&e.k==f.k&&e.depth==f.depth,"retained mismatch");
 }a.finish();b.finish();require(n==ds.size()&&j==b.ops,"accounting");cout<<"verified retained "<<j<<" deleted "<<n<<"\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}return 0;}
