#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <cstdint>
#include <map>
#include <iostream>
#include <fstream>
#include <cstring>
#include <array>
using U=uint64_t;
U rd64(const uint8_t*p){U x;memcpy(&x,p,8);return x;}
uint32_t rd32(const uint8_t*p){uint32_t x;memcpy(&x,p,4);return x;}
struct G{U start,last,count;};
int main(int argc,char**argv){if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};fstat(fd,&st);auto m=(const uint8_t*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);U p=104;for(U i=0;i<rd32(m+28);i++)p+=16+rd64(m+p+8);std::array<const uint8_t*,12>s{};std::array<U,12> n{};while(p<U(st.st_size)){auto k=rd64(m+p),l=rd64(m+p+8);if(k>=12)return 2;s[k]=m+p+16;n[k]=l;p+=16+l;}
std::ofstream out(argv[2]);out<<"start\tend\tcontrol\tCCX\n";std::map<int,G> gs;U a3=0,a2=0,a1=0,proposals=0,maxg=0;
auto emit=[&](int f,G g){if(g.count>=2){out<<g.start<<'\t'<<g.last+1<<'\t'<<f<<'\t'<<g.count<<'\n';proposals++;maxg=std::max(maxg,g.count);}};
auto close=[&](int f){auto it=gs.find(f);if(it!=gs.end()){emit(f,it->second);gs.erase(it);}};
auto reset=[&](){for(auto [f,g]:gs)emit(f,g);gs.clear();};
for(U i=0;i<n[1];i++){
 uint8_t op=s[1][i];uint32_t a=0,b=0,c=0;
 if((op&48)==48){a=rd32(s[2]+a3*4);b=rd32(s[3]+a3*4);c=rd32(s[4]+a3*4);a3++;}
 else if((op&48)==32){a=rd32(s[5]+a2*4);b=rd32(s[6]+a2*4);a2++;}
 else if((op&48)==16){a=rd32(s[7]+a1*4);a1++;}
 if(op==49){for(auto it=gs.begin();it!=gs.end();){if(it->first!=int(a)&&it->first!=int(b)){emit(it->first,it->second);it=gs.erase(it);}else ++it;}
 for(int f:{int(a),int(b)}){auto it=gs.find(f);if(it==gs.end())gs[f]=G{i,i,1};else {it->second.last=i;it->second.count++;}}
 }else if(op==33){close(b);}else if(op==34){close(a);close(b);}else if(op==17){close(a);}else reset();
}
reset();std::cerr<<"proposals="<<proposals<<" max CCX="<<maxg<<"\n";
}
