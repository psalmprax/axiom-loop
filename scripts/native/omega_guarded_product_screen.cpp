// Scan stable common-control products across classical guards. Proposals only:
// independent verifier must prove target/guard stability and patch equivalence.
#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
struct G{W start=0,first=0,last=0;vector<pair<W,int>>sites;};
int main(int argc,char**argv){
 if(argc!=3)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 3;
 int nq=u32(p+20),nr=u32(p+28);size_t pos=104;
 for(int i=0;i<nr;i++)pos+=16+u64(p+pos+8);
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<W>lw(nq),la(nq);unordered_map<W,G>map;vector<pair<W,G>>out;
 W c3=0,c2=0,c1=0,scanned=0,outer=0;int depth=0;
 auto done=[&](W key,G&g){if(g.sites.size()>1)out.push_back({key,move(g)});g=G{};};
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;
  if(o==129){if(!depth)outer=i;depth++;continue;}
  if(o==1){if(--depth<0)return 5;continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  auto add=[&](int a,int b,int t,int typ){
   if(a>b)swap(a,b);W key=((W)typ*nq+a)*nq+b;auto&g=map[key];
   bool valid=g.sites.empty()||(i-g.start<=4096&&lw[a]<=g.first+1&&lw[b]<=g.first+1);
   if(valid&&!g.sites.empty())for(auto [j,x]:g.sites){
    // CCX targets must be unobserved (except by another grouped update);
    // CCZ targets must merely be unchanged. Track last grouped site per target.
    W last=j;for(auto [jj,xx]:g.sites)if(xx==x)last=max(last,jj);
    if((typ?lw[x]:la[x])>last+1){valid=false;break;}
   }
   if(!valid)done(key,g);
   if(g.sites.empty()){g.start=depth?outer:i;g.first=i;}
   g.last=i;g.sites.push_back({i,t});
  };
  if(base==49){scanned++;add(q[0],q[1],q[2],0);}
  if(base==48){scanned++;add(q[0],q[1],q[2],1);add(q[0],q[2],q[1],1);add(q[1],q[2],q[0],1);}
  for(int j=0;j<k;j++)la[q[j]]=i+1;
  switch(base){
  case 17:lw[q[0]]=i+1;break;
  case 33:lw[q[1]]=i+1;break;
  case 49:lw[q[2]]=i+1;break;
  case 34:lw[q[0]]=lw[q[1]]=i+1;break;
  case 50:lw[q[1]]=lw[q[2]]=i+1;break;
  case 80:lw[q[0]]=i+1;break;
  case 0:case 16:case 32:case 48:case 64:case 65:case 66:break;
  default:return 6;
  }
 }
 if(depth)return 7;for(auto&[key,g]:map)done(key,g);
 ofstream f(argv[2]);sort(out.begin(),out.end(),[](auto&a,auto&b){return a.second.first<b.second.first;});
 uint64_t groups=0,sites=0;for(auto&[key,g]:out){int b=key%nq;key/=nq;int a=key%nq,typ=key/nq;f<<typ<<" "<<a<<" "<<b<<" "<<g.start<<" "<<g.last<<" "<<g.sites.size();for(auto [j,t]:g.sites)f<<" "<<j<<" "<<t;f<<"\n";groups++;sites+=g.sites.size();}
 cout<<"scanned "<<scanned<<" groups "<<groups<<" sites "<<sites<<"\n";
}
