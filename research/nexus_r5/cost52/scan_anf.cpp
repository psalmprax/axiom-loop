#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
constexpr int TERMS=8,DEG=4;
struct M{
 array<U,DEG> a{};uint8_t n=0;
 bool operator==(const M&b)const{return n==b.n&&equal(a.begin(),a.begin()+n,b.a.begin());}
 bool operator<(const M&b)const{return lexicographical_compare(a.begin(),a.begin()+n,b.a.begin(),b.a.begin()+b.n);}
};
struct E{
 array<M,TERMS>a{};uint8_t n=0;
 bool operator==(const E&b)const{return n==b.n&&equal(a.begin(),a.begin()+n,b.a.begin());}
};
U seq=1;I erasedxor=0,erasedprod=0,eraseddegree=0;
E one(){E e;e.n=1;return e;}
E fresh(){assert(seq<UINT_MAX);E e;e.n=1;e.a[0].n=1;e.a[0].a[0]=seq++;return e;}
const E ONE=one();
E xx(const E&a,const E&b){E c;int i=0,j=0;
 while(i<a.n||j<b.n){
  if(i<a.n&&j<b.n&&a.a[i]==b.a[j]){i++;j++;continue;}
  if(c.n==TERMS){erasedxor++;return fresh();}
  c.a[c.n++]=(j==b.n||(i<a.n&&a.a[i]<b.a[j]))?a.a[i++]:b.a[j++];
 }
 return c;
}
bool merge(const M&a,const M&b,M&c){
 int i=0,j=0;while(i<a.n||j<b.n){
  U v;if(i<a.n&&j<b.n&&a.a[i]==b.a[j]){v=a.a[i];i++;j++;}
  else v=(j==b.n||(i<a.n&&a.a[i]<b.a[j]))?a.a[i++]:b.a[j++];
  if(c.n==DEG)return false;c.a[c.n++]=v;
 }return true;
}
E aa(const E&a,const E&b){
 if(!a.n||!b.n)return E{};
 if(a==ONE)return b;if(b==ONE)return a;if(a==b)return a;
 array<M,TERMS*TERMS> terms{};int n=0;
 for(int i=0;i<a.n;i++)for(int j=0;j<b.n;j++){
  if(!merge(a.a[i],b.a[j],terms[n])){eraseddegree++;return fresh();}
  n++;
 }
 sort(terms.begin(),terms.begin()+n);E c;
 for(int i=0;i<n;){int j=i+1;while(j<n&&terms[i]==terms[j])j++;if((j-i)%2){
   if(c.n==TERMS){erasedprod++;return fresh();}c.a[c.n++]=terms[i];
  }i=j;
 }
 return c;
}
I hash_e(const E&a){I h=0x9e3779b97f4a7c15ULL;for(int i=0;i<a.n;i++){const auto&m=a.a[i];h^=m.n+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2);for(int j=0;j<m.n;j++)h^=m.a[j]+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2);}return h;}
U r4(const unsigned char*p){U v;memcpy(&v,p,4);return v;}
I r8(const unsigned char*p){I v;memcpy(&v,p,8);return v;}
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nb=r4(p+24),nr=r4(p+28);assert(nq==889);
 vector<bool> fixed(nq,false),raw(nb,false);I pos=104;
 for(U i=0;i<nr;i++){assert(r8(p+pos)==0);I n=r8(p+pos+8);pos+=16;U l=r4(p+pos),c=r4(p+pos+4);string name((char*)p+pos+8,l);for(U j=0;j<c;j++){U a=r4(p+pos+8+l+4*j);if(name[0]=='S'){assert(a>>31);fixed[a&0x7fffffff]=true;}if(name[0]=='E'){assert(!(a>>31));raw[a]=true;}}pos+=n;}
 assert(count(fixed.begin(),fixed.end(),true)==840);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<E> q(nq),b(nb);unordered_map<I,U> wires;wires.reserve(10000);
 for(U i=0;i<nq;i++){if(fixed[i])q[i]=fresh();if(q[i].n)wires[hash_e(q[i])]=i;}
 for(U i=0;i<nb;i++)if(raw[i])b[i]=fresh();
 auto update=[&](U i,E e){q[i]=e;if(e.n){if(wires.size()>200000)wires.clear();wires[hash_e(e)]=i;}};
 vector<E> stack{ONE};ofstream out(argv[2]);out<<"op_index\told_opcode\tnew_base\told_a\told_b\told_t\tnew_a\tnew_b\tcondition\treason\n";
 I checked=0,wins=0,winzero=0,winlin=0,winreuse=0;
 auto write=[&](U t,U o,int newop,U *a,U na,U nb,U cond,string why){
  wins++;if(newop==0)winzero++;else if(why=="reuse_product")winreuse++;else winlin++;
  out<<t<<"\t"<<o<<"\t"<<newop<<"\t"<<a[0]<<"\t"<<a[1]<<"\t"<<a[2]<<"\t"<<na<<"\t"<<nb<<"\t"<<cond<<"\t"<<why<<"\n";
 };
 auto nonlin=[&](const E&a,const E&b,const E&g){return aa(g,aa(a,b));};
 for(U t=0;t<len[1];t++){
  U o=sec[1][t],arity=(o%64)/16;U a[3]{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}
  U bit=0,cond=0;if((o/64)%2)bit=next(8);if(o>=128)cond=next(9);
  U base=o%128;
  if(o==129){stack.push_back(aa(stack.back(),fresh()));continue;}if(o==1){assert(stack.size()>1);stack.pop_back();continue;}
  E g=stack.back();if(o>=128)g=aa(g,b[cond]);
  for(U i=0;i<arity;i++)assert(a[i]<nq);
  if(base==49||base==48||base==50){
    checked++;int repl=-1;U na=0,nb=0;string why;
    // Exact bounded ANF with fresh atoms on overflow. A matching expression
    // certifies identity over an overapproximation of actual basis states.
    if(!g.n){repl=0;why="guard_zero";}
    else if(base==49){
      E p=aa(q[a[0]],q[a[1]]),pg=aa(g,p);
      if(!pg.n){repl=0;why="zero_product";}
      else if(pg==g){repl=17;na=a[2];why="constant_product";}
      else for(U c:{a[0],a[1]})if(pg==aa(g,q[c])){repl=33;na=c;nb=a[2];why="linear_product";break;}
      if(repl<0){auto it=wires.find(hash_e(p));if(it!=wires.end()&&it->second!=a[2]&&q[it->second]==p){repl=33;na=it->second;nb=a[2];why="reuse_product";}}
    }else if(base==48){
      E abc=aa(g,aa(aa(q[a[0]],q[a[1]]),q[a[2]]));
      if(!abc.n){repl=0;why="zero_phase";}
      else for(int i=0;i<3&&repl<0;i++){
        U u=a[i],v=a[(i+1)%3];if(abc==nonlin(q[u],q[v],g)){repl=32;na=u;nb=v;why="quadratic_phase";}
      }
    }else{
      E pg=aa(g,q[a[0]]);
      if(!pg.n||!aa(pg,xx(q[a[1]],q[a[2]])).n){repl=0;why="zero_swap";}
      else if(pg==g){repl=34;na=a[1];nb=a[2];why="unconditional_swap";}
    }
    if(repl>=0)write(t,o,repl,a,na,nb,cond,why);
  }
  switch(base){
   case 0:case 6:case 16:case 32:case 48:break;
   case 17:update(a[0],xx(q[a[0]],g));break;
   case 18:update(a[0],aa(q[a[0]],xx(ONE,g)));break;
   case 33:update(a[1],xx(q[a[1]],aa(g,q[a[0]])));break;
   case 34:{E d=aa(g,xx(q[a[0]],q[a[1]]));auto l=xx(q[a[0]],d),r=xx(q[a[1]],d);update(a[0],l);update(a[1],r);break;}
   case 49:update(a[2],xx(q[a[2]],aa(g,aa(q[a[0]],q[a[1]]))));break;
   case 50:{E d=aa(g,aa(q[a[0]],xx(q[a[1]],q[a[2]])));auto l=xx(q[a[1]],d),r=xx(q[a[2]],d);update(a[1],l);update(a[2],r);break;}
   case 64:b[bit]=aa(b[bit],xx(ONE,g));break;
   case 65:b[bit]=xx(b[bit],aa(g,xx(b[bit],ONE)));break;
   case 66:b[bit]=xx(b[bit],g);break;
   case 80:update(a[0],aa(q[a[0]],xx(ONE,g)));b[bit]=xx(b[bit],aa(g,xx(b[bit],fresh())));break;
   default:cerr<<"unknown opcode "<<o<<" at "<<t<<"\n";return 2;
  }
 }
 assert(stack.size()==1);for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"instructions "<<len[1]<<" nonlinears_checked "<<checked<<" proposed "<<wins<<" zero "<<winzero<<" linear "<<winlin<<" product_reuse "<<winreuse<<" erasedxor "<<erasedxor<<" erasedprod "<<erasedprod<<" eraseddegree "<<eraseddegree<<" atoms "<<seq<<"\n";
}
