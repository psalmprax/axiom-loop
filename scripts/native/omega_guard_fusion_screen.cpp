// Screen parity fusion of repeated controlled reversible operations, including
// across classical guards. A proposal is not a proof; independent checker
// must inspect every intervening operation and balanced flush cut.
#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
W u64(const char*p){W v;memcpy(&v,p,8);return v;}
struct Group{int op,a,b,c;W epoch;vector<W> sites;W lastouter=0;};
int main(int argc,char**argv){
 if(argc!=3)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 3;
 int nq=u32(p+20),nr=u32(p+28);size_t pos=104;
 for(int i=0;i<nr;i++)pos+=16+u64(p+pos+8);
 array<const char*,12>sec{};array<W,12>n{};
 while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<W>lw(nq),lr(nq);unordered_map<W,Group>pending;
 vector<Group>out;unordered_map<W,W>outer_ends;unordered_set<W>needed;
 W outer=0,c1=0,c2=0,c3=0,scanned=0;int depth=0;
 auto done=[&](Group &g){if(g.sites.size()>1){out.push_back(move(g));}};
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;
  if(o==129){if(!depth)outer=i+1;depth++;continue;}
  if(o==1){if(--depth<0)return 5;if(!depth){if(needed.count(outer))outer_ends[outer]=i+1;outer=0;}continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  if(base==48||base==49){
   scanned++;int a=q[0],b=q[1],c=q[2];if(base==48){sort(q,q+3);a=q[0];b=q[1];c=q[2];}else if(a>b)swap(a,b);
   W key=(((W)(base-48)*nq+a)*nq+b)*nq+c;
   W epoch=max({lw[a],lw[b],base==48?lw[c]:lr[c]});
   auto it=pending.find(key);
   if(it==pending.end())it=pending.emplace(key,Group{(int)base,a,b,c,epoch,{},{}}).first;
   else if(it->second.epoch!=epoch){done(it->second);it->second=Group{(int)base,a,b,c,epoch,{},{}};}
   it->second.sites.push_back(i);it->second.lastouter=outer;
   if(outer)needed.insert(outer);
  }
  // All basis-value changes are XOR updates or conservative barriers.
  switch(base){
  case 17:lw[q[0]]=i+1;break;
  case 33:lr[q[0]]=lw[q[1]]=i+1;break;
  case 49:lr[q[0]]=lr[q[1]]=lw[q[2]]=i+1;break;
  case 16:case 32:case 48:for(int j=0;j<k;j++)lr[q[j]]=i+1;break;
  case 34:for(int j=0;j<k;j++)lr[q[j]]=lw[q[j]]=i+1;break;
  case 50:lr[q[0]]=i+1;for(int j=1;j<k;j++)lr[q[j]]=lw[q[j]]=i+1;break;
  case 80:lr[q[0]]=lw[q[0]]=i+1;break;
  case 0:case 64:case 65:case 66:break;
  default:return 6;
  }
 }
 if(depth)return 7;for(auto&kv:pending)done(kv.second);
 sort(out.begin(),out.end(),[](auto&a,auto&b){return a.sites.front()<b.sites.front();});
 ofstream f(argv[2]);W sites=0;
 for(auto&g:out){W end=g.lastouter?outer_ends.at(g.lastouter):g.sites.back()+1;sites+=g.sites.size();
  f<<g.op<<' '<<g.a<<' '<<g.b<<' '<<g.c<<' '<<end<<' '<<g.sites.size();for(W i:g.sites)f<<' '<<i;f<<'\n';}
 cout<<"scanned_costed "<<scanned<<" proposed_groups "<<out.size()<<" sites "<<sites<<"\n";
}
