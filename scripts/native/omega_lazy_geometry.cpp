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
 struct I{W start,end;string kind;vector<W> prefix;bool active=true;};vector<vector<I>> spans(nq);ifstream lf(argv[2]);int q;W a,b;string kind;while(lf>>q>>a>>b>>kind){if(q<0||q>=nq||fixed[q]||a>=b||b>n[1])return 8;spans[q].push_back({a,b,kind});}if(!lf.eof())return 8;for(auto&ss:spans){sort(ss.begin(),ss.end(),[](auto&x,auto&y){return x.start<y.start;});for(size_t j=1;j<ss.size();j++)if(ss[j-1].end>ss[j].start)return 8;}
 vector<size_t> ix(nq);W c3=0,c2=0,c1=0,cbit=0,ccond=0,attempt=0,accepted=0,saved=0,materializations=0;
 using Row=vector<uint32_t>;struct B{Row row; vector<uint64_t> witness;};using Basis=unordered_map<uint32_t,B>;
 const int blocks=(nq+1+63)/64;auto reduce=[&](Basis&basis,Row&row,vector<uint64_t>&w){while(!row.empty()){auto it=basis.find(row.back());if(it==basis.end())break;Row tmp;set_symmetric_difference(row.begin(),row.end(),it->second.row.begin(),it->second.row.end(),back_inserter(tmp));row.swap(tmp);for(int j=0;j<blocks;j++)w[j]^=it->second.witness[j];}};
 auto witness=[&](int target){Basis basis;auto add=[&](int q,const V&val){Row row(val.a.begin(),val.a.begin()+val.n);vector<uint64_t>w(blocks);w[q/64]|=1ull<<(q%64);reduce(basis,row,w);if(!row.empty()){auto key=row.back();basis.emplace(key,B{move(row),move(w)});}};add(nq,ONE());for(int q=0;q<nq;q++)if(q!=target&&!fixed[q])add(q,v[q]);Row row(v[target].a.begin(),v[target].a.begin()+v[target].n);vector<uint64_t>w(blocks);reduce(basis,row,w);if(!row.empty()){for(int q=0;q<nq;q++)if(fixed[q])add(q,v[q]);reduce(basis,row,w);}if(!row.empty())return vector<int>{-1};vector<int>out;for(int q=0;q<=nq;q++)if((w[q/64]>>(q%64))&1)out.push_back(q);
 // Recheck the relation by direct GF(2) symmetric difference, not via the pivot state.
 Row check(v[target].a.begin(),v[target].a.begin()+v[target].n);for(int s:out){V z=s==nq?ONE():v[s];Row tmp;set_symmetric_difference(check.begin(),check.end(),z.a.begin(),z.a.begin()+z.n,back_inserter(tmp));check.swap(tmp);}if(!check.empty())throw runtime_error("invalid relation");return out;};
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)return 5;guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};
  for(int j=0;j<k;j++){int w=q[j];if(w<0||w>=nq)return 4;if(fixed[w])continue;auto&ss=spans[w];auto &p=ix[w];while(p<ss.size()&&ss[p].end<=i)p++;if(p>=ss.size()||ss[p].start>i)return 8;auto&z=ss[p];if(!z.active)continue;if(i==z.start&&!v[w].zero())return 9;
   if(guards.size()==1&&i+1<z.end&&((o==33&&j==1&&q[0]!=w)||(o==17&&j==0))){z.prefix.push_back(i);continue;}z.active=false;if(z.prefix.empty())continue;attempt++;auto ws=witness(w);if(!ws.empty()&&ws[0]==-1)continue;if(ws.size()>z.prefix.size())continue;accepted++;saved+=z.prefix.size()-ws.size();materializations+=ws.size();cout<<w<<'\t'<<z.start<<'\t'<<z.end<<'\t'<<i<<'\t'<<ws.size();for(int x:ws)cout<<'\t'<<x;cout<<'\t'<<z.prefix.size();for(W x:z.prefix)cout<<'\t'<<x;cout<<'\n';
  }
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

 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])return 7;
 cerr<<"attempts="<<attempt<<" accepted="<<accepted<<" saved="<<saved<<" materializations="<<materializations<<"\n";return 0;
}
