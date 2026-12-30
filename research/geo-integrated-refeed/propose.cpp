#define main archived_main
#include "parser.cpp"
#undef main
#include "matrix.hpp"
struct G{int op,a,b,c;};
Mat matrix(int n,const vector<G>&g,bool active){Mat a=identity(n);for(auto z:g){if(z.c>=0&&!active)continue;if(z.op==33){a[z.b]^=a[z.a];}else if(z.op==34){swap(a[z.a],a[z.b]);}else throw runtime_error("gate");}return a;}
Mat mulmat(const Mat&a,const Mat&b){Mat r(a.size());for(int i=0;i<(int)a.size();i++)for(int j=0;j<(int)a.size();j++)if(a[i][j])r[i]^=b[j];return r;}
Mat inverse(Mat a){auto inv=identity(a.size());for(int i=0;i<(int)a.size();i++){
 int p=i;while(p<(int)a.size()&&!a[p][i])++p;require(p<(int)a.size(),"singular");swap(a[p],a[i]);swap(inv[p],inv[i]);
 for(int j=0;j<(int)a.size();j++)if(j!=i&&a[j][i]){a[j]^=a[i];inv[j]^=inv[i];}
}require(a==identity(a.size()),"inverse");return inv;}
Gates synth(Mat m){Gates best=gauss(m);
 for(bool rev:{false,true})for(bool tr:{false,true}){
  Mat a=rev?permute_rev(m):m;if(tr)a=trans(a);
  for(int k:{1,3,4,5,6}){auto g=pmh(a,k);if(g.size()>=best.size())continue;
   if(tr){reverse(g.begin(),g.end());for(auto&z:g)swap(z.first,z.second);}
   if(rev)for(auto&z:g){z.first=m.size()-z.first-1;z.second=m.size()-z.second-1;}
   require(eval(m.size(),g)==m,"synth mismatch");best=move(g);
  }
 }return best;}
int cost(const vector<G>&g,bool active){int c=0;for(auto a:g)if(a.c<0||active)c+=a.op==34?3:1;return c;}
int main(int argc,char**argv){try{
 require(argc==3,"source plan");Source s(argv[1]);ofstream o(argv[2]);vector<G>g;W start=0,considered=0,admitted=0,saved=0,cost0=0,cost1=0,skips=0;int guard=-1;
 auto finish=[&](W end){
   if(g.size()<2||guard<0){g.clear();guard=-1;return;}
   int n=s.nq;vector<int>pos(n,-1),w;
   for(auto z:g){if(pos[z.a]<0){pos[z.a]=w.size();w.push_back(z.a);}if(pos[z.b]<0){pos[z.b]=w.size();w.push_back(z.b);}}
   if(w.size()>48){++skips;g.clear();guard=-1;return;}
   ++considered;vector<G>loc=g;for(auto&z:loc){z.a=pos[z.a];z.b=pos[z.b];}
   auto A=matrix(w.size(),loc,false),B=matrix(w.size(),loc,true),Ai=inverse(A);
   auto Ag=synth(A);vector<G>base;for(auto z:loc)if(z.c<0)base.push_back(z);
   vector<G>newbase;for(auto z:Ag)newbase.push_back({33,(int)z.first,(int)z.second,-1});
   if(newbase.size()<base.size()&&cost(newbase,true)<=cost(base,true))base=move(newbase);
   vector<G>best=loc;int bo=cost(loc,false),bi=cost(loc,true);
   for(bool first:{false,true}){
      auto R=first?mulmat(Ai,B):mulmat(B,Ai);auto Rg=synth(R);
      vector<G>c;for(auto z:Rg)c.push_back({33,(int)z.first,(int)z.second,guard});
      if(first)c.insert(c.end(),base.begin(),base.end());else c.insert(c.begin(),base.begin(),base.end());
      require(matrix(w.size(),c,false)==A&&matrix(w.size(),c,true)==B,"branch verifier");
      if(c.size()<best.size()&&cost(c,false)<=bo&&cost(c,true)<=bi)best=move(c);
   }
   if(best.size()<loc.size()){
    ++admitted;saved+=loc.size()-best.size();cost0+=bo-cost(best,false);cost1+=bi-cost(best,true);
    o<<start<<"\t"<<end<<"\t"<<guard<<"\t"<<best.size();
    for(auto z:best)o<<"\t"<<(z.op|(z.c>=0?128:0))<<","<<w[z.a]<<","<<w[z.b]<<","<<z.c;
    o<<"\n";
   }
   g.clear();guard=-1;
 };
 for(I i=0;i<s.ops;i++){
  auto e=s.next(i);int c=e.op&128?u32(s.sec[9]+s.ofs[9]-4):-1;
  bool linear=e.base==33||e.base==34;
  if(!linear||(c>=0&&guard>=0&&c!=guard)||g.size()>=512)finish(i);
  if(!linear)continue;
  if(g.empty())start=i;
  if(c>=0)guard=c;
  g.push_back({e.base,e.q[0],e.q[1],c});
 }
 finish(s.ops);s.finish();cout<<"{\"considered\":"<<considered<<",\"support_refusals\":"<<skips<<",\"admitted\":"<<admitted<<",\"literal_saved\":"<<saved<<",\"branch0_CX_equiv_saved\":"<<cost0<<",\"branch1_CX_equiv_saved\":"<<cost1<<"}\n";
}catch(exception&e){cerr<<e.what();return 1;}}
