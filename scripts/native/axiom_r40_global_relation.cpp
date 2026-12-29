// Full-prefix conservative symbolic relation discovery; no source mutation.
#define main omega_arity_entry
#include "omega_exact_arity.cpp"
#undef main
int main(int argc,char**argv){
 if(argc!=3&&argc!=4)return 1;bool distributed=argc==4;if(distributed&&string(argv[3])!="distribute")return 1;int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 3;
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)return 4;auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 struct Query{W pos;int q;};vector<Query> pts;ifstream pf(argv[2]);Query sample;
 while(pf>>sample.pos>>sample.q){if(sample.pos>n[1]||sample.q<0||sample.q>=nq)return 8;pts.push_back(sample);}
 if(!pf.eof()||!is_sorted(pts.begin(),pts.end(),[](auto a,auto b){return tie(a.pos,a.q)<tie(b.pos,b.q);}))return 8;size_t pi=0;
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,proved=0,zeros=0;
 using Row=vector<uint32_t>;using Mask=bitset<1024>;
 struct Equation{Row row;Mask mask;};
 using Basis=unordered_map<uint32_t,Equation>;
 auto sparse=[](const V&v){return Row(v.a.begin(),v.a.begin()+v.n);};
 auto xor_row=[](Row&a,const Row&b){Row t;set_symmetric_difference(a.begin(),a.end(),b.begin(),b.end(),back_inserter(t));a.swap(t);};
 auto solve=[&](const Basis&basis,Row row){Mask m;Row residual;
   while(!row.empty()){auto it=basis.find(row.back());if(it==basis.end()){residual.push_back(row.back());row.pop_back();continue;}xor_row(row,it->second.row);m^=it->second.mask;}
   reverse(residual.begin(),residual.end());return pair<Row,Mask>(residual,m);
 };
 auto add=[&](Basis&basis,const V&value,int id){
   Row row=sparse(value);Mask m;m.set(id);
   while(!row.empty()){auto it=basis.find(row.back());if(it==basis.end()){basis.emplace(row.back(),Equation{row,m});return;}xor_row(row,it->second.row);m^=it->second.mask;}
 };
 auto write_mask=[&](const Mask&m){cout<<' '<<m.count();for(int q=0;q<=nq;q++)if(m.test(q))cout<<' '<<q;};
 auto probe=[&](W i){while(pi<pts.size()&&pts[pi].pos==i){int q=pts[pi++].q;Basis b;add(b,ONE(),nq);
   for(int w=0;w<nq;w++)if(w!=q)add(b,v[w],w);
   auto [residual,lin]=solve(b,sparse(v[q]));
   vector<tuple<uint32_t,Mask,Mask>> products;bool ok=true;
   for(uint32_t id:residual){
     const auto&e=history[id&(history.size()-1)];
     if(e.id!=id||e.op!='*'){ok=false;break;}
     auto [a,ma]=solve(b,sparse(e.a));auto [c,mc]=solve(b,sparse(e.b));
     if(!a.empty()||!c.empty()||ma.none()||mc.none()){ok=false;break;}
     products.emplace_back(id,ma,mc);
   }
   cout<<i<<' '<<q<<' '<<(residual.empty()?"AFFINE":ok?"PRODUCT":"REFUSED")<<' '<<residual.size()<<' '<<b.size();
   if(ok){write_mask(lin);cout<<' '<<products.size();for(auto &[id,a,c]:products){cout<<' '<<id;write_mask(a);write_mask(c);}}
   cout<<'\n';
 }};
 auto product=[&](const V&a,const V&b){
   if(!distributed||a.zero()||b.zero()||a.one()||b.one()||a==b||int(a.n)*int(b.n)>36)return andf(a,b);
   // Exact distributivity over up to 36 products of opaque Boolean atoms.
   // Preserve the original expression as a sound fallback when term cap hits.
   set<uint32_t> terms;
   for(int i=0;i<a.n;i++)for(int j=0;j<b.n;j++){
     V x,y;x.n=y.n=1;x.a[0]=a.a[i];y.a[0]=b.a[j];V z=andf(x,y);
     for(int k=0;k<z.n;k++){auto it=terms.find(z.a[k]);if(it==terms.end())terms.insert(z.a[k]);else terms.erase(it);}
   }
   if(terms.size()>CAP)return andf(a,b);V z;z.n=terms.size();copy(terms.begin(),terms.end(),z.a.begin());return z;
 };
 for(W i=0;i<n[1];i++){
  probe(i);
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)return 5;guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};
  switch(base){
  case 17:tog(q[0],ONE());break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],product(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=distributed?andf(guard,product(v[q[0]],xorf(v[q[1]],v[q[2]]))):andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
  case 80:tog(q[0],v[q[0]]);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],atom())));break;
  case 64:bits[bit]=xorf(bits[bit],andf(guard,bits[bit]));break;
  case 65:bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],ONE())));break;
  case 66:bits[bit]=xorf(bits[bit],guard);break;
  case 0:case 16:case 32:case 48:break;
  default:return 6;
  }
 }
 probe(n[1]);if(pi!=pts.size())return 8;
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])return 7;
 cerr<<"exact arity reduction proof: scanned "<<scanned<<" proved "<<proved<<" zeros "<<zeros<<" absorption "<<absorbed<<" symbols "<<nextid<<" cache_hits "<<hits<<" cache_misses "<<misses<<" overflow "<<overflowed<<"\n";
}
