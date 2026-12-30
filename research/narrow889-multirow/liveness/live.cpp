#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
struct E{array<I,8>a{};uint8_t n=0;bool operator==(const E&b)const{return n==b.n&&equal(a.begin(),a.begin()+n,b.a.begin());}bool operator<(const E&b)const{return lexicographical_compare(a.begin(),a.begin()+n,b.a.begin(),b.a.begin()+b.n);}};
struct Key{E a,b;bool operator==(const Key&k)const{return a==k.a&&b==k.b;}};
struct Hash{size_t operator()(const Key&k)const{I h=0x9e3779b97f4a7c15ULL;for(const E*e:{&k.a,&k.b}){h^=e->n+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2);for(int i=0;i<e->n;i++)h^=e->a[i]+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2);}return h;}};
I seq=2;E atom(I a){E x;x.n=1;x.a[0]=a;return x;}E one=atom(1);E fresh(){return atom(seq++);}
unordered_map<Key,I,Hash> ands;
I forgotten=0,andflush=0;int mode=1;
E xx(E a,E b){
 E c;int i=0,j=0;
 while(i<a.n||j<b.n){
  if(i<a.n&&j<b.n&&a.a[i]==b.a[j]){i++;j++;continue;}
  I x=(j==b.n||(i<a.n&&a.a[i]<b.a[j]))?a.a[i++]:b.a[j++];
  if(c.n==8){forgotten++;return fresh();}c.a[c.n++]=x;
 }return c;
}
E aa(const E&a,const E&b){
 if(!a.n||!b.n)return E{};if(a==one)return b;if(b==one)return a;if(a==b)return a;
 if(!mode)return fresh();
 Key k= b<a?Key{b,a}:Key{a,b};auto j=ands.find(k);if(j!=ands.end())return atom(j->second);
 if(ands.size()>200000){ands.clear();andflush++;}I x=seq++;ands.emplace(k,x);return atom(x);
}
U read4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I read8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
struct Seg{U q,start,end;};
int main(int argc,char**argv){
 if(argc<3)return 1;mode=argc>=4?atoi(argv[3]):1;string path=argv[1],out=argv[2];
 int fd=open(path.c_str(),O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=read4(p+20),nb=read4(p+24),nr=read4(p+28);assert(nq==889);
 vector<bool> fixed(nq,false),raw(nb,false);I pos=104;
 for(U i=0;i<nr;i++){assert(read8(p+pos)==0);I n=read8(p+pos+8);pos+=16;U l=read4(p+pos),c=read4(p+pos+4);string name((char*)p+pos+8,l);for(U j=0;j<c;j++){U a=read4(p+pos+8+l+4*j);if(name[0]=='S'){assert(a>>31);fixed[a&0x7fffffff]=true;}if(name[0]=='E'){assert(!(a>>31));raw[a]=true;}}pos+=n;}
 int pins=count(fixed.begin(),fixed.end(),true);assert(pins==840);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=read8(p+pos),n=read8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=read4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<E> q(nq),b(nb);for(U i=0;i<nq;i++)if(fixed[i])q[i]=fresh();for(U i=0;i<nb;i++)if(raw[i])b[i]=fresh();
 vector<E> stack{one};vector<U> starts(nq,UINT_MAX);vector<Seg> seg;seg.reserve(1000000);
 I phase=0,reset=0,clean=0,nonzero=0,opened=0,conditional=0;U peak=0;vector<int> active;vector<U> peak_at;
 auto touch=[&](U a,U op){if(!fixed[a]&&starts[a]==UINT_MAX){starts[a]=op;opened++;}};
 auto close=[&](U a,U op){if(!fixed[a]&&starts[a]!=UINT_MAX&&!q[a].n){seg.push_back({a,starts[a],op});starts[a]=UINT_MAX;clean++;}};
 for(U t=0;t<len[1];t++){
  U o=sec[1][t],arity=(o%64)/16;U a[3]{};if(arity==1)a[0]=next(7);else if(arity==2){a[0]=next(5);a[1]=next(6);}else if(arity==3){a[0]=next(2);a[1]=next(3);a[2]=next(4);}
  U bit=0,cond=0;if((o/64)%2)bit=next(8);if(o>=128)cond=next(9);
  U base=o%128;
  // PUSH/POP: conservative independent Boolean guard per push. Within a
  // scope guard remains a fixed random Boolean; ignores correlations
  // across scopes, so any zero result holds for actual native behavior.
  if(o==129){stack.push_back(aa(stack.back(),fresh()));continue;}if(o==1){assert(stack.size()>1);stack.pop_back();continue;}
  E g=stack.back();if(o>=128){g=aa(g,b[cond]);conditional++;}
  // Every physical operand is allocated even if operation was semantically trivial.
  for(U i=0;i<arity;i++){assert(a[i]<nq);touch(a[i],t);}
  switch(base){
   case 0:case 6:break; // no quantum operand (metadata)
   case 16:case 32:case 48:phase++;break;
   case 17:q[a[0]]=xx(q[a[0]],g);break;
   case 18:q[a[0]]=aa(q[a[0]],xx(one,g));reset++;break;
   case 33:q[a[1]]=xx(q[a[1]],aa(g,q[a[0]]));break;
   case 34:{E d=aa(g,xx(q[a[0]],q[a[1]]));q[a[0]]=xx(q[a[0]],d);q[a[1]]=xx(q[a[1]],d);break;}
   case 49:q[a[2]]=xx(q[a[2]],aa(g,aa(q[a[0]],q[a[1]])));break;
   case 50:{E d=aa(g,aa(q[a[0]],xx(q[a[1]],q[a[2]])));q[a[1]]=xx(q[a[1]],d);q[a[2]]=xx(q[a[2]],d);break;}
   case 64:b[bit]=aa(b[bit],xx(one,g));break;
   case 65:b[bit]=xx(b[bit],aa(g,xx(b[bit],one)));break;
   case 66:b[bit]=xx(b[bit],g);break;
   case 80:q[a[0]]=aa(q[a[0]],xx(one,g));b[bit]=xx(b[bit],aa(g,xx(b[bit],fresh())));reset++;break;
   default:cerr<<"unknown opcode "<<o<<" at "<<t<<"\n";return 2;
  }
  for(U i=0;i<arity;i++)close(a[i],t);
 }
 assert(stack.size()==1);
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 // Conservative unproven terminal clean: leave intervals until end, not assumed zero.
 for(U a=0;a<nq;a++)if(!fixed[a]&&starts[a]!=UINT_MAX){seg.push_back({a,starts[a],(U)len[1]});nonzero++;}
 sort(seg.begin(),seg.end(),[](auto a,auto b){return tie(a.start,a.end,a.q)<tie(b.start,b.end,b.q);});
 priority_queue<pair<U,U>,vector<pair<U,U>>,greater<pair<U,U>>> ends;
 priority_queue<U,vector<U>,greater<U>> free;U colors=0;vector<tuple<Seg,U>> mapping;
 for(auto s:seg){while(!ends.empty()&&ends.top().first<s.start){free.push(ends.top().second);ends.pop();}U c;if(free.empty())c=colors++;else{c=free.top();free.pop();}ends.push({s.end,c});mapping.push_back({s,c});if(ends.size()>peak){peak=ends.size();peak_at={s.start};}}
 assert(colors==peak);
 ofstream o(out+".json");o<<"{\"mode\":"<<mode<<",\"source_qubits\":"<<nq<<",\"registered_pinned\":"<<pins<<",\"source_instructions\":"<<len[1]<<",\"intervals\":"<<seg.size()<<",\"proved_clean_cuts\":"<<clean<<",\"terminal_unproved\":"<<nonzero<<",\"maximum_overlap\":"<<peak<<",\"scratch_colors\":"<<colors<<",\"result_width_bound\":"<<pins+peak<<",\"peak_position\":"<<peak_at[0]<<",\"forgotten_atoms\":"<<forgotten<<",\"and_cache_flushes\":"<<andflush<<",\"opaque_atoms\":"<<seq<<",\"reset_count\":"<<reset<<",\"phase_count\":"<<phase<<"}\n";
 ofstream m(out+".tsv");m<<"q\tstart_inclusive\tend_inclusive\tcolor\n";for(auto [s,c]:mapping)m<<s.q<<"\t"<<s.start<<"\t"<<s.end<<"\t"<<c<<"\n";
 cout<<"peak "<<peak<<" width "<<pins+peak<<" seg "<<seg.size()<<" forgotten "<<forgotten<<"\n";
}
