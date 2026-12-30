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
