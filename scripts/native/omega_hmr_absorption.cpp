#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using W=uint64_t;
uint32_t u32(const char*p){uint32_t v;memcpy(&v,p,4);return v;}
uint64_t u64(const char*p){uint64_t v;memcpy(&v,p,8);return v;}
int main(int argc,char**argv){
 if(argc!=2)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st;fstat(fd,&st);
 const char*p=(const char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);if(p==MAP_FAILED)return 2;
 int nq=u32(p+20),nr=u32(p+28);size_t pos=104;
 for(int i=0;i<nr;i++){pos+=16+u64(p+pos+8);}
 array<const char*,12>sec{};array<W,12>n{};
 while(pos<(size_t)st.st_size){int k=u64(p+pos);n[k]=u64(p+pos+8);sec[k]=p+pos+16;pos+=16+n[k];}
 vector<W>start(nq),saved(nq);W c3=0,c2=0,c1=0,cbit=0,ccond=0,ct=0,total=0;int depth=0;
 for(W i=0;i<n[1];i++){
  unsigned o=(unsigned char)sec[1][i],base=o&127;bool cond=depth||(o&128);
  if(o==129){depth++;ccond++;continue;}if(o==1){depth--;continue;}
  int k=(base&48)/16;int q[3]={};W b=0;
  if(k==3){for(int j=0;j<3;j++)q[j]=u32(sec[j+2]+4*c3);c3++;}
  else if(k==2){q[0]=u32(sec[5]+4*c2);q[1]=u32(sec[6]+4*c2);c2++;}
  else if(k==1){q[0]=u32(sec[7]+4*c1);c1++;}
  if(base&64){b=u32(sec[8]+4*cbit);cbit++;}if(o&128)ccond++;
  if(!cond&&(base==17||base==33||base==49)){
   for(int j=0;j<k-1;j++)saved[q[j]]=0;
   int t=q[k-1];
   if(base==49){if(!saved[t])start[t]=i;saved[t]++;}
  }else if(!cond&&base==80){
   int t=q[0];if(saved[t]){
    cout<<start[t]<<" "<<i+1<<" "<<t<<" "<<b<<" "<<saved[t]<<"\n";ct++;total+=saved[t];
   }saved[t]=0;
  }else for(int j=0;j<k;j++)saved[q[j]]=0;
 }
 assert(depth==0);
 cerr<<"candidate intervals "<<ct<<" raw CCX absorptions "<<total<<"\n";
}
