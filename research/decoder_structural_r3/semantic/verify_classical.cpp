#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Pair{I old,now;U bit,cond;I guard;bool new_seen=false;};
struct Dead{I old,now;U bit;};
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);array<const unsigned char*,12>sec{};array<I,12>len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 map<I,Pair> pairs;unordered_map<I,I>newold;set<I>used;ifstream pf(argv[2]);I a,b,g,x,y;U bit,cond;while(pf>>a>>b>>bit>>cond>>g>>x>>y){assert(a<b&&b<len[1]&&bit<nb&&cond<=nb&&cond!=bit+1&&used.insert(a).second&&used.insert(b).second);pairs.emplace(a,Pair{a,b,bit,cond,g,false});newold[b]=a;}
 map<I,Dead>dead;ifstream df(argv[3]);string type;while(df>>a>>b>>bit>>type){assert(a<b&&b<len[1]&&bit<nb&&type=="unconditional");assert(dead.emplace(a,Dead{a,b,bit}).second);}
 // Find literal guard scopes independently from operand values. Snapshot
 // identifiers are actual push-index+1 and every pop is matched.
 vector<I> stck;unordered_map<I,I> poppush;poppush.reserve(2200000);
 for(I i=0;i<len[1];i++){U op=sec[1][i];if(op==129)stck.push_back(i+1);if(op==1){assert(!stck.empty());poppush[i]=stck.back();stck.pop_back();}}assert(stck.empty());
 ix=len;
 auto prev=[&](int k){assert(ix[k]>=4);ix[k]-=4;return r4(sec[k]+ix[k]);};
 vector<I> guard{0},rd(nb,len[1]),wr(nb,len[1]),over(nb,len[1]);I verifiedP=0,verifiedD=0;
 for(I t=len[1];t-->0;){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=prev(7);else if(arity==2){q[0]=prev(5);q[1]=prev(6);}else if(arity==3){q[0]=prev(2);q[1]=prev(3);q[2]=prev(4);}
  U bit=0,cond=0;if(op&64)bit=prev(8);if(op&128)cond=prev(9)+1;
  if(op==1){guard.push_back(poppush.at(t));continue;}
  if(op==129){assert(guard.size()>1&&guard.back()==t+1);guard.pop_back();rd[cond-1]=t;continue;}
  U base=op&127;
  if(auto it=newold.find(t);it!=newold.end()){
    auto &v=pairs.at(it->second);assert(base==66&&bit==v.bit&&cond==v.cond&&guard.back()==v.guard);v.new_seen=true;
  }
  if(auto it=pairs.find(t);it!=pairs.end()){
    auto &v=it->second;assert(v.new_seen&&base==66&&bit==v.bit&&cond==v.cond&&guard.back()==v.guard&&wr[bit]==v.now&&rd[bit]>=v.now&&(!cond||wr[cond-1]>v.now));verifiedP++;
  }
  if(auto it=dead.find(t);it!=dead.end()){
    auto &v=it->second;assert((base==64||base==65||base==66)&&bit==v.bit&&over[bit]==v.now&&rd[bit]>=v.now);verifiedD++;
  }
  if(cond)rd[cond-1]=t;
  if(base==64||base==65||base==66||base==80){wr[bit]=t;if((base!=66)&&!cond&&guard.back()==0)over[bit]=t;}
 }
 assert(guard.size()==1&&verifiedP==pairs.size()&&verifiedD==dead.size());for(int k=2;k<=9;k++)assert(ix[k]==0);
 vector<U>removed;for(auto [k,v]:dead)removed.push_back(k);I acceptedPairs=0,skip=0;
 for(auto [k,v]:pairs){if(dead.count(v.old)||dead.count(v.now)){skip++;continue;}acceptedPairs++;removed.push_back(v.old);removed.push_back(v.now);}
 sort(removed.begin(),removed.end());assert(adjacent_find(removed.begin(),removed.end())==removed.end());
 ofstream out(argv[4],ios::binary);out.write((char*)removed.data(),removed.size()*4);
 cout<<"verified_dead "<<verifiedD<<" verified_pairs "<<verifiedP<<" nonoverlapping_pairs "<<acceptedPairs<<" skipped_pairs "<<skip<<" total_removed "<<removed.size()<<"\n";
}
