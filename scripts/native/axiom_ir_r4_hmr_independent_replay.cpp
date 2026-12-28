// Independent direct streaming comparison of a proposed early-HMR permutation.
// Usage: check source.kmb candidate.kmb plan.tsv (old_index new_boundary q bit).
// Every moved event is unconditional and outside all guard blocks at BOTH ends;
// any intervening access to its quantum operand or explicit/condition bit rejects.
// Exact branch maps modulo independent measurement-outcome labels; noise/timing
// and same-PRNG seed trajectories need not be invariant.
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using U=uint64_t; using I=uint32_t;
static void req(bool b,const char* why){if(!b)throw std::runtime_error(why);}
static I u32(const char*p){I x;std::memcpy(&x,p,4);return x;}
static U u64(const char*p){U x;std::memcpy(&x,p,8);return x;}
struct Op{unsigned code=0,nq=0;std::array<I,3> q{};I bit=UINT32_MAX,cond=UINT32_MAX;bool operator==(const Op&x)const{return code==x.code&&nq==x.nq&&q==x.q&&bit==x.bit&&cond==x.cond;}};
struct File{int fd; U size,reg; const char*p; std::array<const char*,12> ptr{};std::array<U,12> n{},cursor{}; I qubits,bits; U ops;
 File(const char*path){fd=open(path,O_RDONLY);struct stat st{};req(fd>=0&&!fstat(fd,&st)&&st.st_size>=104,"file");size=st.st_size;p=(const char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);req(p!=MAP_FAILED&&u32(p+16)==2,"format");qubits=u32(p+20);bits=u32(p+24);I nr=u32(p+28);ops=u64(p+32);U pos=104;for(I i=0;i<nr;i++){req(pos+16<=size&&u64(p+pos)==0,"reg");U z=u64(p+pos+8);req(z<=size-pos-16,"reg size");pos+=16+z;}reg=pos;while(pos<size){req(pos+16<=size,"section header");U k=u64(p+pos),z=u64(p+pos+8);req(k>=1&&k<=11&&!ptr[k]&&z<=size-pos-16,"section");ptr[k]=p+pos+16;n[k]=z;pos+=16+z;}for(int k=1;k<=11;k++)req(ptr[k]!=nullptr,"missing section");req(n[1]==ops&&n[10]==0,"unsupported param column");}
 ~File(){munmap((void*)p,size);close(fd);}
 I word(int k){req(cursor[k]+4<=n[k],"column underflow");I x=u32(ptr[k]+cursor[k]);cursor[k]+=4;return x;}
 Op next(){req(cursor[1]<ops,"op underflow");Op o; o.code=(unsigned char)ptr[1][cursor[1]++];unsigned b=o.code&127;o.nq=(b&48)/16;if(o.nq==3){for(int j=0;j<3;j++)o.q[j]=word(2+j);}else if(o.nq==2){o.q[0]=word(5);o.q[1]=word(6);}else if(o.nq==1)o.q[0]=word(7);for(unsigned j=0;j<o.nq;j++)req(o.q[j]<qubits,"qubit bounds");if(b&64){o.bit=word(8);req(o.bit<bits,"bit bounds");}if(o.code&128){o.cond=word(9);req(o.cond<bits,"condition bounds");}return o;}
 void finish(){for(int k=1;k<=9;k++)req(cursor[k]==n[k],"incomplete column");}
};
struct Move{U old,to; I q,b;};
int main(int argc,char**argv){try{req(argc==4,"usage");File s(argv[1]),d(argv[2]);req(s.reg==d.reg&&!std::memcmp(s.p,d.p,s.reg)&&s.n==d.n,"header/register/shape changed");for(int k:{2,3,4,5,6,9,10,11})req(!std::memcmp(s.ptr[k],d.ptr[k],s.n[k]),"immutable section changed");std::ifstream in(argv[3]);req(bool(in),"plan missing");std::vector<Move>moves;Move m;while(in>>m.old>>m.to>>m.q>>m.b){req(m.to<m.old&&m.old<s.ops&&m.q<s.qubits&&m.b<s.bits,"bad move");moves.push_back(m);}req(in.eof()&&!moves.empty(),"bad plan data");std::sort(moves.begin(),moves.end(),[](auto&a,auto&b){return a.old<b.old;});for(size_t i=1;i<moves.size();i++)req(moves[i-1].old!=moves[i].old,"duplicate move");auto insert=moves;std::sort(insert.begin(),insert.end(),[](auto&a,auto&b){return a.to!=b.to?a.to<b.to:a.old<b.old;});std::vector<U>aq(s.qubits,UINT64_MAX),ab(s.bits,UINT64_MAX);size_t j=0,k=0;U depth=0,dist=0;
 for(U i=0;i<s.ops;i++){
  while(j<insert.size()&&insert[j].to==i){auto&m=insert[j++];req(depth==0&&aq[m.q]==UINT64_MAX&&ab[m.b]==UINT64_MAX,"unsafe insertion/overlap");aq[m.q]=ab[m.b]=m.old;Op h;h.code=80;h.nq=1;h.q[0]=m.q;h.bit=m.b;req(h==d.next(),"inserted HMR mismatch");dist+=m.old-m.to;}
  Op o=s.next();bool moved=k<moves.size()&&moves[k].old==i;if(moved){auto&m=moves[k++];req(depth==0&&o.code==80&&o.nq==1&&o.q[0]==m.q&&o.bit==m.b&&o.cond==UINT32_MAX&&aq[m.q]==i&&ab[m.b]==i,"moved source mismatch");aq[m.q]=ab[m.b]=UINT64_MAX;}
  for(unsigned q=0;q<o.nq;q++)req(aq[o.q[q]]==UINT64_MAX,"quantum access crossed by HMR");if(o.bit!=UINT32_MAX)req(ab[o.bit]==UINT64_MAX,"explicit classical access crossed");if(o.cond!=UINT32_MAX)req(ab[o.cond]==UINT64_MAX,"guard access crossed");
  if(o.code==129)depth++;else if(o.code==1){req(depth>0,"guard underflow");depth--;}
  if(!moved)req(o==d.next(),"retained event mismatch");
 }
 req(depth==0&&j==moves.size()&&k==moves.size(),"incomplete move/guards");s.finish();d.finish();std::cout<<"{\"status\":\"EXACT_DISJOINT_HMR_PERMUTATION\",\"operations\":"<<s.ops<<",\"moves\":"<<moves.size()<<",\"total_earlier_instruction_distance\":"<<dist<<"}\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
