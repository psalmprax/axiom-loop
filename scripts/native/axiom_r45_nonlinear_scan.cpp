// R45 independent proposal scan: exact conservative symbolic proof of
// known-zero CCX targets and lower arities. HMR replacement only when
// the unguarded original target equals product on every represented branch.
#define main archived_arity_main
#include "omega_exact_arity.cpp"
#undef main
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 3;
 int nq=u32(p+20),nb=u32(p+24),nr=u32(p+28);size_t pos=104;
 vector<bool> fixed(nq,false);for(int i=0;i<nr;i++){if(u64(p+pos)!=0)return 4;auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;}
 array<const char*,12>sec{};array<W,12>n{};while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 vector<V>v(nq),bits(nb),guards{ONE()};for(int i=0;i<nq;i++)if(fixed[i])v[i]=atom();for(auto&b:bits)b=atom();
 W c3=0,c2=0,c1=0,cbit=0,ccond=0,scanned=0,hmr=0,zero=0,lower=0,cswap=0;ofstream out(argv[2]);
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;V guard=guards.back();
  if(o&128)guard=andf(guard,bits.at(u32(sec[9]+4*ccond++)));
  if(o==129){guards.push_back(guard);continue;}if(o==1){if(guards.size()==1)return 5;guards.pop_back();continue;}
  int k=(base&48)/16,q[3]={};if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2++);}
  else if(k==1){q[0]=u32(sec[7]+4*c1++);}
  int bit=base&64?u32(sec[8]+4*cbit++):-1;
  auto tog=[&](int a,const V&d){v[a]=xorf(v[a],andf(guard,d));};
  if(base==49||base==48||base==50){
    scanned++;V x=v[q[0]],y=v[q[1]],z=v[q[2]],prod=andf(x,y);
    if(base==49){
      V gp=andf(guard,prod);
      if(gp.zero()){out<<i<<" DROP "<<o<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<"\n";zero++;}
      else if(gp==guard){out<<i<<" X "<<o<<" "<<q[2]<<"\n";lower++;}
      else if(gp==andf(guard,x)){out<<i<<" CX "<<o<<" "<<q[0]<<" "<<q[2]<<"\n";lower++;}
      else if(gp==andf(guard,y)){out<<i<<" CX "<<o<<" "<<q[1]<<" "<<q[2]<<"\n";lower++;}
      else if(guard.one() && o==49 && guards.size()==1 && z==prod){out<<i<<" HMR "<<o<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<"\n";hmr++;}
    }else if(base==48){V gp=andf(guard,andf(prod,z));
      if(gp.zero()){out<<i<<" DROP "<<o<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<"\n";zero++;}
      else{
        bool ok=false;
        for(int j=0;j<3&&!ok;j++)if(gp==andf(guard,v[q[j]])){out<<i<<" Z "<<o<<" "<<q[j]<<"\n";lower++;ok=true;}
        for(int j=0;j<3&&!ok;j++)for(int l=j+1;l<3&&!ok;l++)if(gp==andf(guard,andf(v[q[j]],v[q[l]]))){out<<i<<" CZ "<<o<<" "<<q[j]<<" "<<q[l]<<"\n";lower++;ok=true;}
      }
    }else{
      V gp=andf(guard,andf(x,xorf(y,z)));
      if(gp.zero()){out<<i<<" DROP "<<o<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<"\n";zero++;}
      else if(andf(guard,x)==guard){out<<i<<" SWAP "<<o<<" "<<q[1]<<" "<<q[2]<<"\n";cswap++;}
    }
  }
  switch(base){
  case 17:tog(q[0],ONE());break;case 33:tog(q[1],v[q[0]]);break;case 49:tog(q[2],andf(v[q[0]],v[q[1]]));break;
  case 34:{V d=andf(guard,xorf(v[q[0]],v[q[1]]));v[q[0]]=xorf(v[q[0]],d);v[q[1]]=xorf(v[q[1]],d);break;}
  case 50:{V d=andf(andf(guard,v[q[0]]),xorf(v[q[1]],v[q[2]]));v[q[1]]=xorf(v[q[1]],d);v[q[2]]=xorf(v[q[2]],d);break;}
  case 80:tog(q[0],v[q[0]]);bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],atom())));break;
  case 64:bits[bit]=xorf(bits[bit],andf(guard,bits[bit]));break;case 65:bits[bit]=xorf(bits[bit],andf(guard,xorf(bits[bit],ONE())));break;
  case 66:bits[bit]=xorf(bits[bit],guard);break;case 0:case 16:case 32:case 48:break;
  default:return 6;
  }
 }
 if(guards.size()!=1||c3*4!=n[2]||c2*4!=n[5]||c1*4!=n[7]||cbit*4!=n[8]||ccond*4!=n[9])return 7;
 cerr<<"scanned "<<scanned<<" hmr "<<hmr<<" zero "<<zero<<" lower "<<lower<<" cswap "<<cswap<<" symbols "<<nextid<<"\n";
}
