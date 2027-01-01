/* Exact local GF(2) parity-frame resynthesis between nonlinear observation
   markers. Each window uses <=4 movable rows, shortest-path search on
   GL(m,2) with zero-cost marker consumption. Independent windows are
   admitted by maximum-saving interval scheduling. */
#include <array>
#include <vector>
#include <deque>
#include <algorithm>
#include <cassert>
#include <fstream>
#include <iostream>
#include <chrono>
#include <set>
#include <unordered_map>
#include <cstdint>
#include <limits>
using E=std::array<int,3>; using Seq=std::vector<E>; // type0(row addition a->b), type1(marker id,pivot)
struct Win{int l,r,oldc,newc,m,markers;Seq result;long long states;bool complete=true;};
int cxcount(const Seq&s){int n=0;for(auto e:s)n+=e[0]==0;return n;}
using U=uint64_t;
U identity(int m){U z=0;for(int i=0;i<m;i++)z|=U(1)<<(m*i+i);return z;}
int row(U x,int i,int m){return(x>>(m*i))&((1<<m)-1);}
U apply(U x,int a,int b,int m){return x^(U(row(x,a,m))<<(m*b));}
bool eqseq(const Seq&a,const Seq&b){return a==b;}
struct Mark{int id,desired,oldp;bool outside;};
Win solve(const Seq&s,int l,int r,int mask){
 int wires[4],m=0,local[12];std::fill(local,local+12,-1);for(int i=0;i<12;i++)if(mask>>i&1){assert(m<4);local[i]=m;wires[m++]=i;}
 assert(m>=2);int oldc=0,start=identity(m),finish=start;std::vector<Mark>marks;
 for(int i=l;i<r;i++){auto e=s[i];if(e[0]==0){int a=local[e[1]],b=local[e[2]];assert(a>=0&&b>=0);finish=apply(finish,a,b,m);oldc++;}
  else{int q=local[e[2]];marks.push_back({e[1],q>=0?row(finish,q,m):0,e[2],q<0});}}
 int nmat=1<<(m*m),n=(marks.size()+1)*nmat,goal=int(marks.size())*nmat+finish,source=start;
 // BFS distance counts CX operations only. Marker edges cost zero.
 // Only shorter paths are explored; parent chain captures actual operations.
 std::vector<int16_t>d(n,-1);std::vector<int>parent(n,-1);std::vector<int8_t>op(n,-1);
 std::deque<int>q;q.push_back(source);d[source]=0;long long states=0;int found=-1;
 while(!q.empty()){
  int id=q.front();q.pop_front();int dist=d[id],p=id/nmat,mat=id%nmat;states++;
  if(id==goal){found=id;break;}
  if(p<(int)marks.size()){
   Mark mk=marks[p];
   if(mk.outside){int v=id+nmat;if(d[v]<0||dist<d[v]){d[v]=dist;parent[v]=id;op[v]=16;q.push_front(v);}}
   else for(int a=0;a<m;a++)if(row(mat,a,m)==mk.desired){int v=id+nmat;if(d[v]<0||dist<d[v]){d[v]=dist;parent[v]=id;op[v]=16+a;q.push_front(v);}}
  }
  if(dist+1>=oldc)continue;
  for(int a=0;a<m;a++)for(int b=0;b<m;b++)if(a!=b){
   int v=p*nmat+apply(mat,a,b,m);if(d[v]<0||dist+1<d[v]){d[v]=dist+1;parent[v]=id;op[v]=a*4+b;q.push_back(v);}
  }
 }
 Win w{l,r,oldc,oldc,m,(int)marks.size(),{},states};
 if(found<0)return w;
 w.newc=d[goal];assert(w.newc<oldc);
 for(int id=goal;id!=source;id=parent[id]){
  int p=id/nmat,x=op[id];assert(x>=0);
  if(x>=16){auto mk=marks[p-1];int a=mk.outside?mk.oldp:wires[x-16];w.result.push_back({1,mk.id,a});}
  else w.result.push_back({0,wires[x/4],wires[x%4]});
 }
 std::reverse(w.result.begin(),w.result.end());assert(cxcount(w.result)==w.newc);
 // Independent local replay of endpoint/marker rows.
 int f=start,j=0;for(auto e:w.result){if(e[0]==0)f=apply(f,local[e[1]],local[e[2]],m);else{auto mk=marks[j++];assert(e[1]==mk.id);if(mk.outside)assert(e[2]==mk.oldp);else assert(row(f,local[e[2]],m)==mk.desired);}}
 assert(f==finish&&j==(int)marks.size());return w;
}
struct Node{int dist;U parent;int op;};
using Map=std::unordered_map<U,Node>;
const U NONE=std::numeric_limits<U>::max();
struct Search{Map seen;bool complete=true;long long visits=0;};
Search bounded(U source,int radius,int m,const std::vector<Mark>&marks,bool backward,long long cap){
 Search r;const int bits=m*m;const U mask=(U(1)<<bits)-1;
 std::deque<U>queue;queue.push_back(source);r.seen.emplace(source,Node{0,NONE,-1});
 auto push=[&](U v,int d,U x,int op,bool zero){auto i=r.seen.find(v);if(i==r.seen.end()){r.seen.emplace(v,Node{d,x,op});if((long long)r.seen.size()>cap)r.complete=false;}else if(i->second.dist>d)i->second={d,x,op};else return;if(zero)queue.push_front(v);else queue.push_back(v);};
 while(!queue.empty()&&r.complete){
  U id=queue.front();queue.pop_front();int dist=r.seen.at(id).dist,p=id>>bits;U mat=id&mask;r.visits++;
  int mi=backward?p-1:p;int step=backward?-1:1;
  if(mi>=0&&mi<(int)marks.size()){
   Mark mk=marks[mi];U v=(U(p+step)<<bits)|mat;
   if(mk.outside)push(v,dist,id,36,true);
   else for(int a=0;a<m;a++)if(row(mat,a,m)==mk.desired)push(v,dist,id,36+a,true);
  }
  if(dist>=radius)continue;
  for(int a=0;a<m;a++)for(int b=0;b<m;b++)if(a!=b)push((U(p)<<bits)|apply(mat,a,b,m),dist+1,id,a*6+b,false);
 }
 return r;
}
Win sparse_solve(const Seq&s,int l,int r,int mask,long long cap){
 int wires[6],m=0,local[12];std::fill(local,local+12,-1);for(int i=0;i<12;i++)if(mask>>i&1){assert(m<6);local[i]=m;wires[m++]=i;}assert(m>=2);
 int oldc=0;U start=identity(m),finish=start;std::vector<Mark>marks;
 for(int i=l;i<r;i++){auto e=s[i];if(e[0]==0){int a=local[e[1]],b=local[e[2]];assert(a>=0&&b>=0);finish=apply(finish,a,b,m);oldc++;}
  else{int q=local[e[2]];marks.push_back({e[1],q>=0?row(finish,q,m):0,e[2],q<0});}}
 int bits=m*m;U goal=(U(marks.size())<<bits)|finish,source=start;
 int rf=(oldc-1)/2,rb=oldc-1-rf;
 Search A=bounded(source,rf,m,marks,false,cap),B=bounded(goal,rb,m,marks,true,cap);
 Win w{l,r,oldc,oldc,m,(int)marks.size(),{},A.visits+B.visits,A.complete&&B.complete};
 U meet=NONE;int best=oldc;
 // Even capped searches can produce a valid shorter path; only report
 // minimality/no-win when both bounded sides are complete.
 for(auto&kv:A.seen){auto it=B.seen.find(kv.first);if(it!=B.seen.end()){
  int cost=kv.second.dist+it->second.dist;if(cost<best||(cost==best&&cost<oldc&&kv.first<meet)){best=cost;meet=kv.first;}
 }}
 if(meet==NONE)return w;w.newc=best;Seq prefix,suffix;
 for(U id=meet;id!=source;){auto n=A.seen.at(id);int x=n.op,p=id>>bits;assert(x>=0);if(x>=36){auto mk=marks[p-1];prefix.push_back({1,mk.id,mk.outside?mk.oldp:wires[x-36]});}else prefix.push_back({0,wires[x/6],wires[x%6]});id=n.parent;}
 std::reverse(prefix.begin(),prefix.end());
 for(U id=meet;id!=goal;){auto n=B.seen.at(id);int x=n.op,p=id>>bits;assert(x>=0);if(x>=36){auto mk=marks[p];suffix.push_back({1,mk.id,mk.outside?mk.oldp:wires[x-36]});}else suffix.push_back({0,wires[x/6],wires[x%6]});id=n.parent;}
 w.result=prefix;w.result.insert(w.result.end(),suffix.begin(),suffix.end());assert(cxcount(w.result)==w.newc);
 U f=start;int j=0;for(auto e:w.result){if(e[0]==0)f=apply(f,local[e[1]],local[e[2]],m);else{auto mk=marks[j++];assert(e[1]==mk.id);if(mk.outside)assert(e[2]==mk.oldp);else assert(row(f,local[e[2]],m)==mk.desired);}}
 assert(f==finish&&j==(int)marks.size());return w;
}

