import sys,re,itertools,json
from pathlib import Path
lines=[x.split()for x in Path(sys.argv[1]).read_text().splitlines()];a,b=map(int,sys.argv[2:4]);src=tuple(map(int,sys.argv[4].split(',')));others=tuple(map(int,sys.argv[5].split(',')));qs=src+others;N=1<<len(src);ALL=(1<<N)-1
ops=[]
for line in lines:
 i=int(line[0]);dep=int(line[1]);
 if not a<=i<b:continue
 op=int(line[2]);groups=re.findall(r'\[([\d, ]*)\]', ' '.join(line[3:]));q=tuple(map(int,groups[0].split(',')))if groups[0]else ();bits=tuple(map(int,groups[1].split(',')))if groups[1]else ();ops.append((i,dep,op,q,bits))
V={q:sum(((x>>j)&1)<<x for x in range(N))for j,q in enumerate(src)};V.update({q:0 for q in others});hits=[];nCCX=0;guards={};phase={};stack=[];snap=[]
def affine_repr(term,target):
 B={}
 for i,q in enumerate((None,*qs)):
  if q==target:continue
  y=ALL if q is None else V[q];m=1<<i
  while y:
   p=y.bit_length()-1
   if p not in B:B[p]=(y,m);break
   v,r=B[p];y^=v;m^=r
 r=0
 while term:
  p=term.bit_length()-1
  if p not in B:return None
  v,m=B[p];term^=v;r^=m
 return tuple(q for i,q in enumerate((None,*qs))if r>>i&1)
for i,dep,op,q,bits in ops:
 if op==129:
  # all guarded paths are classical measurement corrections; execute one
  # branch symbolically and require value state returns on pop.
  stack.append(bits[0]);snap.append(V.copy());continue
 if op==1:
  old=snap.pop();stack.pop();assert old==V,(i,'branch not restored');continue
 if op==49:
  assert not stack
  x,y,t=q;term=V[x]&V[y];rep=affine_repr(term,t);nCCX+=1
  if rep is not None:hits.append((i,q,rep));print('AFFINE REPLACEMENT',i,q,rep,flush=True)
  V[t]^=term
 elif op==33:
  x,t=q;V[t]^=V[x]
 elif op==34:
  x,y=q;V[x],V[y]=V[y],V[x]
 elif op==17:V[q[0]]^=ALL
 elif op==80:
  assert not stack;guards[bits[0]]=i;phase[i]=V[q[0]];V[q[0]]=0
 elif op in (16,32):
  val=V[q[0]] if op==16 else V[q[0]]&V[q[1]]
  if stack:assert len(stack)==1;phase[guards[stack[0]]]^=val
  else:raise AssertionError(('unconditional phase',i))
 elif op in (144,160):
  val=V[q[0]] if op==144 else V[q[0]]&V[q[1]];phase[guards[bits[0]]]^=val
 else:raise AssertionError((i,op))
print('CCX',nCCX,'HMR',len(phase),'nonzero conditional phase debt',[(i,hex(v))for i,v in phase.items()if v],'hits',len(hits));print('outputs',[(q,hex(v))for q,v in V.items() if v]);
if len(sys.argv)>6:json.dump({'start':a,'end':b,'source':src,'others':others,'hits':hits,'ccx':nCCX,'phase_debt':{i:v for i,v in phase.items()},'output_truths':V},open(sys.argv[6],'w'),indent=2)
