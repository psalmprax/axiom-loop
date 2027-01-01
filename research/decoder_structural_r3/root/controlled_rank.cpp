#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct G{I t;U o,a,b,c;};
int gf_rank(vector<I> x){I piv[64]{};int r=0;for(auto v:x)while(v){auto i=63-__builtin_clzll(v);if(piv[i])v^=piv[i];else{piv[i]=v;r++;break;}}return r;}
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;
 for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};ofstream out(argv[2]);out<<"lo\thi\tcontrol\tccx\trank\twires\n";vector<G> run;I windows=0,large=0,wins=0,saved=0,tests=0;map<int,I> hist;
 auto inspect=[&](){
  if(run.empty())return;
  vector<int> nonlinear;for(int j=0;j<(int)run.size();j++)if(run[j].o==49)nonlinear.push_back(j);
  for(int z=0;z<(int)nonlinear.size();z++)for(U s:{run[nonlinear[z]].a,run[nonlinear[z]].b}){
   int l=nonlinear[z],h=l,count=1;
   // only maximal starts: prior nonlinear shares s and no intervening write.
   if(z){auto prev=run[nonlinear[z-1]];if(prev.a==s||prev.b==s){bool ok=true;for(int j=nonlinear[z-1]+1;j<l;j++){auto g=run[j];if((g.o==33&&g.b==s)||(g.o==34&&(g.a==s||g.b==s))||(g.o==17&&g.a==s))ok=false;}if(ok)continue;}}
   for(int j=l+1;j<(int)run.size();j++){auto g=run[j];if((g.o==33&&g.b==s)||(g.o==34&&(g.a==s||g.b==s))||(g.o==17&&g.a==s))break;if(g.o==49){if(g.c==s||(g.a!=s&&g.b!=s))break;h=j;count++;}}
   if(count<2)continue;windows++;hist[count]++;
   set<U> ws;for(int j=l;j<=h;j++){auto g=run[j];ws.insert(g.a);if(g.o!=17)ws.insert(g.b);if(g.o==49)ws.insert(g.c);}ws.erase(s);
   if(ws.size()>63){large++;continue;}map<U,int> id;for(auto q:ws)id[q]=id.size();int n=id.size();vector<I>a(n),b(n);for(int i=0;i<n;i++)a[i]=b[i]=1ull<<i;
   // Difference of linear parts rank invariant under right multiplication by A0 inverse. X only translations; CX from selector only translations.
   for(int j=l;j<=h;j++){auto g=run[j];if(g.o==17)continue;if(g.o==33){if(g.a!=s){a[id[g.b]]^=a[id[g.a]];b[id[g.b]]^=b[id[g.a]];}}else if(g.o==34){swap(a[id[g.a]],a[id[g.b]]);swap(b[id[g.a]],b[id[g.b]]);}else{U c=g.a==s?g.b:g.a;b[id[g.c]]^=b[id[c]];}}
   for(int i=0;i<n;i++)a[i]^=b[i];int r=gf_rank(a);tests+=h-l+1;if(r<count){wins++;saved+=count-r;out<<run[l].t<<"\t"<<run[h].t+1<<"\t"<<s<<"\t"<<count<<"\t"<<r<<"\t"<<n<<"\n";}
  }run.clear();
 };
 for(I t=0;t<len[1];t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}if(g&64)next(8);if(g&128)next(9);if(g==17||g==33||g==34||g==49)run.push_back({t,g,a[0],a[1],a[2]});else inspect();}
 inspect();cout<<"ops "<<len[1]<<" windows "<<windows<<" large "<<large<<" exact-linear-ops "<<tests<<" winning_windows "<<wins<<" gross_nonlinear_saved "<<saved<<"\n";for(auto [k,v]:hist)cout<<k<<" "<<v<<"\n";
}
