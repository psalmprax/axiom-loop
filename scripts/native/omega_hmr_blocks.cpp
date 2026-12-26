#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;
int main(int argc,char**argv){
 if(argc!=4)return 1;
 int fd=open(argv[1],O_RDONLY);struct stat st;fstat(fd,&st);
 const unsigned char*p=(const unsigned char*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);
 size_t off=stoull(argv[2]),n=stoull(argv[3]);p+=off;
 size_t a=0,first=0,last=0,k=0;int depth=0;bool value=false,hmr=false;size_t cut=0,m=0;
 uint64_t groups=0,covered=0;
 auto flush=[&](size_t end){if(hmr&&k){cout<<first<<" "<<cut<<" "<<end<<" "<<k<<" "<<m<<"\n";groups++;covered+=k;}value=false;hmr=false; k=0;m=0;};
 for(size_t i=0;i<n;i++){
  unsigned o=p[i];bool v=depth==0&&(o==17||o==33||o==34||o==49);
  if(v){if(hmr)flush(i);if(!value){a=i;value=true;}if(o==49){if(!k)first=i;k++;}}
  else if(depth==0&&o==80&&(value||hmr)){if(!hmr){cut=i;hmr=true;value=false;}m++;}
  else{flush(i);if(o==129)depth++;else if(o==1)depth--;if(depth<0)return 2;}
 }
 flush(n);cerr<<"blocks "<<groups<<" CCX "<<covered<<"\n";return depth!=0;
}
