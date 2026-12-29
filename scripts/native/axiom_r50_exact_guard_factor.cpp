// R50 exact classical implication extraction from quantum products.
// Adding a condition is valid only when a current classical bit is a
// necessary factor of a gate control, on every computational-basis branch.
// No mask statistics or verifier inputs are used to choose the guard.
#define main archived_arity
#include "omega_exact_arity_pinned.cpp"
#undef main
using I=uint32_t;
struct VH{size_t operator()(const V&v)const{return hashv(v);}};
using Factors=set<V>;
Factors intersect(const Factors&a,const Factors&b){Factors o;set_intersection(a.begin(),a.end(),b.begin(),b.end(),inserter(o,o.end()));return o;}
Factors factors(const V&x,int depth=3){
 if(x.zero()||x.one())return {};
 Factors f{x};if(!depth)return f;
 if(x.n==1){
  const auto&e=history[x.a[0]&(history.size()-1)];
  if(e.id==x.a[0]&&e.op=='*'){
    auto a=factors(e.a,depth-1),b=factors(e.b,depth-1);f.insert(a.begin(),a.end());f.insert(b.begin(),b.end());
  }
 }else{
   Factors both;bool first=true;
   for(int i=0;i<x.n;i++){V term;term.n=1;term.a[0]=x.a[i];auto t=factors(term,depth-1);if(first){both=move(t);first=false;}else both=intersect(both,t);if(both.empty())break;}
   f.insert(both.begin(),both.end());
 }
 return f;
}
int main(int argc,char**argv){
 try{
 if(argc!=3)throw runtime_error("SOURCE OUTPUT");
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))throw runtime_error("source");
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)throw runtime_error("mmap");
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)throw runtime_error("register");auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w>>31)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 unordered_map<V,int,VH>bit_index;bit_index.reserve(nb*2);
 auto index=[&](int i){if(!bits[i].zero()&&!bits[i].one())bit_index[bits[i]]=i;};
 auto erase_index=[&](int i){auto it=bit_index.find(bits[i]);if(it!=bit_index.end()&&it->second==i)bit_index.erase(it);};
 for(int i=0;i<nb;i++)index(i);
 auto find_bit=[&](const V&val)->int{
   auto it=bit_index.find(val);if(it==bit_index.end()||!(bits[it->second]==val))return -1;return it->second;
 };
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,proved=0,neg=0,already=0,with_guard=0;ofstream out(argv[2]);
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)throw runtime_error("scope");guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};
  if((base==49||base==48||base==50)&&!guard.zero()){
   scanned++;Factors f;int nctrl=base==48?3:base==50?1:2;
   for(int j=0;j<nctrl;j++){auto ff=factors(v[q[j]]);f.insert(ff.begin(),ff.end());}
   vector<pair<int,int>>opts;
   for(const auto&a:f){
    if(a.zero()||a.one())continue;
    int pos=find_bit(a),negative=find_bit(xorf(a,ONE()));
    if(pos<0&&negative<0)continue;
    if(contains_factor(guard,a)||guard==a||andf(guard,a)==guard){already++;continue;}
    if(pos>=0)opts.emplace_back(0,pos);else opts.emplace_back(1,negative);
   }
   if(!opts.empty()){
    sort(opts.begin(),opts.end());auto[bneg,bid]=opts[0];out<<i<<" "<<o<<" "<<bid<<" "<<bneg<<"\n";
    proved++;neg+=bneg;with_guard+=!guard.one();
   }
  }
  switch(base){
  case 17:tog(q[0],ONE());break;
  case 18:tog(q[0],v[q[0]]);break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],andf(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
  case 80:erase_index(bit);tog(q[0],v[q[0]]);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],atom())));index(bit);break;
  case 64:erase_index(bit);bits[bit]=xorf(bits[bit],andf(guard,bits[bit]));index(bit);break;
  case 65:erase_index(bit);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],ONE())));index(bit);break;
  case 66:erase_index(bit);bits[bit]=xorf(bits[bit],guard);index(bit);break;
  case 0:case 16:case 32:case 48:break;
  default:throw runtime_error("opcode");
  }
  if(i && i%20000000==0)cerr<<"progress "<<i<<" scanned="<<scanned<<" proven="<<proved<<"\n";
 }
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])throw runtime_error("incomplete replay");
 cerr<<"scanned="<<scanned<<" proven="<<proved<<" negative="<<neg<<" existing_guard="<<with_guard<<" already_implied="<<already<<"\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}
}
