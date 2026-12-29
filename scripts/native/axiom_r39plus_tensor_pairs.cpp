// Search two-term exact CP contractions: stable overlapping factors, same guard.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <map>
struct P{I pos;Event ev;I scope;};
W pairkey(int a,int b,int mode){if(a>b)swap(a,b);return (W(mode)<<20)|(W(a)<<10)|b;}
int main(int argc,char**argv){try{
 require(argc==3,"source output");Source s(argv[1]);ofstream out(argv[2]);
 vector<I> scopes{0};vector<int64_t> touch(s.nq,-1),write(s.nq,-1);map<W,P> seen;W matches=0,scans=0,ccx=0,ccz=0;vector<bool>used(s.ops,false);
 for(I i=0;i<s.ops;i++){
  auto e=s.next(i);if(e.op==129){scopes.push_back(i+1);continue;}if(e.op==1){scopes.pop_back();continue;}
  if(e.op==49||e.op==48){scans++;vector<pair<W,int>> keys;auto q=e.q;
   if(e.op==49){keys={{pairkey(q[0],q[1],0),2},{pairkey(q[0],q[2],1),1},{pairkey(q[1],q[2],1),0}};}
   else{keys={{pairkey(q[0],q[1],2),2},{pairkey(q[0],q[2],2),1},{pairkey(q[1],q[2],2),0}};}
   bool found=false;
   for(auto [key,ex]:keys){auto it=seen.find(key);if(it==seen.end())continue;auto p=it->second;if(p.scope!=scopes.back()||used[p.pos]||p.ev.op!=e.op)continue;
    int a=-1;for(int z:p.ev.q)if(z!=q[(ex+1)%3]&&z!=q[(ex+2)%3])a=z;
    if(a<0||a==q[ex])continue;bool safe=true;
    // Prior toggle can migrate only if target unobserved, controls unchanged.
    if(e.op==49){for(int k=0;k<2;k++)if(write[p.ev.q[k]]>(int64_t)p.pos)safe=false;if(touch[p.ev.q[2]]>(int64_t)p.pos)safe=false;}
    else for(int z:p.ev.q)if(write[z]>(int64_t)p.pos)safe=false;
    if(!safe)continue;
    // No target/control role alias; all four labels must be distinct.
    if(e.op==49&&((ex==2)!=(a==p.ev.q[2])))continue;
    // Prefix CNOT conjugates exactly the unmatched factor. When unmatched
    // is target, reversing direction is required.
    int c=a,d=q[ex];if(e.op==49&&ex==2)swap(c,d);
    out<<p.pos<<" "<<i<<" "<<e.op<<" "<<p.ev.q[0]<<" "<<p.ev.q[1]<<" "<<p.ev.q[2]<<" "<<q[0]<<" "<<q[1]<<" "<<q[2]<<" "<<c<<" "<<d<<" "<<scopes.back()<<"\n";
    used[p.pos]=used[i]=true;matches++;ccx+=e.op==49;ccz+=e.op==48;found=true;break;
   }
   if(!found)for(auto [key,ex]:keys)seen[key]={i,e,scopes.back()};
  }
  for(int j=0;j<e.k;j++)touch[e.q[j]]=i;
  if(e.base==17||e.base==33||e.base==49)write[e.q[e.k-1]]=i;
  else if(e.base==34||e.base==50)for(int j=e.k-2;j<e.k;j++)write[e.q[j]]=i;
  else if(e.base==80)write[e.q[0]]=i;
 }
 s.finish();cerr<<"scans="<<scans<<" matches="<<matches<<" CCX="<<ccx<<" CCZ="<<ccz<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
