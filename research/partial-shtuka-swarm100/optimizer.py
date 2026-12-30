"""Proof-gated exact structural optimization of literal commuting quadratic
windows. No trusted external field labels. Identity of all dirty-input ANFs
is checked independently of the optimizer. Gates: X17 CX33 SWAP34 CCX49."""
from functools import lru_cache
from collections import Counter,defaultdict
from itertools import product

ALLOWED={17:1,33:2,34:2,49:3}
def canonical(g):
 o,*q=g
 if len(q)!=ALLOWED.get(o) or len(set(q))!=len(q):raise ValueError('gate arity or alias')
 if any(not isinstance(i,int) or i<0 for i in q):raise ValueError('wire')
 if o==34:q=sorted(q)
 if o==49:q[:2]=sorted(q[:2])
 return o,*q
def metrics(g):
 c=Counter(x[0]for x in g)
 return c[49],len(g),c[33]+3*c[34]
def dominates(a,b):
 return a[0]<=b[0] and a[1]<b[1] and a[2]<=b[2]
def bits(x):
 while x:
  z=x&-x;yield z.bit_length()-1;x^=z
def support(g):
 return sum(1<<x for x in g[1:])
def gate_rw(g):
 o,*q=g
 if o==17:return 0,1<<q[0],0
 if o==33:return 1<<q[0],1<<q[1],0
 if o==49:return (1<<q[0])|(1<<q[1]),1<<q[2],0
 s=support(g);return s,s,s
def commuting(a,b):
 if a==b:return True
 r,w,u=gate_rw(a);R,W,U=gate_rw(b)
 # SWAPs conservatively commute only on disjoint supports (or identical).
 return not ((r&W)|(w&R)|(u&(R|W))|(U&(r|w)))
def prune(g,cap=512):
 out=[];rw=[]
 for e in g:
  x=canonical(e);r,w,u=gate_rw(x);hit=-1
  for i in range(len(out)-1,max(-1,len(out)-cap-1),-1):
   if x==out[i]:hit=i;break
   R,W,U=rw[i]
   if (r&W)|(w&R)|(u&(R|W))|(U&(r|w)):break
  if hit<0:out.append(x);rw.append((r,w,u))
  else:out.pop(hit);rw.pop(hit)
 return out
def sweep(g,reverse=False):
 if reverse:return list(reversed(sweep(list(reversed(g)))))
 out=[];run=[]
 for stamp in g:
  if stamp[0]!=49:run.append(stamp);continue
  stay=[];move=[];R=W=U=0;sr,sw,su=gate_rw(stamp)
  for a in reversed(run):
   r,w,u=gate_rw(a)
   if not ((r&sw)|(w&sr)|(u&(sr|sw))|(su&(r|w))|(r&W)|(w&R)|(u&(R|W))|(U&(r|w))):move.append(a)
   else:stay.append(a);R|=r;W|=w;U|=u
  out.extend(reversed(stay));out.append(stamp);run=list(reversed(move))
 out.extend(run);return out
def rows_apply(A,g):
 A=list(A);C=0
 for o,*q in g:
  if o==33:
   a,b=q;A[b]^=A[a];C^=((C>>a)&1)<<b
  elif o==34:
   a,b=q;A[a],A[b]=A[b],A[a]
   if ((C>>a)^(C>>b))&1:C^=(1<<a)|(1<<b)
  elif o==17:C^=1<<q[0]
  else:raise ValueError('not affine')
 return tuple(A),C
def transpose(A):
 return tuple(sum(((v>>i)&1)<<j for j,v in enumerate(A))for i in range(len(A)))
def reduce_rows(A,style=0):
 n=len(A);A=list(A);g=[]
 if style==0:
  for j in range(n):
   i=next((k for k in range(j,n)if A[k]>>j&1),None)
   if i is None:raise ValueError('singular')
   if i!=j:A[i],A[j]=A[j],A[i];g.append((34,i,j))
   for k in range(n):
    if k!=j and A[k]>>j&1:A[k]^=A[j];g.append((33,j,k))
 else:
  # Zeroed pivot columns on all remaining rows; defer row swaps.
  free=set(range(n));cols=set(range(n))
  while cols:
   if style==1:j=min(cols,key=lambda j:(sum((v>>j)&1 for v in A),j))
   elif style==2:j=min(cols,key=lambda j:(-sum((v>>j)&1 for v in A),j))
   else:j=min(cols)
   pvs=[i for i in sorted(free)if A[i]>>j&1]
   if not pvs:raise ValueError('singular free rows')
   hit=[i for i,v in enumerate(A)if v>>j&1]
   def cost(p):
    z=A[p]
    return (sum((A[i]^z).bit_count()-A[i].bit_count()for i in hit if i!=p)+(z.bit_count()if style!=2 else 0),p)
   p=min(pvs,key=cost)
   for i in hit:
    if i!=p:A[i]^=A[p];g.append((33,p,i))
   free.remove(p);cols.remove(j)
  for i in range(n):
   if A[i]!=1<<i:
    j=A.index(1<<i);A[i],A[j]=A[j],A[i];g.append((34,i,j))
 if A!=[1<<i for i in range(n)]:raise AssertionError('row reduction')
 return g
