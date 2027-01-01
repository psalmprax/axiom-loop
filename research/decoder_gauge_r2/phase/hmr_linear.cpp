#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Label{I i;U a,b;int n;bool ok;vector<pair<I,U>> sinks;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==900);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<Label> L;L.reserve(311000);vector<set<U>> D(nq),C(nq);int depth=0;I wins=0,sinks=0,labels=0,deaths=0,maxd=0;ofstream out(argv[2]);
 auto kill=[&](U j){if(!L[j].ok)return;L[j].ok=false;deaths++; C[L[j].a].erase(j);C[L[j].b].erase(j);};
 auto purge=[&](U q){for(U j:D[q])kill(j);D[q].clear();};
 auto ctrlwrite=[&](U q){vector<U> v(C[q].begin(),C[q].end());for(U j:v)kill(j);};
 auto quantumwrite=[&](U q){ctrlwrite(q);purge(q);};
 auto clean=[&](U q){for(auto it=D[q].begin();it!=D[q].end();){if(!L[*it].ok)it=D[q].erase(it);else ++it;}};
 auto end=[&](U j){if(!L[j].ok||L[j].n!=0)return;auto &l=L[j];wins++;sinks+=l.sinks.size();out<<"CCX "<<l.i<<" "<<l.a<<" "<<l.b<<" "<<l.sinks.size()<<"\n";for(auto [i,b]:l.sinks)out<<"HMR "<<i<<" "<<b<<"\n";l.ok=false;C[l.a].erase(j);C[l.b].erase(j);};
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  if(op==129){depth++;continue;}
  if(op==1){depth--;assert(depth>=0);continue;}
  U base=op&127;bool ung=op<128&&depth==0;
  switch(base){
  case 49:{
    purge(q[0]);purge(q[1]);ctrlwrite(q[2]);clean(q[2]);
    if(ung){U j=L.size();L.push_back({t,q[0],q[1],1,true,{}});D[q[2]].insert(j);C[q[0]].insert(j);C[q[1]].insert(j);labels++;}
    break;}
  case 33:
    ctrlwrite(q[1]);
    if(!ung){purge(q[0]);purge(q[1]);break;}
    clean(q[0]);clean(q[1]);
    for(U j:D[q[0]]){if(auto it=D[q[1]].find(j);it!=D[q[1]].end()){D[q[1]].erase(it);--L[j].n;end(j);}else{D[q[1]].insert(j);++L[j].n;}}
    maxd=max(maxd,(I)D[q[1]].size());break;
  case 34:
    ctrlwrite(q[0]);ctrlwrite(q[1]);if(ung)swap(D[q[0]],D[q[1]]);else{purge(q[0]);purge(q[1]);}break;
  case 17:
    ctrlwrite(q[0]);if(!ung)purge(q[0]);break;
  case 80:
    ctrlwrite(q[0]);
    if(!ung){purge(q[0]);break;}
    clean(q[0]);for(U j:D[q[0]]){auto &l=L[j];l.n--;l.sinks.push_back({t,bit});end(j);}D[q[0]].clear();break;
  case 18:quantumwrite(q[0]);break; // reset may expose environment, don't optimize
  case 16:case 32:case 48:
    for(U j=0;j<arity;j++)purge(q[j]);break;
  case 50:purge(q[0]);quantumwrite(q[1]);quantumwrite(q[2]);break;
  case 0:case 64:case 65:case 66:break;
  default:cout<<"unknown "<<op<<"\n";return 2;
  }
 }
 assert(depth==0);
 cout<<"labels "<<labels<<" wins "<<wins<<" sinks "<<sinks<<" deaths "<<deaths<<" max_simultaneous_label_support "<<maxd<<"\n";
}
