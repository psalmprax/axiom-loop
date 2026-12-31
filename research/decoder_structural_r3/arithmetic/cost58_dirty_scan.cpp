#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <cstdint>
#include <array>
#include <iostream>
#include <fstream>
#include <cstring>
#include <set>
using U=uint64_t;
U rd64(const uint8_t*p){U x;memcpy(&x,p,8);return x;}
uint32_t rd32(const uint8_t*p){uint32_t x;memcpy(&x,p,4);return x;}
struct G{int a,b,t;bool operator==(const G&g)const{return t==g.t&&((a==g.a&&b==g.b)||(a==g.b&&b==g.a));}bool has(int x)const{return a==x||b==x;}int other(int x)const{return a==x?b:a;}};
int main(int argc,char**argv){if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};fstat(fd,&st);auto m=(const uint8_t*)mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);U p=104;for(U i=0;i<rd32(m+28);i++)p+=16+rd64(m+p+8);std::array<const uint8_t*,12>s{};std::array<U,12> n{};while(p<U(st.st_size)){auto k=rd64(m+p),l=rd64(m+p+8);if(k>=12)return 2;s[k]=m+p+16;n[k]=l;p+=16+l;}
std::ofstream out(argv[2]);out<<"index\tr\th\tctrl\ta1\ta2\tt1\tt2\n";std::array<G,8> r{};U a3=0,probes=0,root=0,hit=0;int filled=0;for(U i=0;i<n[1];i++){
 uint8_t op=s[1][i];G g{};if((op&48)==48){g={int(rd32(s[2]+a3*4)),int(rd32(s[3]+a3*4)),int(rd32(s[4]+a3*4))};a3++;}if(op!=49){filled=0;continue;}for(int k=0;k<7;k++)r[k]=r[k+1];r[7]=g;filled++;if(filled>=4&&r[4]==r[6]&&r[5]==r[7]&&r[4].has(r[5].t))root++;
 if(filled<8)continue;probes++;
 if(!(r[0]==r[2]&&r[1]==r[3]&&r[4]==r[6]&&r[5]==r[7]))continue;
 int h=r[1].t;if(h!=r[5].t||!r[0].has(h)||!r[4].has(h))continue;int rv=r[0].other(h);if(r[4].other(h)!=rv)continue;int ctrl=-1;for(int a:{r[1].a,r[1].b})if(r[5].has(a))ctrl=a;if(ctrl<0)continue;int a1=r[1].other(ctrl),a2=r[5].other(ctrl),t1=r[0].t,t2=r[4].t;std::set<int> uniq{rv,h,ctrl,a1,a2,t1,t2};if(uniq.size()!=7)continue;out<<i-7<<'\t'<<rv<<'\t'<<h<<'\t'<<ctrl<<'\t'<<a1<<'\t'<<a2<<'\t'<<t1<<'\t'<<t2<<'\n';hit++;
 }
 std::cerr<<"literal 8-CCX probes="<<probes<<" dirty roots="<<root<<" paired="<<hit<<"\n";
}
