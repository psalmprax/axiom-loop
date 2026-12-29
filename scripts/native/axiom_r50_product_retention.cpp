// R50: exact duplicate-product retention across untouched zero hosts.
// Pinned opaque-XOR propagation is sound: unknown/evicted terms only
// lose precision. No fingerprint equality is used.
// A hosted pair is a proposal; a separate emitter must preserve measurement phase.
#define main archived_arity
#include "omega_exact_arity_pinned.cpp"
#undef main
using I=uint32_t;
struct VH{size_t operator()(const V&v)const{return hashv(v);}};
struct Prior{W at;int a,b,t;};
int main(int argc,char**argv){
 try{
 if(argc!=4)throw runtime_error("SOURCE TYPED_WINDOWS OUTPUT");
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))throw runtime_error("source");
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)throw runtime_error("mmap");
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 if(nq>=1024)throw runtime_error("qubit count");
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)throw runtime_error("register");auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,duplicate=0,proved=0;
 vector<vector<pair<W,W>>> zero(nq);ifstream zin(argv[2]);int q0,type;W st0,en0;
 while(zin>>q0>>st0>>en0>>type)if(type==1)zero.at(q0).emplace_back(st0,en0);
 for(auto&z:zero)sort(z.begin(),z.end());
 vector<size_t>zi(nq);vector<W>last(nq,UINT64_MAX);vector<W>busy(nq,0);
 unordered_map<V,Prior,VH> previous;previous.reserve(350000);ofstream out(argv[3]);
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)throw runtime_error("scope");guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};
  if(base==49&&o==49&&guards.size()==1){
   scanned++;V p=andf(v[q[0]],v[q[1]]);
   if(!p.zero()&&!p.one()&&!(p==v[q[0]])&&!(p==v[q[1]])){
    auto it=previous.find(p);if(it!=previous.end()){
     duplicate++;auto f=it->second;cerr<<"DUP "<<f.at<<" "<<i<<" "<<f.a<<" "<<f.b<<" "<<f.t<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<"\n";
     for(int h=0;h<nq;h++){
      if(h==q[0]||h==q[1]||h==q[2]||h==f.a||h==f.b||h==f.t)continue;
      if(fixed[h]||(last[h]!=UINT64_MAX&&last[h]>=f.at)||busy[h]>f.at)continue;
      auto&z=zero[h];auto&j=zi[h];while(j<z.size()&&z[j].second<=i)j++;
      if(j==z.size()||z[j].first>f.at||z[j].second<=i)continue;
      out<<f.at<<" "<<i<<" "<<h<<" "<<f.a<<" "<<f.b<<" "<<f.t<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<"\n";
      busy[h]=i+1;proved++;break;
     }
    }previous[p]={i,q[0],q[1],q[2]};
   }
  }
  for(int j=0;j<k;j++)last[q[j]]=i;
  switch(base){
  case 17:tog(q[0],ONE());break;
  case 18:tog(q[0],v[q[0]]);break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],andf(v[q[0]],v[q[1]]));break;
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
 cerr<<"scanned="<<scanned<<" duplicate="<<duplicate<<" hosted="<<proved<<"\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}
}
