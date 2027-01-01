/* R6 joint nonlinear observation order resynthesis. Reuse R5 exact bounded
   shortest-path machinery, but permit a common adjacent CCX-marker exchange
   across all three independent parity banks. Admit only strict total CX
   reductions, with exact endpoint and marker values in each bank. */
#define main r5_window_unused_main
#include "window_resynth_r5.cpp"
#undef main
#include <tuple>
struct Choice{Win w;long long trials=0,states=0,truncated=0;bool feasible=false;};
Win swapped(const Seq&s,int l,int r,int mask,int slack,long long cap){
 int wires[6],m=0,local[12];std::fill(local,local+12,-1);for(int i=0;i<12;i++)if(mask>>i&1){assert(m<6);local[i]=m;wires[m++]=i;}
 int oldc=0;U start=identity(m),finish=start;std::vector<Mark>marks;
 for(int i=l;i<r;i++){auto e=s[i];if(e[0]==0){int a=local[e[1]],b=local[e[2]];assert(a>=0&&b>=0);finish=apply(finish,a,b,m);oldc++;}
  else{int q=local[e[2]];marks.push_back({e[1],q>=0?row(finish,q,m):0,e[2],q<0});}}
 assert(marks.size()==2);std::swap(marks[0],marks[1]);Win w{l,r,oldc,9999,m,2,{},0,true};
 if(m==0){assert(oldc==0);w.newc=0;w.result={{1,marks[0].id,marks[0].oldp},{1,marks[1].id,marks[1].oldp}};return w;}
 assert(m>=2);int bits=m*m;U goal=(U(marks.size())<<bits)|finish,source=start;int maxc=oldc+slack,rf=maxc/2,rb=maxc-rf;
 Search A=bounded(source,rf,m,marks,false,cap),B=bounded(goal,rb,m,marks,true,cap);
 w.states=A.visits+B.visits;w.complete=A.complete&&B.complete;U meet=NONE;int best=maxc+1;
 for(auto&kv:A.seen){auto it=B.seen.find(kv.first);if(it!=B.seen.end()){int v=kv.second.dist+it->second.dist;if(v<best||(v==best&&kv.first<meet)){best=v;meet=kv.first;}}}
 if(meet==NONE)return w;w.newc=best;Seq prefix,suffix;
 for(U id=meet;id!=source;){auto n=A.seen.at(id);int x=n.op,p=id>>bits;assert(x>=0);if(x>=36){auto mk=marks[p-1];prefix.push_back({1,mk.id,mk.outside?mk.oldp:wires[x-36]});}else prefix.push_back({0,wires[x/6],wires[x%6]});id=n.parent;}
 std::reverse(prefix.begin(),prefix.end());
 for(U id=meet;id!=goal;){auto n=B.seen.at(id);int x=n.op,p=id>>bits;assert(x>=0);if(x>=36){auto mk=marks[p];suffix.push_back({1,mk.id,mk.outside?mk.oldp:wires[x-36]});}else suffix.push_back({0,wires[x/6],wires[x%6]});id=n.parent;}
 w.result=prefix;w.result.insert(w.result.end(),suffix.begin(),suffix.end());assert(cxcount(w.result)==w.newc);
 U f=start;int j=0;for(auto e:w.result){if(e[0]==0)f=apply(f,local[e[1]],local[e[2]],m);else{auto mk=marks[j++];assert(e[1]==mk.id);if(mk.outside)assert(e[2]==mk.oldp);else assert(row(f,local[e[2]],m)==mk.desired);}}
 assert(f==finish&&j==2);return w;
}
Choice examine(const Seq&s,int idx,int slack){
 std::vector<int>pos;for(int i=0;i<(int)s.size();i++)if(s[i][0]==1)pos.push_back(i);assert(idx+1<(int)pos.size());
 int x=pos[idx],y=pos[idx+1],lo=idx?pos[idx-1]+1:0,hi=idx+2<(int)pos.size()?pos[idx+2]:s.size();
 std::set<int>ls={x,std::max(lo,x-1),std::max(lo,x-2),lo};std::set<int>rs={y+1,std::min(hi,y+2),std::min(hi,y+3),hi};
 Choice result;int best=9999;
 for(int l:ls)for(int r:rs){
  int mask=0,oldc=0;for(int i=l;i<r;i++)if(s[i][0]==0){oldc++;mask|=(1<<s[i][1])|(1<<s[i][2]);}
  int m=__builtin_popcount(unsigned(mask));if(m>6||oldc>10||(m==6&&oldc+slack>9))continue;
  auto w=swapped(s,l,r,mask,slack,150000);result.trials++;result.states+=w.states;result.truncated+=!w.complete;
  if(w.newc==9999)continue;int delta=w.newc-w.oldc;
  if(delta<best||(delta==best&&w.result.size()<result.w.result.size())){best=delta;result.w=std::move(w);result.feasible=true;}
 }
 return result;
}
Seq splice(const Seq&s,const Win&w){Seq n;n.insert(n.end(),s.begin(),s.begin()+w.l);n.insert(n.end(),w.result.begin(),w.result.end());n.insert(n.end(),s.begin()+w.r,s.end());assert(cxcount(n)-cxcount(s)==w.newc-w.oldc);return n;}
std::vector<int>ord(const Seq&s){std::vector<int>a;for(auto e:s)if(e[0]==1)a.push_back(e[1]);return a;}
Seq compress_once(const Seq&s,long long&states,long long&queries,long long&trunc){
 long long ss=0,qq=0,tt=0;auto w=candidates(s,8,20,3,ss,qq,tt);states+=ss;queries+=qq;trunc+=tt;
 int n=s.size();std::vector<std::vector<int>>at(n+1);for(int i=0;i<(int)w.size();i++)at[w[i].r].push_back(i);
 std::vector<int>dp(n+1),prev(n+1,-1),win(n+1,-1);
 for(int r=1;r<=n;r++){dp[r]=dp[r-1];prev[r]=r-1;for(int i:at[r]){auto z=w[i];int v=dp[z.l]+z.oldc-z.newc;if(v>dp[r]){dp[r]=v;prev[r]=z.l;win[r]=i;}}}
 if(!dp[n])return s;std::vector<int>chosen;for(int r=n;r>0;r=prev[r])if(win[r]>=0)chosen.push_back(win[r]);std::reverse(chosen.begin(),chosen.end());
 Seq next;int pos=0;for(int i:chosen){auto&z=w[i];assert(z.l>=pos);next.insert(next.end(),s.begin()+pos,s.begin()+z.l);next.insert(next.end(),z.result.begin(),z.result.end());pos=z.r;}next.insert(next.end(),s.begin()+pos,s.end());
 assert(cxcount(s)-cxcount(next)==dp[n]);return next;
}
int count3(const std::array<Seq,3>&x){int n=0;for(auto&s:x)n+=cxcount(s);return n;}
int main(int argc,char**argv){
 std::array<Seq,3>x;for(int k=0;k<3;k++){std::ifstream in(argv[k+1]);for(int op,a,b;in>>op>>a>>b;)x[k].push_back({op,a,b});assert(ord(x[k]).size()==42);}
 int rounds=argc>7?atoi(argv[7]):8,slack=argc>8?atoi(argv[8]):1;long long totaltrials=0,totalstates=0,totaltrunc=0,totalproposals=0,totalfeasible=0,totalwins=0,neutral_trials=0,neutral_window_queries=0,neutral_window_states=0,neutral_truncated=0,neutral_wins=0;int initial=0;for(auto&s:x)initial+=cxcount(s);
 auto start=std::chrono::steady_clock::now();
 for(int round=0;round<rounds;round++){
  auto order=ord(x[0]);assert(ord(x[1])==order&&ord(x[2])==order);int chosen=-1,best=0;std::array<Choice,3>winner;std::vector<std::pair<int,std::array<Choice,3>>>neutral;
  for(int j=0;j<41;j++){
   totalproposals++;std::array<Choice,3>c;int delta=0;bool ok=true;
   for(int k=0;k<3;k++){c[k]=examine(x[k],j,slack);totaltrials+=c[k].trials;totalstates+=c[k].states;totaltrunc+=c[k].truncated;
    if(!c[k].feasible){ok=false;break;}delta+=c[k].w.newc-c[k].w.oldc;}
   if(ok){totalfeasible++;if(delta<0)totalwins++;if(delta<best){best=delta;chosen=j;winner=c;}if(delta==0)neutral.emplace_back(j,c);}
  }
  if(chosen<0){
   // Neutral joint exchange can create new exact CNOT reductions on the
   // immediate moving-row geometry; evaluate each concrete neutral successor
   // and perform one independent disjoint-window compression pass per bank.
   int current=count3(x),bestcount=current;std::array<Seq,3>bestnext;int ni=-1;
   for(auto&nc:neutral){neutral_trials++;std::array<Seq,3>trial;
    for(int k=0;k<3;k++){trial[k]=splice(x[k],nc.second[k].w);trial[k]=compress_once(trial[k],neutral_window_states,neutral_window_queries,neutral_truncated);}
    assert(ord(trial[0])==ord(trial[1])&&ord(trial[0])==ord(trial[2]));
    int c=count3(trial);if(c<bestcount){bestcount=c;bestnext=trial;ni=nc.first;}
   }
   if(ni<0){std::cout<<"round "<<round<<" no_strict_gain_after_neutral "<<neutral.size()<<"\n";break;}
   neutral_wins++;x=std::move(bestnext);std::cout<<"round "<<round<<" neutral_exchange "<<order[ni]<<" "<<order[ni+1]<<" then_compress saved "<<current-bestcount<<" cx "<<bestcount<<"\n";continue;
  }
  int a=order[chosen],b=order[chosen+1];std::swap(order[chosen],order[chosen+1]);
  for(int k=0;k<3;k++){x[k]=splice(x[k],winner[k].w);assert(ord(x[k])==order);}
  int count=0;for(auto&s:x)count+=cxcount(s);
  std::cout<<"round "<<round<<" exchanged "<<a<<" "<<b<<" saved "<<-best<<" cx "<<count<<"\n";
 }
 int final=0;for(int k=0;k<3;k++){std::ofstream out(argv[k+4]);for(auto e:x[k])out<<e[0]<<" "<<e[1]<<" "<<e[2]<<"\n";final+=cxcount(x[k]);}
 std::cout<<"initial "<<initial<<" final "<<final<<" joint_proposals "<<totalproposals<<" joint_feasible "<<totalfeasible<<" joint_wins "<<totalwins<<" window_trials "<<totaltrials<<" visited_nodes "<<totalstates<<" truncated "<<totaltrunc<<" neutral_trials "<<neutral_trials<<" neutral_window_queries "<<neutral_window_queries<<" neutral_window_states "<<neutral_window_states<<" neutral_truncated "<<neutral_truncated<<" neutral_wins "<<neutral_wins<<" seconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<std::endl;
}
