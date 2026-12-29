// R50 conservative typed symbolic value tracking: purely classical quantum
// coordinates need no quantum information storage. This is a feasibility
// screen, not a proof of a physical allocator or an emitted narrower KMB.
#define main archived_arity
#include "r50_classical_symbols.hpp"
#undef main
int main(int argc,char**argv){
 try{
 if(argc!=3)throw runtime_error("SOURCE WINDOWS");
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))throw runtime_error("source");
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)throw runtime_error("mmap");
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 vector<bool>fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)throw runtime_error("register");auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w>>31)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom(true);
 int nz=0,nc=0,nt=0;vector<int>type(nq);vector<W>start(nq);
 auto kind=[&](const V&a){return a.zero()?1:a.one()?2:classical(a)?3:0;};
 auto add=[&](int k,int d){if(k==1)nz+=d;if(k==1||k==2)nt+=d;if(k)nc+=d;};
 for(int q=0;q<nq;q++){type[q]=kind(v[q]);add(type[q],1);}
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,noneZ=0,noneT=0,noneC=0,peakCl=0,minCl=nq,intervals=0,transitions=0;ofstream out(argv[2]);
 array<W,901>hist{};
 auto update=[&](int q,W i){int k=kind(v[q]);if(type[q]==k)return;add(type[q],-1);if(type[q]){out<<q<<" "<<start[q]<<" "<<i<<" "<<type[q]<<"\n";intervals++;}type[q]=k;start[q]=i;add(k,1);transitions++;};
 for(W i=0;i<n[1];i++){
  if(!nz)noneZ++;if(!nt)noneT++;if(!nc)noneC++;hist.at(nc)++;peakCl=max(peakCl,W(nc));minCl=min(minCl,W(nc));
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)throw runtime_error("scope");guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};
  switch(base){
  case 17:tog(q[0],ONE());break;
  case 18:tog(q[0],v[q[0]]);break;
  case 33:tog(q[1],v[q[0]]);break;
  case 49:tog(q[2],andf(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
  case 80:tog(q[0],v[q[0]]);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],atom(true))));break;
  case 64:bits[bit]=xorf(bits[bit],andf(guard,bits[bit]));break;
  case 65:bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],ONE())));break;
  case 66:bits[bit]=xorf(bits[bit],guard);break;
  case 0:case 16:case 32:case 48:break;
  default:throw runtime_error("opcode");
  }
  for(int j=0;j<k;j++)update(q[j],i+1);
  if(i && i%20000000==0)cerr<<"progress "<<i<<" no_zero="<<noneZ<<" no_constant="<<noneT<<" no_classical="<<noneC<<"\n";
 }
 for(int q=0;q<nq;q++)if(type[q]){out<<q<<" "<<start[q]<<" "<<n[1]<<" "<<type[q]<<"\n";intervals++;}
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])throw runtime_error("incomplete replay");
 cerr<<"{\"operations\":"<<n[1]<<",\"no_zero\":"<<noneZ<<",\"no_constant\":"<<noneT<<",\"no_classical\":"<<noneC<<",\"min_classical\":"<<minCl<<",\"max_classical\":"<<peakCl<<",\"windows\":"<<intervals<<",\"transitions\":"<<transitions<<",\"hist\":[";
 for(int i=0;i<=nq;i++){if(i)cerr<<",";cerr<<hist[i];}cerr<<"]}\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}
}
