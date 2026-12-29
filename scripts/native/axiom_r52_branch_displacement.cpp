// R52 branchwise signed displacement of one omitted product through the
// full native KMB stream, including HMR phase and conditional operations.
// Exact opaque symbol relations may refuse valid identities; no sampling.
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

// Full branchwise difference, not a basis sample. Delta is XOR of exact
// conservative opaque functions on the original input and measurement record.
struct D{W start,end;array<int,3>a,b;V p,phase;unordered_map<int,V> delta;int status=0;};
using M=bitset<256>;
static V difference(const V&a,const V&b,const V&da,const V&db){
 return xorf(xorf(stable_prod(a,db),stable_prod(b,da)),stable_prod(da,db));
}
int main(int argc,char**argv){
 try{
 if(argc!=4)throw runtime_error("SOURCE DUP_LOG OUTPUT");
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))throw runtime_error("source");
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)throw runtime_error("mmap");
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 if(nq>=1024)throw runtime_error("qubit count");
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)throw runtime_error("register");auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,known=0,probe=0,proved=0,zeros=0,linear=0,nontrivial=0;ofstream out(argv[3]);
 ifstream f(argv[2]);vector<D>d;string line;
 while(getline(f,line)){if(line.rfind("DUP ",0))continue;istringstream x(line.substr(4));D p;
 if(!(x>>p.start>>p.end>>p.a[0]>>p.a[1]>>p.a[2]>>p.b[0]>>p.b[1]>>p.b[2]))throw runtime_error("dup parse");d.push_back(move(p));}
 if(d.empty()||d.size()>256)throw runtime_error("pair count");
 vector<pair<W,pair<int,bool>>> edges;
 for(int j=0;j<(int)d.size();j++){edges.push_back({d[j].start,{j,true}});edges.push_back({d[j].end,{j,false}});}
 sort(edges.begin(),edges.end());vector<M> live(nq);size_t ei=0;W checks=0,phase_nonzero=0,delta_nonuniform=0,endpoint_mismatch=0,admitted=0;
 auto get=[&](int j,int q)->V{auto it=d[j].delta.find(q);return it==d[j].delta.end()?V{}:it->second;};
 auto set=[&](int j,int q,V x){if(x.zero()){d[j].delta.erase(q);live[q].reset(j);}else{d[j].delta[q]=x;live[q].set(j);}};

 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)throw runtime_error("scope");guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};

  V measure;if(base==80)measure=atom();
  size_t ep=ei;while(ep<edges.size()&&edges[ep].first==i)ep++;
  for(size_t p=ei;p<ep;p++)if(!edges[p].second.second){int j=edges[p].second.first;auto&x=d[j];
   if(o!=49||guards.size()!=1||!equal(x.b.begin(),x.b.end(),q))throw runtime_error("second endpoint");
   V current=stable_prod(v[q[0]],v[q[1]]);
   bool uniform=true;for(auto&[w,t]:x.delta)if(!(t==x.p)||w==q[0]||w==q[1])uniform=false;
   bool eq=(current==x.p)&&!current.zero();
   if(!eq)endpoint_mismatch++;if(!uniform)delta_nonuniform++;if(!x.phase.zero())phase_nonzero++;
   cerr<<"endpoint "<<x.start<<" "<<x.end<<" equal "<<eq<<" uniform "<<uniform<<" phase_zero "<<x.phase.zero()<<" delta_size "<<x.delta.size()<<" phase_terms "<<int(x.phase.n)<<"\n";
   if(eq&&uniform&&x.phase.zero()){
    bitset<1024> dest;for(auto&[w,t]:x.delta)dest.set(w);dest.flip(q[2]);
    out<<x.start<<" "<<x.end<<" "<<q[0]<<" "<<q[1]<<" "<<dest.count();for(int w=0;w<nq;w++)if(dest[w])out<<" "<<w;out<<"\n";admitted++;
   }
   for(auto&[w,t]:x.delta)live[w].reset(j);
   x.delta.clear();x.status=2;
  }
  M affected;
  for(int z=0;z<k;z++)affected|=live[q[z]];
  for(size_t j=affected._Find_first();j<affected.size();j=affected._Find_next(j)){
   checks++;auto&x=d[j];if(x.status!=1)throw runtime_error("active delta");
   V da=k?get(j,q[0]):V{},db=k>1?get(j,q[1]):V{},dc=k>2?get(j,q[2]):V{};
   auto togdelta=[&](int w,V val){set(j,w,xorf(get(j,w),andf(guard,val)));};
   auto phaseadd=[&](const V&v){x.phase=xorf(x.phase,andf(guard,v));};
   switch(base){
    case 16:phaseadd(da);break;
    case 32:phaseadd(difference(v[q[0]],v[q[1]],da,db));break;
    case 48:{V ab=stable_prod(v[q[0]],v[q[1]]),dab=difference(v[q[0]],v[q[1]],da,db);
             phaseadd(difference(ab,v[q[2]],dab,dc));break;}
    case 17:break;
    case 33:togdelta(q[1],da);break;
    case 49:togdelta(q[2],difference(v[q[0]],v[q[1]],da,db));break;
    case 34:{V d=xorf(da,db);togdelta(q[0],d);togdelta(q[1],d);break;}
    case 50:{V d=difference(v[q[0]],xorf(v[q[1]],v[q[2]]),da,xorf(db,dc));togdelta(q[1],d);togdelta(q[2],d);break;}
    case 80:phaseadd(stable_prod(measure,da));togdelta(q[0],da);break;
    default:throw runtime_error("delta opcode");
   }
  }
  for(size_t p=ei;p<ep;p++)if(edges[p].second.second){int j=edges[p].second.first;auto&x=d[j];
   if(o!=49||guards.size()!=1||!equal(x.a.begin(),x.a.end(),q))throw runtime_error("first endpoint");
   x.p=stable_prod(v[q[0]],v[q[1]]);x.status=1;set(j,q[2],x.p);
  }
  ei=ep;
  switch(base){
  case 17:tog(q[0],ONE());break;
  case 18:tog(q[0],v[q[0]]);break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],stable_prod(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
  case 80:tog(q[0],v[q[0]]);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],measure)));break;
  case 64:bits[bit]=xorf(bits[bit],andf(guard,bits[bit]));break;
  case 65:bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],ONE())));break;
  case 66:bits[bit]=xorf(bits[bit],guard);break;
  case 0:case 16:case 32:case 48:break;
  default:throw runtime_error("opcode");
  }
  if(i && i%20000000==0)cerr<<"progress "<<i<<" scanned="<<scanned<<" candidates="<<proved<<"\n";
 }
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])throw runtime_error("incomplete replay");
 if(ei!=edges.size())throw runtime_error("missed endpoints");
 cerr<<"delta_checks="<<checks<<" admitted="<<admitted<<" phase_nonzero="<<phase_nonzero<<" delta_nonuniform="<<delta_nonuniform<<" endpoint_mismatch="<<endpoint_mismatch<<"\n";
 cerr<<"scanned="<<scanned<<" old_product="<<known<<" queries="<<probe<<" proven="<<proved<<" zeros="<<zeros<<" linear="<<linear<<" nontrivial="<<nontrivial<<" symbols="<<nextid<<" cache_hits="<<hits<<" cache_misses="<<misses<<" overflow="<<overflowed<<" retained_product_hits="<<retained_hits<<" retained_product_keys="<<retained_products.size()<<"\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}
}
