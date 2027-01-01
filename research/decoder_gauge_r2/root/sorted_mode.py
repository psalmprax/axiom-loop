"""Exact sorted-mode replacement for the existing adaptive 1D gauge.
Classical-only sorting, 12-bit full counts; no sampled approximation.
The standalone emission is independent of closing-cut admission.
"""
from adaptive_gauge import *
import argparse
B=mul(G,A^A[68]);BC=[0]*(len(P)+1)
for k,c in enumerate(P):BC[k]^=int(mul(c,A[68]));BC[k+1]^=c
assert len(BC)==71 and BC[0]==0
def mode_build(nb):
 at=nb
 def alloc(n):
  nonlocal at
  v=list(range(at,at+n));at+=n;return v
 e=Emit()
 words=[alloc(13)for _ in range(4096)]
 t,best_value=alloc(12),alloc(12)
 count,best_count=alloc(12),alloc(12)
 diff,gt,eq,c0,c1=alloc(5)
 for j,w in enumerate(words):
  e.clear(w)
  if j<4026:
   i=69+j
   e.copy(list(range(12*i,12*(i+1))),w[:12]) # fixed prefix stores normalized R1 directly
  else:e.store(w[12],1)
 def cmp(a,b):
  e.store(gt)
  for x,y in zip(a,b):
   e.store(diff);e.xor(diff,x);e.xor(diff,y)
   e.store(gt,0,diff);e.push(diff);e.store(gt,1,x);e.pop()
 def cswap(a,b):
  cmp(a,b);e.push(gt)
  for x,y in zip(a,b):e.xor(x,y);e.xor(y,x);e.xor(x,y)
  e.pop()
 # Deterministic bitonic sort with 70 out-of-domain flag-1 sentinels.
 def network(n):
  k=2
  while k<=n:
   j=k//2
   while j:
    for i in range(n):
     l=i^j
     if l>i:yield (i,l)if i&k==0 else (l,i)
    j//=2
   k*=2
 comparisons=0
 for i,j in network(len(words)):
  cswap(words[i],words[j]);comparisons+=1
 assert comparisons==159744
 e.clear(count+best_count+t+best_value)
 def inc(c):
  e.store(c0,1);a,b=c0,c1
  for x in c[:-1]:
   e.store(b);e.push(a);e.store(b,1,x);e.pop();e.xor(x,a);a,b=b,a
  e.xor(c[-1],a)
 # Sort invariant: first 4026 words valid. Update exact mode on each run
 # (earliest sort order wins ties; original heuristic may choose another).
 for w in words[:4026]:
  e.store(eq,1)
  for a,b in zip(t,w[:12]):
   e.store(diff);e.xor(diff,a);e.xor(diff,b);e.store(eq,0,diff)
  e.xor(eq);e.push(eq);e.clear(count);e.copy(w[:12],t);e.pop()
  inc(count)
  cmp(count,best_count);e.push(gt);e.copy(count,best_count);e.copy(t,best_value);e.pop()
 # compensation and mask XOR by mode coefficient (no T, no new q)
 delta=Emit();pay=Emit()
 for i in range(69,M):
  dst=list(range(i*12,(i+1)*12));delta.copy(dst,t);delta.clear(dst)
  delta.map(t,dst,int(B[i]),dual=True);delta.map(best_value,dst,int(B[i]),dual=True)
 for k in range(1,71):pay.linxor(best_value,list(range((k-1)*12,k*12)),D2[mul(1<<np.arange(12),BC[k])].tolist(),phase=True)
 close=Emit();close.clear(list(range(nb,at)))
 return e,delta,pay,close,at,{'mode_bits':best_value,'mode_count_bits':best_count,'comparator_count':comparisons,'search_ops':len(e.op),'sentinels':70}
if __name__=='__main__':
 e,d,p,c,end,meta=mode_build(106028)
 print(json.dumps({**meta,'total_added_ops':len(e.op)+2*len(d.op)+len(p.op)+len(c.op),'end_bits':end}),flush=True)
