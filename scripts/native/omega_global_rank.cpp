#define main omega_arity_entry
#include "omega_exact_arity.cpp"
#undef main
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 3;
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)return 4;auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 vector<W> pts;ifstream pf(argv[2]);W sample;while(pf>>sample)pts.push_back(sample);if(!pf.eof()||!is_sorted(pts.begin(),pts.end()))return 8;size_t pi=0;
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,proved=0,zeros=0;
 // Exact sparse GF(2) rank over symbolic coordinates (fresh opaque atoms are independent in this abstraction).
 using Row=vector<uint32_t>; using Basis=unordered_map<uint32_t,Row>;
 auto add=[&](Basis&basis,const V&value){Row row(value.a.begin(),value.a.begin()+value.n);while(!row.empty()){auto it=basis.find(row.back());if(it==basis.end()){basis.emplace(row.back(),move(row));return true;}Row tmp;set_symmetric_difference(row.begin(),row.end(),it->second.begin(),it->second.end(),back_inserter(tmp));row.swap(tmp);}return false;};
 auto probe=[&](W i){while(pi<pts.size()&&pts[pi]==i){Basis b;for(int q=0;q<nq;q++)if(!fixed[q])add(b,v[q]);int scratch=b.size();b.clear();for(int q=0;q<nq;q++)if(fixed[q])add(b,v[q]);int fixedrank=b.size();for(int q=0;q<nq;q++)if(!fixed[q])add(b,v[q]);cout<<i<<'\t'<<scratch<<'\t'<<fixedrank<<'\t'<<(int(b.size())-fixedrank)<<'\n';++pi;}};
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
  case 49:tog(q[2],andf(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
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
