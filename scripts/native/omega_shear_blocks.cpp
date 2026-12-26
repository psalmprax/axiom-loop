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
 size_t a=0,first=0,last=0,k=0;int depth=0;
 uint64_t groups=0,covered=0,all=0;
 auto flush=[&](){if(k>=2){cout<<first<<" "<<last+1<<" "<<k<<"\n";groups++;covered+=k;}k=0;};
 for(size_t i=0;i<n;i++){
  unsigned o=p[i];bool valid=depth==0&&(o==17||o==33||o==34||o==49);
  if(!valid){flush();if(o==129)depth++;else if(o==1)depth--;if(depth<0)return 2;continue;}
  if(k&&i-first>=1024)flush();
  if(o==49){all++;if(!k)first=i;last=i;k++;}
 }
 flush();cerr<<"blocks "<<groups<<" costed covered "<<covered<<" unconditional CCX "<<all<<"\n";return depth!=0;
}