std::vector<Win> candidates(const Seq&s,int maxcx,int maxevents,int mincx,long long&states,long long&queries,long long&truncated){
 std::vector<Win>w;int n=s.size();
 for(int l=0;l<n;l++)if(s[l][0]==0){
  int mask=0,cx=0;
  for(int r=l+1;r<=n&&r-l<=maxevents;r++){
   auto e=s[r-1];if(e[0]==0){mask|=(1<<e[1])|(1<<e[2]);cx++;}
   int m=__builtin_popcount(unsigned(mask));if(m>6||cx>maxcx)break;
   if(e[0]!=0||cx<mincx||((m==6)&&cx>(maxcx<=8?7:9)))continue;
   Win z=m<=4?solve(s,l,r,mask):sparse_solve(s,l,r,mask,150000);states+=z.states;queries++;if(!z.complete)truncated++;if(z.newc<z.oldc)w.push_back(std::move(z));
  }
 }
 return w;
}
Seq optimize(Seq s,int rounds,int maxcx,int maxevents){
 auto start=std::chrono::steady_clock::now();int initial=cxcount(s);long long totalstates=0,totalqueries=0,totalwins=0,totaladmitted=0,totaltruncated=0;
 for(int round=0;round<rounds;round++){
  long long states=0,queries=0,truncated=0;auto w=candidates(s,maxcx,maxevents,3,states,queries,truncated);totaltruncated+=truncated;totalstates+=states;totalqueries+=queries;totalwins+=w.size();
  int n=s.size();std::vector<std::vector<int>>at(n+1);for(int i=0;i<(int)w.size();i++)at[w[i].r].push_back(i);
  std::vector<int>dp(n+1),prev(n+1,-1),win(n+1,-1);
  for(int r=1;r<=n;r++){dp[r]=dp[r-1];prev[r]=r-1;for(int i:at[r]){auto z=w[i];int v=dp[z.l]+z.oldc-z.newc;if(v>dp[r]){dp[r]=v;prev[r]=z.l;win[r]=i;}}}
  if(!dp[n]){std::cout<<"round "<<round<<" cx "<<cxcount(s)<<" windows "<<queries<<" wins "<<w.size()<<" admitted 0 states "<<states<<"\n";break;}
  std::vector<int>chosen;for(int r=n;r>0;r=prev[r])if(win[r]>=0)chosen.push_back(win[r]);std::reverse(chosen.begin(),chosen.end());
  Seq next;int pos=0;for(int i:chosen){auto&z=w[i];assert(z.l>=pos);next.insert(next.end(),s.begin()+pos,s.begin()+z.l);next.insert(next.end(),z.result.begin(),z.result.end());pos=z.r;}next.insert(next.end(),s.begin()+pos,s.end());
  assert(cxcount(s)-cxcount(next)==dp[n]);s=std::move(next);totaladmitted+=chosen.size();
  std::cout<<"round "<<round<<" cx "<<cxcount(s)<<" windows "<<queries<<" wins "<<w.size()<<" admitted "<<chosen.size()<<" states "<<states<<" truncated "<<truncated<<"\n";
 }
 std::cout<<"initial "<<initial<<" final "<<cxcount(s)<<" exact_windows "<<totalqueries<<" visited_nodes "<<totalstates<<" exact_wins "<<totalwins<<" admitted_disjoint "<<totaladmitted<<" truncated "<<totaltruncated<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;return s;
}
int main(int argc,char**argv){
 std::ifstream in(argv[1]);Seq s;for(int op,a,b;in>>op>>a>>b;)s.push_back({op,a,b});
 int rounds=argc>3?atoi(argv[3]):4,maxcx=argc>4?atoi(argv[4]):8,maxevents=argc>5?atoi(argv[5]):20;
 auto n=optimize(s,rounds,maxcx,maxevents);std::ofstream out(argv[2]);for(auto e:n)out<<e[0]<<" "<<e[1]<<" "<<e[2]<<"\n";
}
