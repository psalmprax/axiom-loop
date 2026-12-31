import json,itertools,numpy as np
from pathlib import Path
from gauge import A,D2,DUAL,mul,div,trace,R2
D=Path(__file__).parent
p=Path('best/root/host_panel.npz');root=np.load(p)
points=[68+(4027*j)//16 for j in range(16)]
assert np.array_equal(root['indices'],points)
# derive C independently in monomial coefficients, evaluate on every point
coeff=np.array([0,1],dtype=np.int64)
for r in A[:68]:
 n=np.zeros(len(coeff)+1,dtype=np.int64);n[:-1]^=mul(coeff,r);n[1:]^=coeff;coeff=n
C=np.zeros(4095,dtype=np.int64)
for c in coeff[::-1]:C=mul(C,A)^c
base=np.sum(R2==0,axis=1);best=base.copy();args=np.zeros((64,2),dtype=np.int64)
for lane in range(64):
 for i,j in itertools.combinations(points,2):
  # Solve two equations using unnormalized C_i directly (not parent's normalized ratio routine).
  det=mul(mul(C[i],C[j]),A[i]^A[j]);rhs_i,rhs_j=DUAL[R2[lane,i]],DUAL[R2[lane,j]]
  a=int(div(mul(rhs_i,mul(C[j],A[j]))^mul(rhs_j,mul(C[i],A[i])),det));b=int(div(mul(C[i],rhs_j)^mul(C[j],rhs_i),det))
  assert (mul(a,C[i])^mul(b,mul(C[i],A[i])))==rhs_i;assert (mul(a,C[j])^mul(b,mul(C[j],A[j])))==rhs_j
  mask=D2[mul(C,a)^mul(mul(C,A),b)];hit=int(np.sum((mask^R2[lane])==0))
  # Native's cap16 excludes fixed68. Strictly monotone even if >16.
  if min(hit-68,16)>min(best[lane]-68,16):best[lane]=hit;args[lane]=[a,b]
assert np.array_equal(root['old'],base-68);assert np.array_equal(root['best'],best-68);assert np.array_equal(root['coeff'],args)
# Independent phase validation on all 64 selected masks × all 36 legal weights × 4 amplitude/support seeds.
checks=0;bad=0;restore=0;D2C=mul(C,A)
for lane,(a,b) in enumerate(args):
 delta=D2[mul(C,a)^mul(D2C,b)];out=R2[lane]^delta;assert np.array_equal(out^delta,R2[lane]);restore+=len(delta)
 p=np.pad(mul(coeff,a),(0,1));p[1:]^=mul(coeff,b);assert len(p)==71
 for seed in range(4):
  rng=np.random.default_rng(202612311429+64*seed+lane)
  for w in range(36):
   k=rng.choice(4095,w,replace=False);e=rng.integers(1,4096,size=w,dtype=np.int64)
   S=np.bitwise_xor.reduce(mul(e[None,:],A[(np.arange(1,71)[:,None]*k[None,:])%4095]),axis=1,initial=0)
   expected=int(np.bitwise_xor.reduce([(int(E)&int(M)).bit_count()&1 for E,M in zip(e,delta[k])],initial=0,dtype=np.int64));actual=int(trace(np.bitwise_xor.reduce(mul(S,p[1:]),initial=0)));assert expected==actual;checks+=1
   if np.any(delta) and w>0:
    wrong=int(trace(np.bitwise_xor.reduce(mul(S,p[:-1]),initial=0)));bad+=wrong!=actual
res={'passed':True,'actual_mask_lanes':64,'candidate_pair_cases':64*120,'exact_determinant_witnesses':64*120*2,'literal_word_comparisons':64*120*4095,'strict_wins':int((best>base).sum()),'additional_zero_words':int((best-base).sum()),'predicted_active_T_saved':11*int((best-base).sum()),'independent_selected_phase_checks':checks,'bad_index_controls_detected':bad,'exact_restored_mask_words':restore}
(D/'parent-portfolio-audit.json').write_text(json.dumps(res,indent=2));print(json.dumps(res))
