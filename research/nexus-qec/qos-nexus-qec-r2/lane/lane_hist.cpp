#define main frozen_main
#include "../../qos-nexus-qec/rate-bound/bch_native.cpp"
#undef main
#include <numeric>
void enumerate(const Code& c,U start,U left,U s,Q err,
 std::vector<W>& X,std::vector<W>& Z,W& cases,W& misses){
 if(left){
  for(U i=start;i<c.n;i++)enumerate(c,i+1,left-1,s^c.cols[i],err|(Q(1)<<i),X,Z,cases,misses);
  return;
 }
 cases++;
 auto found=lookup(c.table,s);
 Q residual=err;
 if(found)residual^=unpack(found->packed,c.n);else misses++;
 for(U i=0;i<c.k;i++){
  X[i]+=pop(residual&c.X[i])&1;
  Z[i]+=pop(residual&c.Z[i])&1;
 }
}
int main(int argc,char**argv){
 assert(argc==2);auto c=load(argv[1],31,2);
 std::cout<<"{\"n\":"<<c.n<<",\"k\":"<<c.k<<",\"t\":"<<c.t<<",\"rows\":[";
 for(U w=0;w<=6;w++){
  W cases=0,misses=0;std::vector<W>X(c.k),Z(c.k);
  enumerate(c,0,w,0,0,X,Z,cases,misses);
  assert(cases==choose(c.n,w));
  std::cout<<(w?",":"")<<"{\"weight\":"<<w<<",\"cases\":"<<cases<<",\"misses\":"<<misses<<",\"x\":[";
  for(U i=0;i<c.k;i++)std::cout<<(i?",":"")<<X[i];
  std::cout<<"],\"z\":[";for(U i=0;i<c.k;i++)std::cout<<(i?",":"")<<Z[i];
  std::cout<<"]}";
 }
 std::cout<<"]}\n";
}
