// R10 consuming inverse reassembly: exact truth-space chart discovery from
// the actual available input + inverse-norm bits, not extra scaffolding.
#define main r8_legacy_main
#include "axiom_geo_hyperplane_closure.cpp"
#undef main
struct Partial{Net net;int rank;U probes;bool complete;bool exact_stall;};
static Partial extend(const Q& q,const V& start,const V& target,const std::vector<std::pair<U,U>>& guides,U seed,U cap,bool prefer){
 V k=start;B b=basis(k);Net out;U probes=0;std::mt19937_64 rng(seed);
 while(!covers(b,target)){
  if(prefer){
   bool admit=false;
   for(auto [x,y]:guides){U z=x&y;if(q.red(z)||!b.red(z).first)continue;auto [r,a]=b.red(x);auto [s,c]=b.red(y);
    if(r||s)continue;out.gates.emplace_back(a,c);b.add(z,U(1)<<k.size());k.push_back(z);admit=true;break;}
   if(admit)continue;
  }
  int d=k.size();U max=(U(1)<<(d-1))-1;bool found=false;
  auto probe=[&](U lm){
   probes++;U x=lin(k,lm);B ext;
   for(int j=1;j<d;j++){U p=x&k[j];auto [r,m]=ext.red(q.red(p),U(1)<<j);
    if(r){ext.add(r,m);continue;}
    U y=x&lin(k,m);if(q.red(y))throw std::runtime_error("kernel");
    if(b.add(y,U(1)<<k.size())){k.push_back(y);out.gates.emplace_back(lm,m);found=true;}
   }return found;};
  U local=0;bool exact=max<=cap;
  if(exact){for(U m=1;m<=max&&!found;m++,local++)probe(m<<1);}
  else{
   for(int i=1;i<d&&!found;i++,local++)probe(U(1)<<i);
   for(int i=1;i<d&&!found;i++)for(int j=i+1;j<d&&!found;j++,local++)probe((U(1)<<i)|(U(1)<<j));
   for(int i=1;i<d&&!found;i++)for(int j=i+1;j<d&&!found;j++)for(int l=j+1;l<d&&!found;l++,local++)probe((U(1)<<i)|(U(1)<<j)|(U(1)<<l));
   while(local<cap&&!found){local++;probe((1+rng()%max)<<1);}
  }
  if(!found)return {out,b.rank,probes,false,exact};
 }
 for(U x:target)out.out.push_back(b.red(x).second);
 return {out,b.rank,probes,true,false};
}
int main(int argc,char**argv){try{
 if(argc!=5)throw std::runtime_error("data output cap prefer");
 std::ifstream in(argv[1]);int ns,no,ng;in>>ns>>no>>ng;
 V start(ns),target(no),space;for(auto& x:start)in>>x;for(auto& x:target)in>>x;space=start;
 std::vector<std::pair<U,U>> guides;Net incumbent;for(int i=0;i<ng;i++){U a,b;in>>a>>b;U x=lin(space,a),y=lin(space,b);space.push_back(x&y);guides.emplace_back(x,y);incumbent.gates.emplace_back(a,b);}
 B S=basis(space);if(S.rank!=int(space.size()))throw std::runtime_error("dependency");
 V constraints;for(int i=0;i<ns;i++)constraints.push_back(U(1)<<i);for(U x:target){auto [r,m]=S.red(x);if(r)throw std::runtime_error("wrong target");constraints.push_back(m);incumbent.out.push_back(m);}
 V dirs=nullspace(constraints,space.size());U cap=std::stoull(argv[3]);bool prefer=std::string(argv[4])=="1";Net best=incumbent;
 std::ofstream f(argv[2]);f<<"{\"source_rank\":"<<space.size()<<",\"initial_rank\":"<<ns<<",\"baseline_and\":"<<ng<<",\"hyperplanes\":"<<((U(1)<<dirs.size())-1)<<",\"cap\":"<<cap<<",\"attempts\":[";
 U total=0;int complete=0,stalls=0;
 for(U i=1;i<(U(1)<<dirs.size());i++){U h=lin(dirs,i);auto a=extend(Q(basis(hyperplane(space,h))),start,target,guides,98000+h,cap,prefer);total+=a.probes;
  if(i>1)f<<",";f<<"{\"h\":"<<h<<",\"rank\":"<<a.rank<<",\"probes\":"<<a.probes<<",\"complete\":"<<(a.complete?"true":"false")<<",\"exact_stall\":"<<(a.exact_stall?"true":"false");
  if(a.exact_stall)stalls++;
  if(a.complete){
   complete++;V v=start;for(auto [l,r]:a.net.gates)v.push_back(lin(v,l)&lin(v,r));
   for(int j=0;j<no;j++)if(lin(v,a.net.out[j])!=target[j])throw std::runtime_error("bad");
   f<<",\"network\":";emit(f,a.net);
   if(a.net.gates.size()<best.gates.size()){best=a.net;std::cerr<<"found "<<best.gates.size()<<" h "<<h<<"\n";}
  }f<<"}";f.flush();
 }
 f<<"],\"total_probes\":"<<total<<",\"complete\":"<<complete<<",\"exact_stalls\":"<<stalls<<",\"final_and\":"<<best.gates.size()<<",\"final\":";emit(f,best);f<<"}\n";
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
