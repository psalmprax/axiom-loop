#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
using E=vector<U>;
const E Z={},O={0};
U atom=0;map<E,U> encoded;unordered_map<I,U> prodmap;
E fresh(){return {++atom};}
struct Ehash{size_t operator()(const E&e)const{I h=0x9e3779b97f4a7c15ULL;for(U x:e){h^=x+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2);}return h;}};
unordered_map<E,U,Ehash> token;U tok=0;
U id(const E&e){auto [it,newv]=token.emplace(e,tok+1);if(newv)tok++;return it->second;}
E exor(const E&a,const E&b){E v;v.reserve(a.size()+b.size());set_symmetric_difference(a.begin(),a.end(),b.begin(),b.end(),back_inserter(v));if(v.size()>64)return fresh();return v;}
E enot(const E&a){return exor(a,O);}
E eand(const E&a,const E&b){
 if(a.empty()||b.empty())return Z;
 if(a==O)return b;if(b==O)return a;
 if(a==b)return a;
 if(a.size()+1==b.size()&&b[0]==0&&equal(a.begin(),a.end(),b.begin()+1))return Z;
 if(b.size()+1==a.size()&&a[0]==0&&equal(b.begin(),b.end(),a.begin()+1))return Z;
 // Normalize complemented factors so (x+1)y = xy+y, preserving
 // exact linear cancellations through complements.
 bool ac=a[0]==0,bc=b[0]==0;
 if(ac||bc){E x=ac?enot(a):a,y=bc?enot(b):b;
  E p=eand(x,y);
  if(ac)p=exor(p,y);if(bc)p=exor(p,x);if(ac&&bc)p=exor(p,O);
  return p;
 }
 U x=id(a),y=id(b);if(x>y)swap(x,y);I key=(I(x)<<32)|y;
 auto [it,ins]=prodmap.emplace(key,atom+1);if(ins)atom++;
 return {it->second};
}
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nr=r4(p+28);assert(nq==889||nq==900);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<E> qu(nq,Z);for(U q=0;q<840;q++)qu[q]=fresh();
 // Per unknown branch, analyze taken path; on exit merge every modified
 // wire conservatively. Lazy snapshot stores original values only on first write.
 vector<unordered_map<U,E>> stack;
 I drop=0,lin=0,total=0;
 ofstream out(argv[2]);out<<"idx\topcode\ta\tb\tc\tcond_plus1\tkind\ta_size\tb_size\tc_size\n";
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U bit=0,cond=0;if(op&64)bit=next(8);if(op&128)cond=next(9)+1;
  U base=op&127;for(U k=0;k<arity;k++)assert(q[k]<nq);
  if(op==129){stack.emplace_back();continue;}
  auto put=[&](U i,E v){if(qu[i]==v)return;if(!stack.empty())stack.back().try_emplace(i,qu[i]);qu[i]=cond?fresh():move(v);};
  if(op==1){assert(!stack.empty());auto old=move(stack.back());stack.pop_back();for(auto &[i,v]:old)if(qu[i]!=v){if(!stack.empty())stack.back().try_emplace(i,v);qu[i]=fresh();}continue;}
  U a=q[0],b=q[1],c=q[2];
  if(base==49||base==48){
   total++;
   E x=eand(qu[a],qu[b]);
   bool zero=x.empty()||(base==48&&eand(x,qu[c]).empty());
   bool linear=qu[a]==O||qu[b]==O||qu[a]==qu[b]||(base==48&&(qu[c]==O||qu[a]==qu[c]||qu[b]==qu[c]));
   if(zero||linear){
    out<<t<<"\t"<<op<<"\t"<<a<<"\t"<<b<<"\t"<<c<<"\t"<<cond<<"\t"<<(zero?"drop":"linear")<<"\t"<<qu[a].size()<<"\t"<<qu[b].size()<<"\t"<<qu[c].size()<<"\n";
    if(zero)drop++;else lin++;
   }
  }
  switch(base){
   case 0:case 6:case 16:case 32:case 48:break;
   case 17:put(a,enot(qu[a]));break;
   case 18:put(a,Z);break;
   case 33:put(b,exor(qu[b],qu[a]));break;
   case 34:{E x=qu[b],y=qu[a];put(a,x);put(b,y);break;}
   case 49:put(c,exor(qu[c],eand(qu[a],qu[b])));break;
   case 50:{E x=eand(qu[a],exor(qu[b],qu[c]));E y=exor(qu[b],x),z=exor(qu[c],x);put(b,y);put(c,z);break;}
   case 80:put(a,Z);break;
   case 64:case 65:case 66:break;
   default:cerr<<"unknown "<<op<<"\n";return 2;
  }
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);assert(stack.empty());
 cout<<"ops "<<len[1]<<" T scanned "<<total<<" drop "<<drop<<" linear "<<lin<<" static T saved "<<drop+lin<<" nonlinear_atoms "<<prodmap.size()<<" expr_ids "<<token.size()<<" total_atoms "<<atom<<"\n";
}
