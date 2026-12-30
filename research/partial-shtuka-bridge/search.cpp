#include <bits/stdc++.h>
using namespace std;
using Row=uint16_t;using Mat=array<Row,12>;using G=pair<int,int>;
struct Result{vector<G>ops;array<int,12>perm;Mat mat;};
int pc(Row r){return __builtin_popcount(r);}
Mat transpose(Mat a){Mat b{};for(int i=0;i<12;i++)for(int j=0;j<12;j++)if(a[i]>>j&1)b[j]|=1u<<i;return b;}
Mat eval(vector<G>g){Mat a{};for(int i=0;i<12;i++)a[i]=1<<i;for(auto [s,t]:g)a[t]^=a[s];return a;}
Result solve(Mat orig,mt19937&rng,int mode){
 Mat a=orig;Row rr=4095,cc=4095;vector<G>L,R;
 for(int k=0;k<12;k++){
  vector<pair<double,pair<int,int>>> cand;
  for(int i=0;i<12;i++)if(rr>>i&1)for(int j=0;j<12;j++)if(cc>>j&1&&a[i]>>j&1){
    int ones=0;for(int t=0;t<12;t++)if(rr>>t&1&&a[t]>>j&1)ones++;
    int row=pc(a[i]&cc);int c=ones+row-2;int density=0;
    for(int t=0;t<12;t++)if(t!=i&&rr>>t&1){Row x=a[t];if(x>>j&1)x^=a[i];density+=pc(x&cc&~(1<<j));}
    double noise=uniform_real_distribution<double>(0,1)(rng);
    double sc=mode%6==0?c+noise*2:mode%6==1?density+noise*5:mode%6==2?c*2+density*.2+noise*4:mode%6==3?noise:mode%6==4?c+density*.15+noise*8:row+ones*.25+noise*3;
    cand.push_back({sc,{i,j}});
  }
  auto [i,j]=min_element(cand.begin(),cand.end())->second;
  for(int t=0;t<12;t++)if(t!=i&&a[t]>>j&1){a[t]^=a[i];L.push_back({i,t});}
  // column updates into all other cols where current pivot row has a bit
  for(int t=0;t<12;t++)if(t!=j&&a[i]>>t&1){for(int u=0;u<12;u++)if(a[u]>>j&1)a[u]^=1u<<t;R.push_back({j,t});}
  rr^=1u<<i;cc^=1u<<j;
 }
 array<int,12>p{};for(int i=0;i<12;i++){assert(pc(a[i])==1);p[i]=__builtin_ctz(a[i]);}
 vector<G>ops;for(auto [s,t]:R)ops.push_back({t,s});
 for(auto it=L.rbegin();it!=L.rend();it++)ops.push_back({p[it->first],p[it->second]});
 Mat x=eval(ops),want{};for(int i=0;i<12;i++)want[p[i]]=orig[i];assert(x==want);
 return {ops,p,x};
}
Result rowonly(Mat orig,mt19937&rng,int mode){
 Mat a=orig;Row rr=4095,cc=4095;vector<G>L;
 for(int k=0;k<12;k++){
  vector<pair<double,pair<int,int>>> cand;
  for(int i=0;i<12;i++)if(rr>>i&1)for(int j=0;j<12;j++)if(cc>>j&1&&a[i]>>j&1){
    int ones=0,dens=0;for(int t=0;t<12;t++)if(a[t]>>j&1)ones++;
    for(int t=0;t<12;t++)if(t!=i){Row x=a[t];if(x>>j&1)x^=a[i];dens+=pc(x&cc&~(1<<j));}
    double noise=uniform_real_distribution<double>(0,1)(rng);
    double sc=mode%5==0?ones+noise*2:mode%5==1?dens+noise*6:mode%5==2?ones*3+dens*.2+noise*5:mode%5==3?noise:pc(a[i]&cc)+ones*.5+noise*3;
    cand.push_back({sc,{i,j}});
  }
  auto [i,j]=min_element(cand.begin(),cand.end())->second;
  for(int t=0;t<12;t++)if(t!=i&&a[t]>>j&1){a[t]^=a[i];L.push_back({i,t});}
  rr^=1u<<i;cc^=1u<<j;
 }
 array<int,12>p{};for(int i=0;i<12;i++){assert(pc(a[i])==1);p[i]=__builtin_ctz(a[i]);}
 vector<G>ops;for(auto it=L.rbegin();it!=L.rend();it++)ops.push_back({p[it->first],p[it->second]});
 Mat x=eval(ops),want{};for(int i=0;i<12;i++)want[p[i]]=orig[i];assert(x==want);
 return {ops,p,x};
}
int main(){
 Mat cols={1,4,16,64,256,1024,83,332,1328,1171,543,2172};Mat a=transpose(cols);
 mt19937 rng(12191431);Result best;best.ops.resize(1000);
 for(int i=0;i<250000;i++){
   Result x=(i&1)?solve(a,rng,i>>1):rowonly(a,rng,i>>1);
   if(x.ops.size()<best.ops.size()){best=x;cerr<<"improve "<<i<<" "<<best.ops.size()<<"\n";}
 }
 cout<<"{\"iterations\":250000,\"cx\":"<<best.ops.size()<<",\"row_to_physical\":[";
 for(int i=0;i<12;i++)cout<<(i?",":"")<<best.perm[i];
 cout<<"],\"schedule\":[";bool first=1;for(auto [s,t]:best.ops){if(!first)cout<<",";first=0;cout<<"["<<s<<","<<t<<"]";}cout<<"]}\n";
}
