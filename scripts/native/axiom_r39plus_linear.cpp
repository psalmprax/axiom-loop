// R39+ exact contiguous CX run synthesis. All op=33, no explicit controls,
// no intervening measurement/guard boundaries. A fixed enclosing guard makes
// both original and synthesized maps identity on its inactive branch.
#define main historical_r37_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#define main historical_reaction_main
#define require depth_require
#include "axiom_ir_r4_reaction_depth.cpp"
#undef require
#undef main
#include <bitset>
#include <chrono>
using Bits=bitset<1024>;
using Mat=vector<Bits>;
using Gate=pair<I,I>;
using Gates=vector<Gate>;
struct Window{W start,end;Gates g;};
Mat identity(int n){Mat a(n);for(int i=0;i<n;i++)a[i].set(i);return a;}
void add(Mat&a,Gates&g,int s,int t){require(s!=t,"self CX");a[t]^=a[s];g.emplace_back(s,t);}
Mat trans(const Mat&a){int n=a.size();Mat b(n);for(int i=0;i<n;i++)for(int j=0;j<n;j++)if(a[i][j])b[j].set(i);return b;}
Mat eval(int n,const Gates&g){Mat a=identity(n);for(auto [s,t]:g){require(s<(I)n&&t<(I)n&&s!=t,"CX args");a[t]^=a[s];}return a;}
Mat permute_rev(const Mat&a){int n=a.size();Mat b(n);for(int i=0;i<n;i++)for(int j=0;j<n;j++)if(a[i][j])b[n-i-1].set(n-j-1);return b;}
void lower(Mat&a,Gates&g,int block){int n=a.size();
 for(int l=0;l<n;l+=block){int e=min(n,l+block);vector<int>seen(1<<(e-l),-1);
  for(int i=l;i<n;i++){int p=0;for(int j=l;j<e;j++)if(a[i][j])p|=1<<(j-l);if(!p)continue;
   if(seen[p]>=0)add(a,g,seen[p],i);else seen[p]=i;
  }
  for(int i=l;i<e;i++){
   if(!a[i][i]){int j=i+1;while(j<n&&!a[j][i])++j;require(j<n,"singular");add(a,g,j,i);}
   for(int j=i+1;j<n;j++)if(a[j][i])add(a,g,i,j);
  }
 }
}
Gates pmh(Mat a,int block){int n=a.size();Gates l,r;lower(a,l,block);a=trans(a);lower(a,r,block);require(a==identity(n),"PMH upper residual");Gates out;out.reserve(l.size()+r.size());for(auto [s,t]:r)out.emplace_back(t,s);for(auto it=l.rbegin();it!=l.rend();++it)out.push_back(*it);return out;}
Gates gauss(Mat a){int n=a.size();Gates g;for(int i=0;i<n;i++){
 if(!a[i][i]){int j=i+1;while(j<n&&!a[j][i])++j;require(j<n,"singular");add(a,g,j,i);}
 for(int j=0;j<n;j++)if(j!=i&&a[j][i])add(a,g,i,j);
 }require(a==identity(n),"Gauss residual");reverse(g.begin(),g.end());return g;}
