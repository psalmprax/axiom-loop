import sys,re,itertools,json
from pathlib import Path
lines=[x.split()for x in Path(sys.argv[1]).read_text().splitlines()];a,b=map(int,sys.argv[2:4]);src=tuple(map(int,sys.argv[4].split(',')));others=tuple(map(int,sys.argv[5].split(',')));qs=src+others;ALL=(1<<64)-1
ops=[]
for line in lines:
 i=int(line[0]);
 if not a<=i<b:continue
 if 110493903<=i<110493907 or 110493908<=i<110493944:continue
 op=int(line[2]);groups=re.findall(r'\[([\d, ]*)\]', ' '.join(line[3:]));q=tuple(map(int,groups[0].split(',')))if groups[0]else ();ops.append((i,op,q))
V={q:sum(((x>>j)&1)<<x for x in range(64))for j,q in enumerate(src)};V.update({q:0 for q in others});states=[];T=[]
for i,op,q in ops:
 states.append(V.copy())
 if op==49:
  x,y,t=q;V[t]^=V[x]&V[y];T.append(len(states)-1)
 elif op==33:x,t=q;V[t]^=V[x]
 elif op==34:x,y=q;V[x],V[y]=V[y],V[x]
 elif op==17:V[q[0]]^=ALL
 elif op==80:V[q[0]]=0
 else:raise ValueError(op)
states.append(V.copy())
class B:
 def __init__(self,vs=()):self.v={};[self.add(x)for x in vs]
 def red(self,x,m=0):
  for p,(y,z)in sorted(self.v.items(),reverse=True):
   if x>>p&1:x^=y;m^=z
  return x,m
 def add(self,x,m=0):
  x,m=self.red(x,m)
  if x:self.v[x.bit_length()-1]=(x,m);return True
  return False
 def __len__(self):return len(self.v)
 def basis(self):return [x for x,m in self.v.values()]
def common(S,T):
 # relations: reduce each T basis modulo S, keep independent combinations
 Q=B();I=B();Tv=T.basis()
 for i,v in enumerate(Tv):
  r,m=Q.red(S.red(v)[0],1<<i)
  if r:Q.add(r,m)
  else:
   x=0
   for j,w in enumerate(Tv):
    if m>>j&1:x^=w
   I.add(x)
 return I
rows=[]
for n in (2,3,4,5):
 for j in range(len(T)-n+1):
  lo,hi=T[j],T[j+n-1]+1
  if any(o==80 for i,o,q in ops[lo:hi]):continue
  S=B([ALL,*states[lo].values()]);E=B([ALL,*states[hi].values()]);I=common(S,E)
  d1,d2=len(S)-len(I),len(E)-len(I)
  print('window',n,ops[lo][0],ops[hi-1][0]+1,'ranks',len(S),len(E),len(I),'codi',d1,d2)
  row={'start':ops[lo][0],'end':ops[hi-1][0]+1,'CCX':n,'input_rank':len(S),'output_rank':len(E),'common_rank':len(I),'codim':[d1,d2],'source_state':states[lo],'target_state':states[hi],'retained':I.basis()}
  if d1<=1 and d2<=1:
   h=next((x for x in S.basis()if I.red(x)[0]),0);hp=next((x for x in E.basis()if I.red(x)[0]),0)
   row['single_product_target']=I.red(h^hp)[0];row['h']=h;row['hprime']=hp
  rows.append(row)
json.dump({'source':src,'others':others,'rows':rows},open(sys.argv[6],'w'),indent=2)
