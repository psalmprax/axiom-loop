"""Half-degree square-free amplitude conversion over actual GF(4096).
Host arithmetic experiment; operation counts are not emitted quantum gates.
"""
import numpy as np
from reciprocal_math import A as EXP,L,Q,M,PAR,vmul
from dataclasses import dataclass
from collections import Counter
import json
def trim(a):
 a=list(map(int,a))
 while a and not a[-1]:a.pop()
 return a
def add(a,b):
 c=[0]*max(len(a),len(b))
 for i,x in enumerate(a):c[i]^=x
 for i,x in enumerate(b):c[i]^=x
 return trim(c)
def fmul(x,y):
 return int(EXP[(int(L[x])+int(L[y]))%M]) if x and y else 0
def fsq(x):return int(EXP[2*int(L[x])%M])if x else 0
def fsqrt(x):return int(EXP[2048*int(L[x])%M])if x else 0
@dataclass
class Work:
 products:int=0
 inversions:int=0
 division_steps:int=0
 def mul(self,a,b):
  self.products+=1
  return fmul(a,b)
 def inv(self,x):
  assert x;self.inversions+=1
  return int(EXP[-int(L[x])%M])
 def poly(self,a,b):
  if not a or not b:return []
  c=[0]*(len(a)+len(b)-1)
  for i,x in enumerate(a):
   for j,y in enumerate(b):c[i+j]^=self.mul(x,y)
  return trim(c)
 def div(self,a,b,leading_inverse=None):
  a=trim(a);b=trim(b);assert b
  if len(a)<len(b):return [],a
  q=[0]*(len(a)-len(b)+1);iB=leading_inverse if leading_inverse is not None else (self.inv(b[-1]) if b[-1]!=1 else 1)
  while len(a)>=len(b):
   k=len(a)-len(b);q[k]=self.mul(a[-1],iB) if iB!=1 else a[-1]
   self.division_steps+=1
   # lead cancellation follows by design
   for i,x in enumerate(b[:-1]):a[i+k]^=self.mul(x,q[k])
   a.pop();a=trim(a)
  return trim(q),a
 def mod(self,a,b):return self.div(a,b)[1]
 def invmod(self,a,b):
  if len(b)==1:return []
  r,s=trim(b),self.mod(a,b);u,v=[],[1]
  while s:
   q,t=self.div(r,s);r,s=s,t;u,v=v,add(u,self.poly(q,v))
  assert len(r)==1 and r[0]
  if r[0]!=1:
   k=self.inv(r[0]);u=[self.mul(x,k)for x in u]
  return self.mod(u,b)
def split(p):return trim(fsqrt(c)for c in p[::2]),trim(fsqrt(c)for c in p[1::2])
def join(a,b):
 q=[0]*max(2*len(a)-1,2*len(b),0)
 for i,c in enumerate(a):q[2*i]=fsq(c)
 for i,c in enumerate(b):q[2*i+1]=fsq(c)
 return trim(q)
def div_exact(w,a,b):
 q,r=w.div(a,b);assert not r
 return q
def half(N,D,w=None):
 w=w or Work();A,B=split(D);C,F=split(N)
 assert B
 u=w.invmod(A,B);X=w.mod(w.poly(C,u),B);Y=w.mod(w.poly(F,u),B)
 c=add(div_exact(w,add(C,w.poly(X,A)),B),[0]+Y)
 f=add(div_exact(w,add(F,w.poly(Y,A)),B),X)
 out=join(c,f)
 assert len(out)<len(D)
 return out,w
def syldesc(A,B,inputs,w):
 """Simultaneously solve every C=A X+B U with deg X<deg B, by exact Euclidean descent.
 The public host recurrence preserves the complete Bezout coefficient, not just residues."""
 assert B
 if len(B)==1:
  u=w.inv(B[0]) if B[0]!=1 else 1
  return [([],trim(w.mul(x,u)for x in C)if u!=1 else C[:])for C in inputs]
 inv=w.inv(B[-1]) if B[-1]!=1 else 1
 q,R=w.div(A,B,inv);assert R
 parts=[w.div(C,B,inv)for C in inputs]
 lower=syldesc(B,R,[s for c,s in parts],w)
 out=[]
 for (V,X),(c,s) in zip(lower,parts):
  U=add(add(V,w.poly(q,X)),c)
  assert len(X)<len(B)
  out.append((X,U))
 return out
def half_syl(N,D,w=None):
 w=w or Work();A,B=split(D);C,F=split(N)
 (X,U),(Y,V)=syldesc(A,B,[C,F],w)
 # Independent arithmetic recheck not counted in the host work ledger.
 v=Work()
 assert add(v.poly(A,X),v.poly(B,U))==C
 assert add(v.poly(A,Y),v.poly(B,V))==F
 out=join(add(U,[0]+Y),add(V,X));assert len(out)<len(D)
 return out,w
def direct(N,D,w=None):
 w=w or Work();d=[D[i]if i%2 else 0 for i in range(1,len(D))];d=trim(d)
 u=w.invmod(d,D)
 return w.mod(w.poly(N,u),D),w
def ev(p,x):
 y=0
 for c in reversed(p):y=fmul(x,y)^c
 return y
def mk(xs,es):
 w=Work();D=[1]
 for x in xs:D=w.poly(D,[int(x),1])
 N=[]
 for x,e in zip(xs,es):
  v=div_exact(w,D,[int(x),1]);N=add(N,[fmul(int(e),c)for c in v])
 return N,D
def run():
 rng=np.random.default_rng(20261231145574);rows=[];control=0
 for w in range(1,36):
  for i in range(24):
   xs=rng.choice(EXP,w,replace=False);es=rng.integers(1,Q,w);N,D=mk(xs,es)
   out,h=half(N,D);o,d=direct(N,D);o2,sy=half_syl(N,D);assert out==o==o2
   # Actual residue amplitudes and independent mask phase on legal roots.
   got=[ev(out,int(x))for x in xs];assert got==list(es)
   b=rng.integers(0,Q,w);assert sum(int(PAR[e&m])for e,m in zip(got,b))%2==sum(int(PAR[e&m])for e,m in zip(es,b))%2
   rows.append({'weight':w,'half':h.__dict__,'direct':d.__dict__,'sylvester':sy.__dict__,'root_checks':w})
 # Repeated root negative; derivative split primitive gcd is nonunit.
 for x in EXP[:32]:
  D=[fsq(int(x)),0,1]
  try:half([1],D)
  except AssertionError:control+=1
  else:raise AssertionError('nonsquarefree accepted')
 r={'scope':'host finite-field polynomial identity; counts are dynamic polynomial multiplication calls and scalar inversions (not quantum gate counts); no native amplitude converter implemented','cases':len(rows),'root_checks':sum(x['root_checks']for x in rows),'non_squarefree_refused':control,'total':{k:{m:sum(x[k][m]for x in rows)for m in ('products','inversions','division_steps')}for k in ('half','direct','sylvester')},'w35':{k:{m:sum(x[k][m]for x in rows if x['weight']==35)/24 for m in ('products','inversions','division_steps')}for k in ('half','direct','sylvester')},'rows':rows}
 print(json.dumps({k:v for k,v in r.items()if k!='rows'}));return r
if __name__=='__main__':
 import sys
 d=run()
 if len(sys.argv)>1:open(sys.argv[1],'w').write(json.dumps(d,indent=2))
