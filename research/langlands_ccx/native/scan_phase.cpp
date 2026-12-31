#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
constexpr int N=1024;
struct Pending{I time;bitset<N> l,r,v;bool lc=0,rc=0,vc=0;U a,b,c;int depth;};
bitset<N> one(U i){bitset<N> b;b.set(i);return b;}
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nr=r4(p+28);assert(nq<N);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<Pending> pool;pool.reserve(128);int depth=0;I checks=0,wins=0,accepted=0,merges=0,sinks=0;I longest=0;
 ofstream out(argv[2]);out<<"old\tnew\tkind\ta\tb\tc\tcurrent_a\tcurrent_b\tcurrent_c\tL\tL_const\tR\tR_const\n";
 auto str=[](const bitset<N>& s){ostringstream o;bool first=1;for(int j=0;j<N;j++)if(s[j]){if(!first)o<<",";o<<j;first=0;}return o.str();};
 for(I t=0;t<len[1];t++){
  U op=sec[1][t],arity=(op%64)/16;U q[3]{};
  if(arity==1)q[0]=next(7);
  else if(arity==2){q[0]=next(5);q[1]=next(6);}
  else if(arity==3){q[0]=next(2);q[1]=next(3);q[2]=next(4);}
  U classical=0;if(op&64)classical=next(8);if(op&128)next(9);
  U base=op&127;for(U k=0;k<arity;k++)assert(q[k]<nq);
  if(op==129){depth++;continue;}
  if(op==1){if(depth<=0){cerr<<"unmatched pop\n";return 2;}depth--;
    for(size_t j=0;j<pool.size();)if(pool[j].depth>depth){pool[j]=move(pool.back());pool.pop_back();}else j++;
    continue;
  }
  if(op==80){
    for(size_t j=0;j<pool.size();){auto &g=pool[j];
      if(g.v[q[0]]||g.l[q[0]]||g.r[q[0]]){pool[j]=move(pool.back());pool.pop_back();}
      else j++;
    }
    continue;
  }
  if(base==1||base==18||base==3){pool.clear();continue;}
  if(base>=64)continue; // candidate unconditional; pure classical bit writes commute
  U a=q[0],b=q[1],c=q[2];
  bool win=false;
  if(op==48){
   array<bitset<N>,3> keys={one(a),one(b),one(c)};
   for(auto &g:pool){
    checks++;if(g.depth!=depth)continue;
    array<bitset<N>,3> forms={g.l,g.r,g.v};array<bool,3> offs={g.lc,g.rc,g.vc};
    for(int u=0;u<3&&!win;u++)for(int v=u+1;v<3&&!win;v++){
      if(offs[u]||offs[v])continue;
      int f=-1,h=-1;for(int z=0;z<3;z++){if(forms[u]==keys[z])f=z;if(forms[v]==keys[z])h=z;}
      if(f<0||h<0||f==h)continue;
      int k=3-u-v;int d=3-f-h;auto parity=forms[k]^keys[d];
      if(parity[f==0?a:f==1?b:c]||parity[h==0?a:h==1?b:c])continue;
      if(parity.count()>12)continue;
      string kind=parity.none()?(offs[k]?"phase_to_cz":"phase_cancel"):"phase_merge";
      U x=f==0?a:f==1?b:c,y=h==0?a:h==1?b:c;
      out<<g.time<<"\t"<<t<<"\t"<<kind<<"\t"<<g.a<<"\t"<<g.b<<"\t"<<g.c<<"\t"<<x<<"\t"<<y<<"\t"<<(d==0?a:d==1?b:c)<<"\t"<<str(parity)<<"\t"<<offs[k]<<"\t\t0\n";
      win=true;if(kind=="phase_merge")merges++;else wins++;longest=max(longest,t-g.time);
    }
    if(win)break;
   }
   if(win){pool.clear();continue;}
  }
  for(size_t j=0;j<pool.size();){
   auto &g=pool[j];bool valid=true;
   // Drop candidates after at most 2048 op separation.
   if(t-g.time>200000)valid=false;
   else if((op&128)||g.depth!=depth){
       // A gate from a nested or per-instruction condition must
       // leave the pending controlled transform unchanged, on both branches.
       switch(base){
       case 0:case 6:break;
       case 17:valid=!g.l[a]&&!g.r[a]&&!g.v[a];break;
       case 33:valid=!g.l[b]&&!g.r[b]&&!g.v[b];break;
       case 34:valid=(g.l[a]==g.l[b])&&(g.r[a]==g.r[b])&&(g.v[a]==g.v[b]);break;
       case 16:break;
       case 32:break;
       case 48:break;
       case 49:valid=!g.v[c]&&!g.l[c]&&!g.r[c];break;
       case 50:valid=!g.v[b]&&!g.v[c]&&!g.l[b]&&!g.r[b]&&!g.l[c]&&!g.r[c];break;
       default:valid=false;
       }
   } else switch(base){
    case 0:case 6:break;
    case 17:g.lc^=g.l[a];g.rc^=g.r[a];g.vc^=g.v[a];break;
    case 33:g.l[a]=g.l[a]^g.l[b];g.r[a]=g.r[a]^g.r[b];g.v[a]=g.v[a]^g.v[b];break;
    case 34:{bool z=g.l[a];g.l[a]=g.l[b];g.l[b]=z;z=g.r[a];g.r[a]=g.r[b];g.r[b]=z;z=g.v[a];g.v[a]=g.v[b];g.v[b]=z;break;}
    case 16:break;
    case 32:break;
    case 48:break;
    case 49:valid=!g.v[c]&&!g.l[c]&&!g.r[c];break;
    case 50:valid=!g.v[b]&&!g.v[c]&&!g.l[b]&&!g.r[b]&&!g.l[c]&&!g.r[c];break;
    default:valid=false;
   }
   if(!valid){pool[j]=move(pool.back());pool.pop_back();}else j++;
  }
  if(op==48){accepted++;if(pool.size()>=128)pool.erase(pool.begin());pool.push_back({t,one(a),one(b),one(c),false,false,false,a,b,c,depth});}
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"ops "<<len[1]<<" considered "<<accepted<<" candidate_comparisons "<<checks<<" cancels "<<wins<<" merges "<<merges<<" sinks "<<sinks<<" T saving "<<2*wins+merges+sinks<<" longest "<<longest<<"\n";
}
