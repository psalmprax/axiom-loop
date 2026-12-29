// Maximal untouched, depth-zero insertion gaps in named actual lifetimes.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
struct Target{int id,q;I a,b,last=NONE,firstfree=NONE;W touches=0;};
int main(int argc,char**argv){try{
 require(argc==3,"SOURCE TARGETS");Source s(argv[1]);ifstream f(argv[2]);require(bool(f),"target file");vector<Target> targets;Target r;
 while(f>>r.id>>r.q>>r.a>>r.b){require(r.q>=0&&r.q<s.nq&&r.a<r.b&&r.b<=s.ops,"target bounds");targets.push_back(r);}
 require(f.eof(),"target parse");sort(targets.begin(),targets.end(),[](auto&a,auto&b){return a.a<b.a;});
 vector<int>active(s.nq,-1);size_t start=0;I last_free=0;vector<int>opened;
 for(I i=0;i<s.ops;i++){
   auto e=s.next(i);
   while(start<targets.size()&&targets[start].a==i){auto&r=targets[start];require(active[r.q]==-1,"overlap targets");active[r.q]=start++;}
   if(!e.depth)last_free=i;
   // At this boundary depth is zero, set first available clear cut for all
   // open gaps that still have no such boundary. Only nine named targets.
   if(!e.depth)for(int j:opened)if(targets[j].firstfree==NONE&&targets[j].last<i)targets[j].firstfree=i;
   for(int k=0;k<e.k;k++){int j=active[e.q[k]];if(j<0)continue;auto&r=targets[j];
     require(r.a<=i&&i<r.b,"target touch range");
     if(r.last!=NONE&&r.firstfree!=NONE&&r.firstfree<last_free){
       require(r.last<r.firstfree&&last_free<=i,"gap boundaries");
       cout<<r.id<<'\t'<<r.q<<'\t'<<r.firstfree<<'\t'<<last_free<<'\t'<<r.last<<'\t'<<i<<'\n';
     }
     if(!r.touches)opened.push_back(j);r.touches++;r.last=i;r.firstfree=NONE;
     if(i==r.b-1){active[r.q]=-1;opened.erase(find(opened.begin(),opened.end(),j));}
   }
 }
 s.finish();require(start==targets.size(),"unvisited target");for(auto&r:targets)require(r.touches&&r.last==r.b-1,"target endpoint");
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
