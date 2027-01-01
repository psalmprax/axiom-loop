# exact finite-field alternate gauge selection: fixed seed holdout, arbitrary mask inputs only
from gauge import A,L,D2,DUAL,mul,div,T2,tact,R2,B,trace
import numpy as np,json
from pathlib import Path
D=Path(__file__).parent
C=A.copy()
for a in A[:68]:C=mul(C,A^a)
assert np.all(B==mul(C,A^A[68]));assert np.all(C[:68]==0)&np.all(B[:69]==0)
# Existing R2 residual words, compare exact 1D mode and 2D slices at slopes 1..16.
# For a source with fixed68 anchors, drop 69th only when strictly more zeros globally.
idx=np.arange(69,4095);X=A[idx];W=div(DUAL[R2[:,idx]],B[idx]);H=div(C[idx],B[idx]);baseline=np.sum(R2==0,axis=1)
results=[]
for slopes in (1,2,4,8,16,64,256):
 best=baseline.copy();uout=np.zeros(64,dtype=np.int64);vout=uout.copy()
 for u in range(slopes):
  vals=W^mul(u,H)[None,:]
  for i in range(64):
   hist=np.bincount(vals[i],minlength=4096);v=hist.argmax();score=68+int(u==0)+hist[v]
   if score>best[i]:best[i]=score;uout[i]=u;vout[i]=v
 delta=D2[mul(uout[:,None],C[None,:])^mul(vout[:,None],B[None,:])];R3=R2^delta
 assert np.array_equal(np.sum(R3==0,axis=1),best)
 # Independent direct phase check on arbitrary random legal supports and errors.
 rng=np.random.default_rng(202612311429)
 phasechecks=0
 # Polynomial products independently by coefficient loops
 def poly(roots):
  a=np.array([0,1],dtype=np.int64)
  for x in roots:
   o=np.zeros(len(a)+1,dtype=np.int64);o[:-1]^=mul(a,x);o[1:]^=a;a=o
  return np.pad(a,(0,71-len(a)))
 c,b=poly(A[:68]),poly(A[:69]); coeff=mul(uout[:,None],c[None,:])^mul(vout[:,None],b[None,:]);assert np.all(coeff[:,0]==0)
 for i in range(64):
  for k in range(36):
   support=rng.choice(4095,k,replace=False);e=rng.integers(1,4096,size=k,dtype=np.int64)
   S=np.bitwise_xor.reduce(mul(e[None,:],A[(np.arange(1,71)[:,None]*support[None,:])%4095]),axis=1,initial=0)
   want=int(np.bitwise_xor.reduce(trace(mul(e,DUAL[delta[i,support]])),initial=0));got=int(trace(np.bitwise_xor.reduce(mul(S,coeff[i,1:]),initial=0)))
   assert want==got;phasechecks+=1
 results.append(dict(slopes=slopes,actual_mask_lanes=64,baseline_zero_total=int(baseline.sum()),selected_zero_total=int(best.sum()),strict_wins=int((best>baseline).sum()),maximum_saved_cells=int((best-baseline).max()),active_scan_T_saved_analytic=11*int((best-baseline).sum()),actual_independent_phase_checks=phasechecks,actual_slices=64*slopes,distinct_search_labels=slopes*4096*64))
 print(results[-1])
(D/'selection-receipt.json').write_text(json.dumps(results,indent=2))