@lru_cache(maxsize=16384)
def portfolio(A):
 n=len(A);I=tuple(1<<i for i in range(n));result=[]
 for style in range(4 if n<=32 else 2):
  r=reduce_rows(A,style)
  for h in (r,[(o,b,a)for o,a,b in reversed(reduce_rows(transpose(A),style))]):
   if rows_apply(A,h)[0]!=I:raise AssertionError('transpose elimination')
   g=list(reversed(h))
   if rows_apply(I,g)[0]!=A:raise AssertionError('affine realization')
   result.append(tuple(g))
 return tuple(result)
def linear_runs(g,cap=128):
 out=[];run=[]
 def flush():
  if not run:return
  # Graph connected components of CX/SWAP + singleton X; distinct commute.
  parent={}
  def find(a):
   parent.setdefault(a,a)
   x=a
   while parent[x]!=x:x=parent[x]
   while parent[a]!=a:b=parent[a];parent[a]=x;a=b
   return x
  for e in run:
   q=e[1:];a=find(q[0])
   if len(q)==2:parent[a]=find(q[1])
  parts=defaultdict(list)
  for e in run:parts[find(e[1])].append(e)
  for p in parts.values():
   if len(p)<4:out.extend(p);continue
   ids=sorted({i for e in p for i in e[1:]});n=len(ids)
   if n>cap:out.extend(p);continue
   loc={v:i for i,v in enumerate(ids)}
   gp=[(o,*(loc[x]for x in q))for o,*q in p];A,C=rows_apply(tuple(1<<i for i in range(n)),gp)
   target=metrics(p);best=p
   for L in portfolio(A):
    ng=list(L)+[(17,i)for i in bits(C)];m=metrics(ng)
    if m[1]<metrics(best)[1] and m[2]<=target[2]:
     assert rows_apply(tuple(1<<i for i in range(n)),ng)==(A,C)
     best=[(o,*(ids[x]for x in q))for o,*q in ng]
   out.extend(best)
  run.clear()
 for e in g:
  if e[0] in (17,33,34):run.append(e)
  else:flush();out.append(e)
 flush();return out
def evaluate_anf(g,ids):
 # Independent exact full dirty ANF. Monomials packed into coefficient bitset;
 # constant index 0, linear 1..n, pair index from triangular layout.
 n=len(ids);pos={x:i for i,x in enumerate(ids)};s=[1<<(i+1)for i in range(n)]
 affine_limit=(1<<(n+1))-1
 def pair(i,j):
  if i==0:return j
  if j==0 or i==j:return i
  a,b=sorted((i-1,j-1));return 1+n+a*(2*n-a-1)//2+(b-a-1)
 for o,*q in g:
  q=[pos[x]for x in q]
  if o==17:s[q[0]]^=1
  elif o==33:s[q[1]]^=s[q[0]]
  elif o==34:s[q[0]],s[q[1]]=s[q[1]],s[q[0]]
  elif o==49:
   a,b,t=q;x,y=s[a],s[b]
   if x&~affine_limit or y&~affine_limit:raise ValueError('nonaffine nonlinear input')
   z=0
   for i in bits(x):
    for j in bits(y):z^=1<<pair(i,j)
   s[t]^=z
  else:raise ValueError('unsupported opcode')
 return tuple(s)
def verify_anf(source,candidate):
 ids=sorted(set(x for g in source for x in g[1:])|set(x for g in candidate for x in g[1:]))
 # Refuse any newly introduced wire, even if restoration might be exact.
 assert {x for e in candidate for x in e[1:]}<={x for e in source for x in e[1:]}
 a=evaluate_anf(source,ids);b=evaluate_anf(candidate,ids)
 if a!=b:raise ValueError('whole dirty ANF mismatch')
 return len(ids),sum(x.bit_count() for x in a)
def closure(g,full=True):
 g=prune(g)
 return prune(linear_runs(g)) if full else g
def optimize(source,rounds=4):
 old=[tuple(x)for x in source];g=[canonical(x)for x in old];base=metrics(g);chain=[]
 for i in range(rounds):
  # Explore both sweep directions and combined paths. Each path consumes only
  # self-inverse literal operations; strict Pareto check after complete path.
  best=g;ref=metrics(g);pool=[closure(g),closure(g,False)]
  R=closure(sweep(g));L=closure(sweep(g,True));pool += [R,L,closure(sweep(R,True)),closure(sweep(L)),closure(sweep(R)),closure(sweep(L,True))]
  for h in pool:
   m=metrics(h)
   if dominates(m,ref) and (len(h),m[2],m[0])<(len(best),metrics(best)[2],metrics(best)[0]):best=h
  if not dominates(metrics(best),ref):break
  v=verify_anf(old,best);chain.append(dict(round=i+1,before=ref,after=metrics(best),anf_wires=v[0],anf_terms=v[1]));g=best
 assert metrics(g)[0]<=base[0] and metrics(g)[1]<=base[1] and metrics(g)[2]<=base[2]
 if len(g)<len(old):v=verify_anf(old,g)
 else:g=old;v=None
 return g,dict(before=base,after=metrics(g),rounds=chain,source_anf_verified=bool(v),verified_wires=v[0]if v else 0,verified_terms=v[1]if v else 0,bounded_round_cap=rounds,plateau=len(chain)<rounds)
if __name__=='__main__':
 # Positive + tamper controls over arbitrary dirty output.
 a=[(33,0,1),(49,1,2,4),(33,0,1),(33,0,1),(49,1,3,4),(33,0,1)]
 b,r=optimize(a);assert len(b)==4;assert verify_anf(a,b)
 try:verify_anf(a,b[:-1])
 except ValueError:pass
 else:raise AssertionError('tamper accepted')
 print(r)