Gates choose(const Gates& original,int nq){vector<int> pos(nq,-1),ws;for(auto [a,b]:original){pos[a]=pos[b]=0;}for(int i=0;i<nq;i++)if(pos[i]>=0){pos[i]=ws.size();ws.push_back(i);}int n=ws.size();Gates local;local.reserve(original.size());for(auto [a,b]:original)local.emplace_back(pos[a],pos[b]);Mat m=eval(n,local);Gates best=local;
 for(bool rev:{false,true})for(bool tr:{false,true}){
  Mat a=rev?permute_rev(m):m;if(tr)a=trans(a);
  for(int k:{0,1,3,4,5,6,7,8,9,10}){
   auto g=k?pmh(a,k):gauss(a);
   if(g.size()>=best.size())continue;
   if(tr){reverse(g.begin(),g.end());for(auto&z:g)swap(z.first,z.second);}
   if(rev)for(auto&z:g){z.first=n-z.first-1;z.second=n-z.second-1;}
   require(eval(n,g)==m,"candidate exact matrix mismatch");best=move(g);
  }
 }
 for(auto&z:best){z.first=ws[z.first];z.second=ws[z.second];}return best;
}
void wr(ostream&out,W x){out.write(reinterpret_cast<char*>(&x),8);} W rd(istream&in){W x;require(bool(in.read(reinterpret_cast<char*>(&x),8)),"delta truncated");return x;}
void propose_linear(Source&s,const char*path,W minimum){ofstream out(path,ios::binary);require(bool(out),"delta output");out.write("LCX1",4);wr(out,0);Gates g;W start=0,accepted=0,old=0,newc=0,considered=0;
 auto finish=[&](W stop){if(g.size()<minimum){g.clear();return;}require(stop-start==g.size(),"window length");++considered;auto opt=choose(g,s.nq);if(opt.size()<g.size()){
  wr(out,start);wr(out,stop);wr(out,opt.size());for(auto [a,b]:opt){out.write(reinterpret_cast<char*>(&a),4);out.write(reinterpret_cast<char*>(&b),4);}
  ++accepted;old+=g.size();newc+=opt.size();cerr<<"window "<<start<<" "<<stop<<" "<<g.size()<<" -> "<<opt.size()<<"\n";
 }g.clear();};
 for(I i=0;i<s.ops;i++){auto e=s.next(i);if(e.op==33){if(g.empty())start=i;g.emplace_back(e.q[0],e.q[1]);}else if(!g.empty())finish(i);}
 if(!g.empty())finish(s.ops);s.finish();out.seekp(4);wr(out,accepted);require(bool(out),"delta final");cerr<<"{\"considered\":"<<considered<<",\"accepted\":"<<accepted<<",\"old_cx\":"<<old<<",\"new_cx\":"<<newc<<"}\n";
}
// Independent replay using global wire bitset rows rather than proposer-local
// canonical maps. Verify input events, every replacement's exact map and
// unchanged condition context. Output independently checked splice offsets.
void verify_linear(Source&s,const char*path,const char*positions){ifstream in(path,ios::binary);char magic[4];require(bool(in.read(magic,4))&&!memcmp(magic,"LCX1",4),"delta magic");W n=rd(in);require(n<=s.ops,"window count");ofstream out(positions);require(bool(out),"offsets output");W seen=0,i=0,ordinal=0,old=0,newc=0;
 W start=0,end=0,nnew=0;Gates g;
 auto load=[&](){if(seen==n)return;start=rd(in);end=rd(in);nnew=rd(in);require(i<=start&&start<end&&end<=s.ops&&nnew<end-start,"delta range or non-decreasing cost");g.clear();g.reserve(nnew);for(W j=0;j<nnew;j++){I a,b;require(bool(in.read((char*)&a,4).read((char*)&b,4))&&a<(I)s.nq&&b<(I)s.nq&&a!=b,"delta operand");g.emplace_back(a,b);}};
 load();for(;i<s.ops;){if(seen<n&&i==start){Mat before=identity(s.nq);int d=-1;for(W j=start;j<end;j++){auto e=s.next(j);require(e.op==33,"non-CX in old window");if(d<0)d=e.depth;require(d==e.depth,"changed guard context");before[e.q[1]]^=before[e.q[0]];}
 Mat after=identity(s.nq);for(auto [a,b]:g)after[b]^=after[a];require(before==after,"verified matrix unequal");out<<start<<'\t'<<end<<'\t'<<ordinal<<'\t'<<nnew<<'\n';old+=end-start;newc+=nnew;ordinal+=end-start;i=end;++seen;load();
 }else{auto e=s.next(i);if(e.k==2)++ordinal;++i;}}
 s.finish();require(seen==n&&in.peek()==EOF,"unconsumed delta");require(bool(out),"offsets write");cerr<<"{\"verified_windows\":"<<seen<<",\"old_cx\":"<<old<<",\"new_cx\":"<<newc<<",\"exact_matrix_all_900_input_basis\":true}\n";
}
void apply_event(Depth&d,Source&s,const Event&e){
 // Source parser already consumed each column: read exact last consumed bit.
 U cond=(e.op&128)?u32(s.sec[9]+s.ofs[9]-4):0;
 U bit=(e.base&64)?u32(s.sec[8]+s.ofs[8]-4):0;
 if(e.op==129)d.push(cond);else {array<U,3>q{(U)e.q[0],(U)e.q[1],(U)e.q[2]};d.apply(e.op,q,bit,cond,false);}
}
bool dominates(const Depth&a,const Depth&b){
 if(a.guard.size()!=b.guard.size())return false;
 for(size_t i=0;i<a.x.size();i++)if(a.x[i]>b.x[i]||a.z[i]>b.z[i])return false;
 for(size_t i=0;i<a.b.size();i++)if(a.b[i]>b.b[i])return false;
 for(size_t i=0;i<a.guard.size();i++)if(a.guard[i]>b.guard[i])return false;
 return a.guard.size()==b.guard.size();
}
void filter_depth(Source&s,const char*path,const char*dest){
 ifstream in(path,ios::binary);char magic[4];require(bool(in.read(magic,4))&&!memcmp(magic,"LCX1",4),"delta magic");W n=rd(in);require(n<=s.ops,"window count");ofstream out(dest,ios::binary);require(bool(out),"filter output");out.write("LCX1",4);wr(out,0);
 Depth baseline(s.nq,s.nb),hybrid(s.nq,s.nb);W seen=0,i=0,accepted=0,old=0,newc=0,start=0,end=0,nnew=0;Gates g;
 auto load=[&](){if(seen==n)return;start=rd(in);end=rd(in);nnew=rd(in);require(i<=start&&start<end&&end<=s.ops&&nnew<end-start,"delta range");g.clear();for(W j=0;j<nnew;j++){I a,b;require(bool(in.read((char*)&a,4).read((char*)&b,4))&&a<(I)s.nq&&b<(I)s.nq&&a!=b,"delta operand");g.emplace_back(a,b);}};
 load();for(;i<s.ops;){if(seen<n&&i==start){Depth replacement=hybrid;for(W j=start;j<end;j++){auto e=s.next(j);require(e.op==33,"non-CX");apply_event(baseline,s,e);apply_event(hybrid,s,e);}for(auto [a,b]:g)replacement.apply(33,{a,b,0},0,0,false);
 if(dominates(replacement,baseline)){hybrid=move(replacement);wr(out,start);wr(out,end);wr(out,nnew);for(auto [a,b]:g){out.write(reinterpret_cast<char*>(&a),4);out.write(reinterpret_cast<char*>(&b),4);}++accepted;old+=end-start;newc+=nnew;}
 else cerr<<"depth dominance rejected "<<start<<" "<<end<<"\n";
 require(dominates(hybrid,baseline),"prefix dominance");i=end;++seen;load();
 }else{auto e=s.next(i);apply_event(baseline,s,e);apply_event(hybrid,s,e);++i;}}
 s.finish();require(seen==n&&in.peek()==EOF&&dominates(hybrid,baseline),"filter replay");out.seekp(4);wr(out,accepted);require(bool(out),"final output");cerr<<"{\"considered\":"<<n<<",\"accepted\":"<<accepted<<",\"old_cx\":"<<old<<",\"new_cx\":"<<newc<<",\"baseline_depth\":"<<baseline.result()<<",\"hybrid_depth\":"<<hybrid.result()<<",\"componentwise_prefix_dominance\":true}\n";
}
int main(int argc,char**argv){try{require(argc==5,"propose SOURCE DELTA MINLEN or verify SOURCE DELTA OFFSETS or depth-filter SOURCE DELTA OUT_DELTA");Source s(argv[2]);string mode=argv[1];if(mode=="propose"){W m=stoull(argv[4]);require(m>=2,"minimum");propose_linear(s,argv[3],m);}else if(mode=="verify")verify_linear(s,argv[3],argv[4]);else if(mode=="depth-filter")filter_depth(s,argv[3],argv[4]);else require(false,"mode");}catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
