#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
struct Gate{int op,a,b,c;};
int main(int argc,char**argv){
 if(argc!=3)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st;fstat(fd,&st);
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 2;
 int nq=u32(p+20),nr=u32(p+28);size_t pos=104;
 for(int i=0;i<nr;i++)pos+=16+u64(p+pos+8);
 array<const char*,12>sec{};array<W,12>n{};
 while(pos<(size_t)st.st_size){int k=u64(p+pos);n[k]=u64(p+pos+8);sec[k]=p+pos+16;pos+=16+n[k];}
 ifstream in(argv[2]);W a,b,c,k,m;in>>a>>b>>c>>k>>m;vector<Gate>g;vector<int>meas;W c3=0,c2=0,c1=0,ct=0,total=0;
 auto analyze=[&](){
  int words=(nq+2*k+63)/64;vector<W>bad((size_t)nq*words);vector<bool>ms(nq,false);for(int q:meas)ms[q]=true;
  for(int q=0;q<nq;q++)if(!ms[q])bad[(size_t)q*words+q/64]|=1ull<<(q%64);
  int next=nq;vector<W>r;
  auto row=[&](int q){return &bad[(size_t)q*words];};
  for(int z=(int)g.size()-1;z>=0;z--){
   auto e=g[z];if(e.op==33){auto x=row(e.a),y=row(e.b);for(int j=0;j<words;j++)x[j]^=y[j];}
   else if(e.op==34){auto x=row(e.a),y=row(e.b);for(int j=0;j<words;j++)swap(x[j],y[j]);}
   else if(e.op==49){
    auto t=row(e.c);bool zero=true;for(int j=0;j<words;j++)if(t[j]){zero=false;break;}
    if(zero)r.push_back(a+z);
    for(int q:{e.a,e.b}){row(q)[next/64]|=1ull<<(next%64);next++;}
   }
  }
  if(!r.empty()){cout<<a<<" "<<b<<" "<<c<<" "<<k<<" "<<m<<" "<<r.size();for(W z:r)cout<<" "<<z;cout<<"\n";ct++;total+=r.size();}
  g.clear();meas.clear();
 };
 for(W i=0;i<n[1]&&in;i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;
  int kind=(base&48)/16;int q[3]={};if(kind==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(kind==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(kind==1){q[0]=u32(sec[7]+4*c1);c1++;}
  if(i>=a&&i<b)g.push_back({(int)o,q[0],q[1],q[2]});
  else if(i>=b&&i<c)meas.push_back(q[0]);
  if(i+1==c){assert(g.size()==b-a&&meas.size()==m);analyze();in>>a>>b>>c>>k>>m;}
 }
 cerr<<"blocks containing dead nonlinear directions "<<ct<<" removable CCX candidates "<<total<<"\n";
}
