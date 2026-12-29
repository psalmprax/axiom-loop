// Independent full source/candidate event replay for certified affine gap inserts.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <set>
struct Gap{int id,q;I a,b;vector<int> clear,restore;};
int main(int argc,char**argv){try{
 require(argc==4,"SOURCE CANDIDATE PLAN");Source a(argv[1]),b(argv[2]);require(a.nq==b.nq&&a.nb==b.nb,"wire interface");ifstream in(argv[3]);require(bool(in),"plan");vector<Gap>g;Gap z;
 while(in>>z.id>>z.q>>z.a>>z.b){
   require(z.q>=0&&z.q<a.nq&&z.a<z.b&&z.b<=a.ops&&(g.empty()||g.back().b<=z.a),"gap framing");
   for(auto*list:{&z.clear,&z.restore}){int n;require(bool(in>>n)&&n>=0&&n<=a.nq,"support size");list->clear();set<int>seen;for(int j=0;j<n;j++){int w;require(bool(in>>w)&&w>=0&&w<=a.nq&&w!=z.q&&seen.insert(w).second,"support operand");list->push_back(w);}}
   g.push_back(z);
 }
 require(in.eof(),"plan parse");W ar=104,br=104;require(u32(a.p+28)==u32(b.p+28),"register count");for(int k=0;k<(int)u32(a.p+28);k++){ar+=16+u64(a.p+ar+8);br+=16+u64(b.p+br+8);}
 require(ar==br&&!memcmp(a.p+104,b.p+104,ar-104),"register data");require(!memcmp(a.p,b.p,32)&&!memcmp(a.p+40,b.p+40,8)&&!memcmp(a.p+64,b.p+64,40),"immutable header");
 for(int k=8;k<=11;k++)require(a.len[k]==b.len[k]&&!memcmp(a.sec[k],b.sec[k],a.len[k]),"immutable nonquantum column");
 size_t n=0;I j=0;W added=0,checked=0;bool open=false;
 auto inserted=[&](const Gap&g,const vector<int>&xs){for(int w:xs){require(j<b.ops,"missing rematerialization gate");auto e=b.next(j++);
   require(!e.depth&&((w==a.nq&&e.op==17&&e.k==1&&e.q[0]==g.q)||(w!=a.nq&&e.op==33&&e.k==2&&e.q[0]==w&&e.q[1]==g.q)),"incorrect affine circuit gate");added++;}};
 auto boundary=[&](I i){if(open&&g[n].b==i){inserted(g[n],g[n].restore);open=false;n++;}if(n<g.size()&&g[n].a==i){require(!open,"overlap");inserted(g[n],g[n].clear);open=true;}};
 for(I i=0;i<a.ops;i++){
   boundary(i);auto e=a.next(i);require(j<b.ops,"truncated candidate");auto f=b.next(j++);
   require(e.op==f.op&&e.depth==f.depth&&e.k==f.k&&e.q==f.q,"retained source event mismatch");
   if(open)for(int k=0;k<e.k;k++)require(e.q[k]!=g[n].q,"source touches virtualized wire");checked++;
 }
 boundary(a.ops);require(!open&&n==g.size()&&j==b.ops,"terminal replay mismatch");a.finish();b.finish();
 require(checked==a.ops&&checked+added==b.ops,"event accounting");
 cout<<"{\"status\":\"PASS_FULL_RETAINED_EVENT_AND_GAP_CIRCUIT_REPLAY\",\"retained_events\":"<<checked<<",\"inserted_gates\":"<<added<<",\"gaps\":"<<g.size()<<",\"register_and_nonquantum_columns_unchanged\":true}\n";
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
