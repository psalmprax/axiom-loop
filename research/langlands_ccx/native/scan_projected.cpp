#include <bits/stdc++.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;using U=uint32_t;using I=uint64_t;
U r4(const unsigned char*p){U x;memcpy(&x,p,4);return x;}
I r8(const unsigned char*p){I x;memcpy(&x,p,8);return x;}
constexpr int N=1024;
struct Pending{I time;bitset<N> l,r,v;bool lc=0,rc=0;U a,b,c;int depth;vector<string> debts;};
bitset<N> one(U i){bitset<N> b;b.set(i);return b;}
int main(int argc,char**argv){
 if(argc!=3)return 1;int fd=open(argv[1],O_RDONLY);struct stat st{};assert(fd>=0&&!fstat(fd,&st));size_t size=st.st_size;auto p=(const unsigned char*)mmap(nullptr,size,PROT_READ,MAP_PRIVATE,fd,0);assert(p!=MAP_FAILED);
 U nq=r4(p+20),nr=r4(p+28);assert(nq<N);I pos=104;
 for(U i=0;i<nr;i++)pos+=16+r8(p+pos+8);
 array<const unsigned char*,12> sec{};array<I,12> len{},ix{};
 while(pos<size){I k=r8(p+pos),n=r8(p+pos+8);pos+=16;assert(k>=1&&k<=11&&pos+n<=size);sec[k]=p+pos;len[k]=n;pos+=n;}
 auto next=[&](int k){assert(ix[k]+4<=len[k]);U v=r4(sec[k]+ix[k]);ix[k]+=4;return v;};
 vector<Pending> pool;pool.reserve(128);int depth=0;I checks=0,wins=0,accepted=0,merges=0,sinks=0,projected=0;I longest=0;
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
    auto target=one(q[0]);bool win=false;
    for(auto &g:pool){
      if(g.depth!=depth||g.v!=target||g.l[q[0]]||g.r[q[0]])continue;
      if((g.lc&&g.rc)||g.l.count()>12||g.r.count()>12)continue;
      out<<g.time<<"\t"<<t<<"\tsink\t"<<g.a<<"\t"<<g.b<<"\t"<<g.c<<"\t"<<str(g.l)<<"\t"<<str(g.r)<<"\t"<<q[0]<<"\t"<<classical<<"\t"<<g.lc<<"\t"<<g.rc<<"\n";
      if(!g.debts.empty()){cerr<<"projected_gate "<<g.time<<" -> "<<t<<" debts ";for(auto &d:g.debts)cerr<<d<<" ";cerr<<"\n";}win=true;sinks++;longest=max(longest,t-g.time);break;
    }
    if(win)pool.clear();
    else for(size_t j=0;j<pool.size();){auto &g=pool[j];
      bool bad=g.l[q[0]]||g.r[q[0]];
      if(g.v[q[0]]&&!bad){
        if(g.depth!=depth||(g.lc&&g.rc)||g.l.count()>12||g.r.count()>12||g.debts.size()>=4)bad=true;
        else {g.v.reset(q[0]);ostringstream debt;debt<<t<<":"<<classical<<":"<<str(g.l)<<":"<<g.lc<<":"<<str(g.r)<<":"<<g.rc;g.debts.push_back(debt.str());projected++;}
      }
      if(bad||g.v.none()){pool[j]=move(pool.back());pool.pop_back();}
      else j++;
    }
    continue;
  }
  if(base==1||base==18||base==3){pool.clear();continue;}
  if(base>=64)continue; // candidate unconditional; pure classical bit writes commute
  U a=q[0],b=q[1],c=q[2];
  bool win=false;
  if(op==48){
    U vals[3]={a,b,c};
    for(auto &g:pool){
      if(g.depth!=depth||g.v.count()!=1)continue;
      for(int k=0;k<3;k++){
        U z=vals[k],x=vals[(k+1)%3],y=vals[(k+2)%3];
        auto xx=one(x),yy=one(y);
        auto equivalent=[&](const bitset<N>& l,bool v){return (!v&&(l==xx||l==yy))||(v&&l==(xx^yy));};
        if(!equivalent(g.l,g.lc)||!equivalent(g.r,g.rc)||(g.l==g.r&&g.lc==g.rc)||g.v[x]||g.v[y]||g.v[z])continue;
        out<<g.time<<"\t"<<t<<"\tmixed\t"<<g.a<<"\t"<<g.b<<"\t"<<g.c<<"\t"<<x<<"\t"<<y<<"\t"<<z<<"\t"<<str(g.v)<<"\t0\t\t0\n";
        if(!g.debts.empty()){cerr<<"projected_gate "<<g.time<<" -> "<<t<<" debts ";for(auto &d:g.debts)cerr<<d<<" ";cerr<<"\n";}win=true;merges++;longest=max(longest,t-g.time);break;
      }
      if(win)break;
    }
    if(win){pool.clear();continue;}
  }
  if(op==49){
   auto aa=one(a),bb=one(b),cc=one(c);
   for(auto &g:pool){
    checks++;
    if(g.depth!=depth)continue;
    auto equivalent=[&](const bitset<N>& l,bool k){return (!k&&(l==aa||l==bb))||(k&&l==(aa^bb));};
    if(equivalent(g.l,g.lc)&&equivalent(g.r,g.rc)&&!(g.l==g.r&&g.lc==g.rc)){
      auto delta=g.v^cc;
      if(delta.any()&&!delta[a]&&!delta[b]&&delta.count()<=12){
        out<<g.time<<"\t"<<t<<"\tfanout\t"<<g.a<<"\t"<<g.b<<"\t"<<g.c<<"\t"<<a<<"\t"<<b<<"\t"<<c<<"\t"<<str(delta)<<"\t0\t\t0\n";
        if(!g.debts.empty()){cerr<<"projected_gate "<<g.time<<" -> "<<t<<" debts ";for(auto &d:g.debts)cerr<<d<<" ";cerr<<"\n";}win=true;merges++;longest=max(longest,t-g.time);break;
      }
    }
    if(g.v!=cc)continue;
    if(equivalent(g.l,g.lc)&&equivalent(g.r,g.rc)&&!(g.l==g.r&&g.lc==g.rc)){
     out<<g.time<<"\t"<<t<<"\tcancel\t"<<g.a<<"\t"<<g.b<<"\t"<<g.c<<"\t"<<a<<"\t"<<b<<"\t"<<c<<"\t"<<str(g.l)<<"\t"<<g.lc<<"\t"<<str(g.r)<<"\t"<<g.rc<<"\n";
     if(!g.debts.empty()){cerr<<"projected_gate "<<g.time<<" -> "<<t<<" debts ";for(auto &d:g.debts)cerr<<d<<" ";cerr<<"\n";}win=true;wins++;longest=max(longest,t-g.time);break;
    }
    // Shared covector with one of current controls, other covector
    // differs: products sum to common*(other+current).
    for(bool swapg:{false,true}){
     auto &l=swapg?g.r:g.l;auto &r=swapg?g.l:g.r;
     bool lc=swapg?g.rc:g.lc,rc=swapg?g.lc:g.rc;
     U common=0,other=0;
     if(!lc&&l==aa){common=a;other=b;}else if(!lc&&l==bb){common=b;other=a;}else continue;
     auto comb=r^one(other);
     if(comb[c]||comb[common]||comb.none())continue;
     // require one nonzero parity; exact synthesized wrapper cost bounded
     if(comb.count()>8)continue;
     out<<g.time<<"\t"<<t<<"\tmerge\t"<<g.a<<"\t"<<g.b<<"\t"<<g.c<<"\t"<<common<<"\t"<<other<<"\t"<<c<<"\t"<<str(comb)<<"\t"<<rc<<"\t"<<"\t0\n";
     if(!g.debts.empty()){cerr<<"projected_gate "<<g.time<<" -> "<<t<<" debts ";for(auto &d:g.debts)cerr<<d<<" ";cerr<<"\n";}win=true;merges++;longest=max(longest,t-g.time);break;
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
       case 17:valid=!g.l[a]&&!g.r[a];break;
       case 33:valid=!g.l[b]&&!g.r[b]&&!g.v[a];break;
       case 34:valid=(g.l[a]==g.l[b])&&(g.r[a]==g.r[b])&&(g.v[a]==g.v[b]);break;
       case 16:valid=!g.v[a];break;
       case 32:valid=!g.v[a]&&!g.v[b];break;
       case 48:valid=!g.v[a]&&!g.v[b]&&!g.v[c];break;
       case 49:valid=!g.v[a]&&!g.v[b]&&!g.l[c]&&!g.r[c];break;
       case 50:valid=!g.v[a]&&!g.v[b]&&!g.v[c]&&!g.l[b]&&!g.r[b]&&!g.l[c]&&!g.r[c];break;
       default:valid=false;
       }
   } else switch(base){
    case 0:case 6:break;
    case 17:g.lc^=g.l[a];g.rc^=g.r[a];break;
    case 33:g.l[a]=g.l[a]^g.l[b];g.r[a]=g.r[a]^g.r[b];g.v[b]=g.v[b]^g.v[a];break;
    case 34:{bool z=g.l[a];g.l[a]=g.l[b];g.l[b]=z;z=g.r[a];g.r[a]=g.r[b];g.r[b]=z;z=g.v[a];g.v[a]=g.v[b];g.v[b]=z;break;}
    case 16:valid=!g.v[a];break;
    case 32:valid=!g.v[a]&&!g.v[b];break;
    case 48:valid=!g.v[a]&&!g.v[b]&&!g.v[c];break;
    case 49:valid=!g.v[a]&&!g.v[b]&&!g.l[c]&&!g.r[c];break;
    case 50:valid=!g.v[a]&&!g.v[b]&&!g.v[c]&&!g.l[b]&&!g.r[b]&&!g.l[c]&&!g.r[c];break;
    default:valid=false;
   }
   if(!valid){pool[j]=move(pool.back());pool.pop_back();}else j++;
  }
  if(op==49){accepted++;if(pool.size()>=128)pool.erase(pool.begin());pool.push_back({t,one(a),one(b),one(c),false,false,a,b,c,depth,{}});}
 }
 for(int k=2;k<=9;k++)assert(ix[k]==len[k]);
 cout<<"ops "<<len[1]<<" considered "<<accepted<<" candidate_comparisons "<<checks<<" cancels "<<wins<<" merges "<<merges<<" sinks "<<sinks<<" T saving "<<2*wins+merges+sinks<<" projected_HMR_crossings "<<projected<<" longest "<<longest<<"\n";
}
