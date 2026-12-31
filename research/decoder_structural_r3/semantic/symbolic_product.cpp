#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
using E=vector<I>;
struct Read{
 const unsigned char*p;I size;U nq,nb,nr;array<const unsigned char*,12> sec{};array<I,12>len{},ix{};
 Read(const char*name){int fd=open(name,O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size=st.st_size;p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);nq=r4(p+20);nb=r4(p+24);nr=r4(p+28);I pos=104;for(U i=0;i<nr;i++){assert(r8(p+pos)==0);pos+=16+r8(p+pos+8);}while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}}
 U next(int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;}
};
struct Hash{size_t operator()(const E&e)const{I h=0x9e3779b97f4a7c15ull;for(I x:e){x=(x^(x>>30))*0xbf58476d1ce4e5b9ull;x=(x^(x>>27))*0x94d049bb133111ebull;h^=x^(x>>31);h=(h<<17)|(h>>47);h*=0x9e3779b97f4a7c15ull;}return h^e.size();}};
struct Sym{
 static constexpr size_t MAX=32;
 I atom=2,forgotten=0,products=0;unordered_map<E,I,Hash> memo;unordered_map<I,E> factors; // exact monomial decomposition retained while cached
 Sym(){memo.reserve(100000);}
 E fresh(){return {atom++};}
 E top(){forgotten++;return fresh();}
 E xor_(const E&a,const E&b){if(a.empty())return b;if(b.empty())return a;E z;z.reserve(min(MAX+1,a.size()+b.size()));set_symmetric_difference(a.begin(),a.end(),b.begin(),b.end(),back_inserter(z));if(z.size()>MAX)return top();return z;}
 E neg(const E&a){return xor_(a,E{1});}
 bool comp(const E&a,const E&b){if(a.size()+1==b.size()&&b[0]==1)return equal(a.begin(),a.end(),b.begin()+1);if(b.size()+1==a.size()&&a[0]==1)return equal(b.begin(),b.end(),a.begin()+1);return false;}
 I leafprod(I a,I b){
  if(a==1)return b;if(b==1||a==b)return a;
  auto ia=factors.find(a),ib=factors.find(b);E A=ia==factors.end()?E{a}:ia->second,B=ib==factors.end()?E{b}:ib->second;
  E k;set_union(A.begin(),A.end(),B.begin(),B.end(),back_inserter(k));
  if(k==A)return a;if(k==B)return b;
  if(k.size()>32){k={min(a,b),max(a,b)};} // product of two opaque atoms if too wide
  auto it=memo.find(k);if(it!=memo.end())return it->second;
  I t=atom++;if(memo.size()>=500000){memo.clear();factors.clear();}
  memo.emplace(k,t);factors.emplace(t,move(k));products++;return t;
 }
 E prod(const E&a,const E&b){
   if(a.empty()||b.empty()||comp(a,b))return {};
   if(a==b)return a;
   if(a==E{1})return b;if(b==E{1})return a;
   if(a.size()*b.size()>64)return top();
   E z;z.reserve(a.size()*b.size());for(I x:a)for(I y:b)z.push_back(leafprod(x,y));sort(z.begin(),z.end());E r;for(size_t i=0,j;i<z.size();i=j){j=i+1;while(j<z.size()&&z[j]==z[i])j++;if((j-i)%2)r.push_back(z[i]);}if(r.size()>MAX)return top();return r;
 }
};
// Each expression is exact symbolically in atomic Boolean functions; overflow forgets to
// a fresh atom, never merges two unknowns. Classical map keyed by entire exact vector.
int main(int argc,char**argv){
 Read r(argv[1]);Sym S;vector<E> Q(r.nq),B(r.nb),G{{1}};for(auto&q:Q)q=S.fresh();for(auto&b:B)b=S.fresh();
 unordered_map<E,set<U>,Hash> bmap; bmap.reserve(r.nb*2);for(U b=0;b<r.nb;b++)bmap[B[b]].insert(b);
 auto setb=[&](U b,E v){auto it=bmap.find(B[b]);assert(it!=bmap.end());it->second.erase(b);if(it->second.empty())bmap.erase(it);B[b]=move(v);bmap[B[b]].insert(b);};
 auto lit=[&](const E&e)->pair<int,bool>{auto it=bmap.find(e);if(it!=bmap.end())return {(int)*it->second.begin(),false};auto v=S.neg(e);it=bmap.find(v);if(it!=bmap.end())return {(int)*it->second.begin(),true};return {-1,false};};
 I cnt=0,deleted=0,cliff=0,guardcliff=0,negcliff=0,dead=0;map<string,I> reasons;ofstream out(argv[2]);
 // Replacement rows use old index, source op,a,b,c, condition and depth plus reason,new_op,new operands,literal bit, negation.
 for(I t=0;t<r.len[1];t++){
  U op=r.sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=r.next(7);else if(arity==2){q[0]=r.next(5);q[1]=r.next(6);}else if(arity==3){q[0]=r.next(2);q[1]=r.next(3);q[2]=r.next(4);}
  U bit=0,cond=0;if(op&64)bit=r.next(8);if(op&128)cond=r.next(9)+1;
  E g=G.back();if(cond)g=S.prod(g,B[cond-1]);
  U base=op&127;
  if(op==129){G.push_back(g);continue;}if(op==1){assert(G.size()>1);G.pop_back();continue;}
  auto emit=[&](string why,U newop,U a=0,U b=0,int cb=-1,bool neg=false){out<<t<<" "<<op<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<" "<<cond<<" "<<G.size()-1<<" "<<why<<" "<<newop<<" "<<a<<" "<<b<<" "<<cb<<" "<<neg<<"\n";reasons[why]++;if(!newop)deleted++;else if(cb>=0){guardcliff++;negcliff+=neg;}else cliff++;};
  if(base==48||base==49||base==50){
   cnt++;bool found=false;
   if(base==50){
    // Only zero/one, equal targets, literal-control swaps: all exact full-branch identities.
    if(g.empty()){emit("dead_guard",0);dead++;}
    else if(Q[q[0]].empty())emit("zero_control",0);
    else if(Q[q[0]]==E{1})emit("one_control",34,q[1],q[2]);
    else if(Q[q[1]]==Q[q[2]])emit("swap_equal",0);
    else if(S.prod(g,Q[q[0]]).empty())emit("guard_zero_control",0);
    else if(S.prod(g,S.neg(Q[q[0]])).empty())emit("guard_one_control",34,q[1],q[2]);
    else if(S.prod(g,S.xor_(Q[q[1]],Q[q[2]])).empty())emit("guard_swap_equal",0);
    else if(S.prod(S.prod(g,Q[q[0]]),S.xor_(Q[q[1]],Q[q[2]])).empty())emit("control_implies_swap_equal",0);
    else {auto[c,neg]=lit(Q[q[0]]);if(c>=0)emit("classical_control",34,q[1],q[2],c,neg);}
    E d=S.prod(S.prod(g,Q[q[0]]),S.xor_(Q[q[1]],Q[q[2]]));Q[q[1]]=S.xor_(Q[q[1]],d);Q[q[2]]=S.xor_(Q[q[2]],d);continue;
   }
   if(g.empty()){emit("dead_guard",0);dead++;found=true;}
   U limit=base==49?2:3;
   for(U j=0;j<limit&&!found;j++){
    if(Q[q[j]].empty()){emit("zero_control",0);found=true;break;}
    if(Q[q[j]]==E{1}){U a=q[(j+1)%3],b=q[(j+2)%3];if(base==49){a=q[1-j];b=q[2];}
      emit("one_control",base==49?33:32,a,b);found=true;break;}
   }
   for(U j=0;j<limit&&!found;j++)for(U k=j+1;k<limit&&!found;k++){
    if(S.comp(Q[q[j]],Q[q[k]])){emit("complement",0);found=true;}
    else if(Q[q[j]]==Q[q[k]]){U a=q[j],b=q[3-j-k];if(base==49)b=q[2];emit("equal_controls",base==49?33:32,a,b);found=true;}
   }
   // Direct product identities beyond equality: if g*a*b vanishes or equals
   // g*a or g*b, the active branch implements zero or a Clifford.
   for(U j=0;j<limit&&!found;j++)for(U k=j+1;k<limit&&!found;k++){
      E aa=S.prod(g,Q[q[j]]),bb=S.prod(g,Q[q[k]]);
      E pp=S.prod(aa,Q[q[k]]);
      U outq=base==49?q[2]:q[3-j-k],newop=base==49?33:32;
      if(pp.empty()){emit("exclusive_product",0);found=true;break;}
      if(pp==aa){emit("product_implies_left",newop,q[j],outq);found=true;break;}
      if(pp==bb){emit("product_implies_right",newop,q[k],outq);found=true;break;}
   }
   // Guard-restricted support tests: g*f=0 or g*(1+f)=0 exactly, so no weakening.
   if(g!=E{1})for(U j=0;j<limit&&!found;j++){
      E v=S.prod(g,Q[q[j]]),w=S.prod(g,S.neg(Q[q[j]]));
      if(v.empty()){emit("guard_zero_control",0);found=true;break;}
      if(w.empty()){U a=q[(j+1)%3],b=q[(j+2)%3];if(base==49){a=q[1-j];b=q[2];}
        emit("guard_one_control",base==49?33:32,a,b);found=true;break;}
   }
   for(U j=0;j<limit&&!found;j++)for(U k=j+1;k<limit&&!found;k++){
      E diff=S.xor_(Q[q[j]],Q[q[k]]);
      if(g!=E{1}){
       if(S.prod(g,diff).empty()){emit("guard_equal_controls",base==49?33:32,q[j],base==49?q[2]:q[3-j-k]);found=true;break;}
       if(S.prod(g,S.neg(diff)).empty()){emit("guard_complement",0);found=true;break;}
      }
      auto [c,neg]=lit(diff);if(c>=0){emit("classical_control_xor",base==49?33:32,q[j],base==49?q[2]:q[3-j-k],c,!neg);found=true;break;}
   }
   // Only activate if current classical bit value is exactly known equal/complement to a control.
   for(U j=0;j<limit&&!found;j++){
    auto [c,neg]=lit(Q[q[j]]);if(c<0)continue;
    U a=q[(j+1)%3],b=q[(j+2)%3];if(base==49){a=q[1-j];b=q[2];}
    emit("classical_control",base==49?33:32,a,b,c,neg);found=true;
   }
   if(base==49)Q[q[2]]=S.xor_(Q[q[2]],S.prod(g,S.prod(Q[q[0]],Q[q[1]])));
   continue;
  }
  switch(base){
  case 17:Q[q[0]]=S.xor_(Q[q[0]],g);break;
  case 18:Q[q[0]]=S.prod(Q[q[0]],S.neg(g));break;
  case 33:Q[q[1]]=S.xor_(Q[q[1]],S.prod(g,Q[q[0]]));break;
  case 34:{E d=S.prod(g,S.xor_(Q[q[0]],Q[q[1]]));Q[q[0]]=S.xor_(Q[q[0]],d);Q[q[1]]=S.xor_(Q[q[1]],d);break;}
  case 50:{E d=S.prod(S.prod(g,Q[q[0]]),S.xor_(Q[q[1]],Q[q[2]]));Q[q[1]]=S.xor_(Q[q[1]],d);Q[q[2]]=S.xor_(Q[q[2]],d);break;}
  case 64:setb(bit,S.prod(B[bit],S.neg(g)));break;
  case 65:setb(bit,S.xor_(B[bit],S.prod(g,S.neg(B[bit]))));break;
  case 66:setb(bit,S.xor_(B[bit],g));break;
  case 80:{E m=S.fresh();setb(bit,S.xor_(B[bit],S.prod(g,S.xor_(m,B[bit]))));Q[q[0]]=S.prod(Q[q[0]],S.neg(g));break;}
  case 0:case 6:case 16:case 32:break;
  default:cerr<<"unknown "<<op<<" at "<<t<<"\n";return 2;
  }
 }
 assert(G.size()==1);
 cout<<"width "<<r.nq<<" instructions "<<r.len[1]<<" nonlinear "<<cnt<<" deletions "<<deleted<<" clifford "<<cliff<<" guarded_clifford "<<guardcliff<<" negated "<<negcliff<<" dead "<<dead<<" atoms "<<S.atom<<" forgotten "<<S.forgotten<<" products "<<S.products<<"\n";
 for(auto [k,v]:reasons)cout<<k<<" "<<v<<"\n";
}
