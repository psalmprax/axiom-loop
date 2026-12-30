// R10: complete all rank-one truth atoms on actual (a,b,invnorm) domain.
// Search every one-new-quotient support extension of the incumbent,
// including all codimension-two quotient subspaces, for <=11 products.
#define main r8_legacy_main
#include "axiom_geo_hyperplane_closure.cpp"
#undef main
#include <unordered_map>
struct Atom{U a,b,z,r;};
static U pack(const V& vals,U m){return lin(vals,m);}
int main(int argc,char**argv){try{
 if(argc!=3)throw std::runtime_error("data output");
 std::ifstream in(argv[1]);int ns,no,ng;in>>ns>>no>>ng;
 V start(ns),target(no),space;for(auto& x:start)in>>x;for(auto& x:target)in>>x;space=start;
 B S=basis(start);V base;for(int i=0;i<ng;i++){U a,b;in>>a>>b;U z=lin(space,a)&lin(space,b);space.push_back(z);base.push_back(S.red(z).first);}
 B Bbase=basis(base);V T;for(U x:target)T.push_back(S.red(x).first);B Bt=basis(T);
 if(Bbase.rank!=ng||Bt.rank!=no)throw std::runtime_error("unexpected rank");
 V mvals;for(U m=1;m<(1ULL<<(ns-1));m++)mvals.push_back(lin(start,m<<1));
 std::unordered_map<U,Atom> atom;for(size_t i=0;i<mvals.size();i++)for(size_t j=i+1;j<mvals.size();j++){
 U z=mvals[i]&mvals[j],r=S.red(z).first;if(r)atom.emplace(r,Atom{(i+1)<<1,(j+1)<<1,z,r});}
 std::map<U,std::vector<Atom>> groups;for(auto&[r,a]:atom)groups[Bbase.red(r).first].push_back(a);
 auto inside=groups[0];U checks=0,eligible=0,feasible=0;Net best;bool found=false;U foundq=0,fh1=0,fh2=0;
 std::map<int,int> sizes;for(auto& [q,v]:groups)sizes[v.size()]++;
 // Exact target membership in <=11-dimensional support. Coordinate
 // representation uses a canonical basis of the currently enlarged span.
 for(auto& [q,ext]:groups){if(!q||ext.size()<2)continue;eligible++;
  std::vector<Atom> items=inside;items.insert(items.end(),ext.begin(),ext.end());V rows;for(auto a:items)rows.push_back(a.r);
  B full=basis(rows);if(full.rank!=ng+1)throw std::runtime_error("bad enlarged rank");
  V fb;for(U r:rows)if(basis(fb).red(r).first)fb.push_back(r);B coord=basis(fb);
  V qv;B qb;for(U r:rows){U z=Bt.red(r).first;if(qb.add(z,U(1)<<qv.size()))qv.push_back(z);}qb=basis(qv);int dim=qv.size();
  V rm,qm,tm;for(U r:rows){rm.push_back(coord.red(r).second);qm.push_back(qb.red(Bt.red(r).first).second);}for(U t:T)tm.push_back(coord.red(t).second);
  // All unordered 2D annihilator spaces (h1 < h2 < h1 xor h2).
  for(U h1=1;h1<(1ULL<<dim);h1++)for(U h2=h1+1;h2<(1ULL<<dim);h2++)if((h1^h2)>h2){
   checks++;B good;std::vector<int> chosen;
   for(size_t j=0;j<items.size();j++)if(!(pc(qm[j]&h1)&1)&&!(pc(qm[j]&h2)&1)){
    if(good.add(rm[j],U(1)<<chosen.size()))chosen.push_back(j);}
   if(good.rank>ng-1)throw std::runtime_error("codimension error");
   if(!covers(good,tm))continue;feasible++;Net z;
   V actual=start;for(int j:chosen){auto a=items[j];z.gates.emplace_back(a.a,a.b);actual.push_back(a.z);}
   B A=basis(actual);for(U x:target){auto [r,m]=A.red(x);if(r)throw std::runtime_error("bad certificate");z.out.push_back(m);}
   if(!found||z.gates.size()<best.gates.size()){best=z;found=true;foundq=q;fh1=h1;fh2=h2;std::cerr<<"found "<<best.gates.size()<<" group "<<q<<" checks "<<checks<<"\n";}
  }
  if(eligible%500==0)std::cerr<<"groups "<<eligible<<" checks "<<checks<<"\n";
 }
 std::ofstream f(argv[2]);f<<"{\"atoms\":"<<atom.size()<<",\"incumbent_rank\":"<<ng<<",\"target_rank\":"<<no<<",\"inside\":"<<inside.size()<<",\"quotient_groups\":"<<groups.size()<<",\"nontrivial_extensions\":"<<eligible<<",\"codimension_two_tests\":"<<checks<<",\"feasible\":"<<feasible<<",\"found\":"<<(found?"true":"false");
 if(found){f<<",\"count\":"<<best.gates.size()<<",\"group\":"<<foundq<<",\"hyperplanes\":["<<fh1<<","<<fh2<<"],\"network\":";emit(f,best);}f<<"}\n";
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
