#include<bits/stdc++.h>
#include<sys/mman.h>
#include<sys/stat.h>
#include<fcntl.h>
#include<unistd.h>
using namespace std; using U=uint32_t;using I=uint64_t;U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct G{I t;U op,a,b,c,bit,cond;};
int main(int argc,char**argv){int fd=open(argv[1],O_RDONLY);struct stat st{};assert(!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);I pos=104;for(U i=0;i<r4(p+28);i++)pos+=16+r8(p+pos+8); array<const unsigned char*,12> sec{};array<I,12> len{},ix{};while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k<=11);sec[k]=p+pos;len[k]=n;pos+=n;}auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};I start=118988000,stop=141416000;deque<G> recent;vector<G> cell;bool loading=false,inside=false;int depth=0,base=0,nt=0,nx=0,nz=0,nread=0,word=-1;I guards=0,checks=0,readchecks=0,phasereads=0;set<int>words;ofstream out(argv[2]);
 for(I t=0;t<min(stop,len[1]);t++){U g=sec[1][t],arity=(g%64)/16;array<U,3>a{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}U b=0,c=0;if(g&64)b=next(8);if(g&128)c=next(9);if(t<start)continue;G k{t,g,a[0],a[1],a[2],b,c};
 if((g&128)&&c<49140){assert(!inside);if(!loading){assert(g==194&&recent.size()>=12);cell.assign(recent.end()-12,recent.end());for(auto z:cell)assert(z.op==64);loading=true;word=c/12;nread=0;}assert(c/12==word&&g==194);nread++;readchecks++;}
 if(loading){if(arity==0)cell.push_back(k);else{assert(g==17&&cell.back().op==129); // exactly guard branch entry
  // All mask-dependent operations constrained to current source word and initialized scratch.
  set<U> scratch,initialized;for(auto z:cell){if(z.op&64){assert(z.bit>=49140);scratch.insert(z.bit);}if(z.op&128&&z.cond>=49140)scratch.insert(z.cond);}
  vector<U> ss(scratch.begin(),scratch.end());map<U,int> ids;for(int i=0;i<12;i++)ids[word*12+i]=i;for(int i=0;i<(int)ss.size();i++)ids[ss[i]]=i+12;
  for(int off=0;off<4096;off+=64){vector<I> bits(ids.size());vector<bool>known(ids.size());for(int j=0;j<12;j++){known[j]=true;for(int lane=0;lane<64;lane++)if(((off+lane)>>j)&1)bits[j]|=I(1)<<lane;}
   vector<I> act{~I(0)};for(auto z:cell){I mask=act.back();if(z.op&128){assert(known[ids.at(z.cond)]);mask&=bits[ids.at(z.cond)];}if(z.op==129){act.push_back(mask);continue;}if(z.op==1){act.pop_back();continue;}assert((z.op&127)>=64&&(z.op&127)<=66);int b=ids.at(z.bit);if(z.op==64||z.op==65){assert(known[b]||mask==~I(0));known[b]=true;}else assert(known[b]);if((z.op&127)==64)bits[b]&=~mask;else if((z.op&127)==65)bits[b]|=mask;else bits[b]^=mask;}
   assert(act.size()==2);assert(act.back()==(off==0?~I(1):~I(0)));checks+=64;
  }
  assert(words.insert(word).second);out<<word<<" "<<cell.front().t<<" "<<cell.back().t<<" "<<nread<<" ";guards++;base=depth;nt=nx=nz=0;inside=true;loading=false;
 }}
 if(inside){if(g==48){nt++;nz++;}else if(g==49){nt++;nx++;}else if(g==50||g==176||g==177||g==178)assert(false);if(g==1&&depth==base){assert(nx==10&&nz==1&&nt==11);out<<t<<" "<<nt<<"\n";inside=false;}if((g==161||g==162)&&c>=49140)phasereads++;}
 if(g==129)depth++;else if(g==1)depth--;recent.push_back(k);if(recent.size()>64)recent.pop_front();}
 assert(!inside&&!loading&&depth==0);assert(words.size()==4095&&guards==4095);cout<<"guards "<<guards<<" exhaustive mask words "<<checks<<" registered reads "<<readchecks<<" phase scratch reads "<<phasereads<<" unique positions "<<words.size()<<"\n";}
