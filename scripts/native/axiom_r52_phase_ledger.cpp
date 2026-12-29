// R52 exact branchwise phase polynomial ledger. Opaque symbols are
// conservative; all algebraic identities use full operand equality.
#define main archived_arity
#include "omega_exact_arity_pinned.cpp"
#undef main
using I=uint32_t;
using Mask=bitset<1024>;
using Row=vector<uint32_t>;
static V product2(const V&a,const V&b){
 if(a.zero()||b.zero()||a.one()||b.one()||a==b||complements(a,b)||
    contains_factor(a,b)||contains_factor(b,a))return andf(a,b);
 bool ca=a.n&&a.a[0]==1,cb=b.n&&b.a[0]==1;
 V x=ca?xorf(a,ONE()):a,y=cb?xorf(b,ONE()):b;
 V z=xorf(x,y);
 array<V,3>forms{x,y,z};sort(forms.begin(),forms.end());
 V p=andf(forms[0],forms[1]);
 if((forms[0]==z||forms[1]==z)){
   // x*(x+y)=x*y+x; y*(x+y)=x*y+y.
   V other=forms[0]==z?forms[1]:forms[0];p=xorf(p,other);
 }
 if(ca)p=xorf(p,y);if(cb)p=xorf(p,x);if(ca&&cb)p=xorf(p,ONE());
 return p;
}
static V prod(const V&a,const V&b){
 if(a.zero()||b.zero()||a.one()||b.one()||a==b||complements(a,b))return andf(a,b);
 if(int(a.n)*int(b.n)<=36){
  set<uint32_t>s;
  for(int i=0;i<a.n;i++)for(int j=0;j<b.n;j++){
   V x,y;x.n=y.n=1;x.a[0]=a.a[i];y.a[0]=b.a[j];
   auto z=product2(x,y);
   for(int k=0;k<z.n;k++){auto it=s.find(z.a[k]);if(it==s.end())s.insert(z.a[k]);else s.erase(it);}
  }
  if(s.size()<=CAP){V z;z.n=s.size();copy(s.begin(),s.end(),z.a.begin());return z;}
 }
 return product2(a,b);
}
// Preserve exact costed-product identities across ordinary cache eviction.
struct PairVal {V a,b;bool operator==(const PairVal&o)const{return a==o.a&&b==o.b;}};
struct PH {size_t operator()(const PairVal&p)const{return hashv(p.a)^mix(hashv(p.b));}};
static unordered_map<PairVal,V,PH> retained_products;
static W retained_hits=0;
static V stable_prod(V a,V b){if(b<a)swap(a,b);PairVal key{a,b};auto it=retained_products.find(key);if(it!=retained_products.end()){retained_hits++;return it->second;}V p=prod(a,b);retained_products.emplace(move(key),p);return p;}

// Canonical Boolean phase monomials. Bounded distribution may only hide
// identities, since a whole exact factor tuple is retained when too large.
using Factors=vector<V>;
struct FH{size_t operator()(const Factors&v)const{W h=0;for(auto&f:v)h=mix(h^hashv(f));return h;}};
static unordered_map<Factors,uint32_t,FH> phase_atoms;
static uint32_t nth=0;
static uint32_t intern(Factors f){
 sort(f.begin(),f.end());f.erase(unique(f.begin(),f.end()),f.end());
 f.erase(remove_if(f.begin(),f.end(),[](auto&x){return x.one();}),f.end());
 auto it=phase_atoms.find(f);if(it!=phase_atoms.end())return it->second;
 auto id=++nth;phase_atoms.emplace(move(f),id);return id;
}
static vector<uint32_t> phase(Factors f){
 for(auto&x:f)if(x.zero())return {};
 sort(f.begin(),f.end());f.erase(unique(f.begin(),f.end()),f.end());
 for(size_t i=0;i<f.size();i++)for(size_t j=0;j<i;j++)if(complements(f[i],f[j]))return {};
 size_t n=1;for(auto&x:f){n*=x.n;if(n>128)break;}
 if(n>128)return {intern(move(f))};
 set<uint32_t> p;Factors chosen;
 auto rec=[&](auto&&self,size_t d)->void{
  if(d==f.size()){auto id=intern(chosen);if(!p.erase(id))p.insert(id);return;}
  for(size_t j=0;j<f[d].n;j++){V x;x.n=1;x.a[0]=f[d].a[j];chosen.push_back(x);self(self,d+1);chosen.pop_back();}
 };
 rec(rec,0);return {p.begin(),p.end()};
}
int main(int argc,char**argv){
 try{
 if(argc!=3)throw runtime_error("SOURCE OUTPUT");
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))throw runtime_error("source");
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)throw runtime_error("mmap");
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 if(nq>=1024)throw runtime_error("qubit count");
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)throw runtime_error("register");auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,known=0,probe=0,proved=0,zeros=0,linear=0,nontrivial=0;ofstream out(argv[2]);
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)throw runtime_error("scope");guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};

  if(base==16||base==32||base==48||base==0){
   Factors f{guard};for(int j=0;j<k;j++)f.push_back(v[q[j]]);
   auto terms=phase(move(f));
   out<<i<<" "<<o<<" "<<terms.size();for(auto a:terms)out<<" "<<a;out<<"\n";
   scanned++;if(base==48)known++;
  }
  switch(base){
  case 17:tog(q[0],ONE());break;
  case 18:tog(q[0],v[q[0]]);break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],stable_prod(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
  case 80:tog(q[0],v[q[0]]);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],atom())));break;
  case 64:bits[bit]=xorf(bits[bit],andf(guard,bits[bit]));break;
  case 65:bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],ONE())));break;
  case 66:bits[bit]=xorf(bits[bit],guard);break;
  case 0:case 16:case 32:case 48:break;
  default:throw runtime_error("opcode");
  }
  if(i && i%20000000==0)cerr<<"progress "<<i<<" scanned="<<scanned<<" candidates="<<proved<<"\n";
 }
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])throw runtime_error("incomplete replay");
 cerr<<"phase_events="<<scanned<<" costed_phase="<<known<<" queries="<<probe<<" proven="<<proved<<" zeros="<<zeros<<" linear="<<linear<<" nontrivial="<<nontrivial<<" symbols="<<nextid<<" cache_hits="<<hits<<" cache_misses="<<misses<<" overflow="<<overflowed<<" phase_atoms="<<nth<<" retained_product_hits="<<retained_hits<<" retained_product_keys="<<retained_products.size()<<"\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}
}
