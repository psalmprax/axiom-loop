// Enumerate affine constraints supported inside requested operand sets by conservative replay of all
// original KMB gates from register initialization. No sampled values used.
// Query input: cut operand_count operand_labels ...; label nq = constant.
// Each tracked equation is a row of the column-packed 64-dimensional basis.
// Membership is checked independently by solving the dual linear system.
#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
struct Dual{
 vector<W>col;W used=0,c=0;uint64_t adds=0,drops=0,cap=0;
 Dual(int n):col(n){}
 void forget(int q){
  W r=col[q];if(!r)return;W p=r&-r;
  for(W &x:col)if(x&p)x^=r;
  if(c&p)c^=r;used^=p;drops++;
  if(col[q])throw runtime_error("forget");
 }
 void reset(int q){forget(q);W p=~used&-(~used);if(!p){cap++;return;}used|=p;col[q]=p;adds++;}
 vector<vector<int>> restricted(const vector<int>&qs){
  vector<bool>inside(col.size(),false);for(int q:qs)inside.at(q)=true;
  // Row-space combination mask annihilates each column outside qs.
  array<W,64>b{};for(size_t i=0;i<col.size();i++)if(!inside[i]){
   W x=col[i];while(x){int k=63-__builtin_clzll(x);if(b[k])x^=b[k];else{b[k]=x;break;}}
  }
  vector<vector<int>>out;
  for(int j=0;j<64;j++)if((used>>j&1)&&!b[j]){
   W x=1ull<<j;
   for(int k=0;k<64;k++)if(b[k]&&__builtin_parityll(x&b[k]))x^=1ull<<k;
   vector<int>row;for(int q:qs)if(__builtin_parityll(x&col[q]))row.push_back(q);
   if(__builtin_parityll(x&c))row.push_back(col.size());
   if(!row.empty())out.push_back(row);
  }
  return out;
 }

};
int main(int argc,char**argv){
 if(argc!=3)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))return 2;
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 3;
 int nq=u32(p+20),nr=u32(p+28);size_t pos=104;vector<bool>fixed(nq,false);
 for(int i=0;i<nr;i++){if(u64(p+pos)!=0)return 4;auto n=u64(p+pos+8);pos+=16;
  unsigned sl=u32(p+pos),nv=u32(p+pos+4);
  for(unsigned j=0;j<nv;j++){uint32_t w=u32(p+pos+8+sl+4*j);if(w&0x80000000u)fixed.at(w&0x7fffffffu)=true;}pos+=n;
 }
 array<const char*,12>sec{};array<W,12>n{};
 while(pos<(size_t)st.st_size){int k=u64(p+pos);n.at(k)=u64(p+pos+8);sec.at(k)=p+pos+16;pos+=16+n.at(k);}
 Dual f(nq);for(int q=0;q<nq;q++)if(!fixed[q])f.reset(q);
 ifstream in(argv[2]);W cut;int k;in>>cut>>k;W c3=0,c2=0,c1=0,checks=0;int depth=0;
 for(W i=0;i<=n[1];i++){
  while(in&&cut==i){
   // Global overapproximation is valid inside guards as well.
   vector<int>qs(k);for(int& q:qs)in>>q;
   auto r=f.restricted(qs);cout<<cut<<" "<<r.size()<<" "<<__builtin_popcountll(f.used);
   for(auto&a:r){cout<<" "<<a.size();for(int q:a)cout<<" "<<q;}
   cout<<"\n";checks++;in>>cut>>k;
  }
  if(!in)break;
  if(i==n[1])return 6;
  unsigned o=(unsigned char)sec[1][i],base=o&127;bool cond=depth||(o&128);
  if(o==129){depth++;continue;}if(o==1){depth--;if(depth<0)return 7;continue;}
  int k0=(base&48)/16,q[3]={};if(k0==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k0==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k0==1){q[0]=u32(sec[7]+4*c1);c1++;}
  switch(base){
  case 17: if(cond)f.forget(q[0]);else f.c^=f.col[q[0]];break;
  case 33: if(cond)f.forget(q[1]);else f.col[q[0]]^=f.col[q[1]];break;
  case 49: f.forget(q[2]);break;
  case 34: if(cond){f.forget(q[0]);f.forget(q[1]);}else swap(f.col[q[0]],f.col[q[1]]);break;
  case 50: f.forget(q[1]);f.forget(q[2]);break;
  case 80: if(cond)f.forget(q[0]);else f.reset(q[0]);break;
  case 0:case 16:case 32:case 48:case 64:case 65:case 66:break;
  default:throw runtime_error("unknown gate");
  }
 }
 if(in||!checks)return 8;
 cerr<<"PASS "<<checks<<" operand restriction queries; resets "<<f.adds<<" forgotten "<<f.drops<<" rank cap hits "<<f.cap<<"\n";
}
