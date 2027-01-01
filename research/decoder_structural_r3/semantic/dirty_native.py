from pathlib import Path
import sys,json,hashlib,itertools
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'r3/assets/contest/kickmix'));import kickmix as km
assert hashlib.file_digest(open(km.__file__,'rb'),'sha256').hexdigest()=='c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
cases={
'direct_sink':('CCX q0 q1 q2\nHMR q2 b0','HMR q2 b0\nCZ q0 q1 if b0','HMR q2 b0'),
'guarded_sink':('PUSH_CONDITION if b1\nCCX q0 q1 q2\nHMR q2 b0\nPOP_CONDITION','PUSH_CONDITION if b1\nHMR q2 b0\nCZ q0 q1 if b0\nPOP_CONDITION','PUSH_CONDITION if b1\nHMR q2 b0\nPOP_CONDITION'),
'phase_sink':('CCX q0 q1 q2\nZ q2\nHMR q2 b0','Z q2\nCZ q0 q1\nHMR q2 b0\nCZ q0 q1 if b0','Z q2\nHMR q2 b0\nCZ q0 q1 if b0'),
'classical_ctrl':('HMR q0 b0\nX q0 if b1\nCCX q0 q1 q2','HMR q0 b0\nX q0 if b1\nCX q1 q2 if b1','HMR q0 b0\nX q0 if b1\nCX q1 q2'),
'polarity_xor':('HMR q0 b0\nCX q1 q0\nX q0 if b1\nCCX q0 q1 q2','HMR q0 b0\nCX q1 q0\nX q0 if b1\nCX q1 q2\nCX q1 q2 if b1','HMR q0 b0\nCX q1 q0\nX q0 if b1\nCX q1 q2 if b1'),
'polarity_phase':('HMR q0 b0\nCX q1 q0\nX q0 if b1\nCCZ q0 q1 q2','HMR q0 b0\nCX q1 q0\nX q0 if b1\nCZ q1 q2\nCZ q1 q2 if b1','HMR q0 b0\nCX q1 q0\nX q0 if b1\nCZ q1 q2 if b1'),
'classical_swap':('HMR q0 b0\nX q0 if b1\nCSWAP q0 q1 q2','HMR q0 b0\nX q0 if b1\nSWAP q1 q2 if b1','HMR q0 b0\nX q0 if b1\nSWAP q1 q2')
}
# Each case covers all 2^5 initial quantum/classical basis assignments and both input phase signs.
# Repeat to exercise independent HMR seeds; no zero-initialization assumption.
states=np.array(list(itertools.product([False,True],repeat=6)),dtype=bool).T
init=np.tile(states,(1,64));N=init.shape[1];Q=km.array([km.q(i)for i in range(3)]);B=km.array([km.b(i)for i in range(2)])
def run(text,seed):
 text+='\nZ q0\nCZ q1 q2\nX q0 if b0\nX q0 if b0\nX q0 if b1\nX q0 if b1\n'
 c=km.Circuit(text);s=km.Simulator(batch_size=N,seed=seed,counting_operations=True);s.use_same_registers_as(c)
 s.write_across_shots(Q,init[:3]);s.write_across_shots(B,init[3:5])
 for i,p in enumerate(init[5]):
  if p:s.write_shot_phase(i,True)
 s.do(c)
 return [s.read_across_shots(Q),s.read_across_shots(B),s.read_phase_flipped_across_shots()],int(c.operation_statistics().num_toffoli_like),int(s.operation_statistics().num_toffoli_like)
r=[]
for i,(k,(a,b,c)) in enumerate(cases.items()):
 for seed in [9736+i,198132+i]:
  v,x,xt=run(a,seed);w,y,yt=run(b,seed);z,_,_=run(c,seed)
  assert all(np.array_equal(i,j)for i,j in zip(v,w)),k
  diff=np.zeros(N,bool)
  for i,j in zip(v,z):
   d=i^j
   if d.ndim==2:d=d.any(axis=0)
   diff|=d
  assert diff.any(),k
  assert x==1 and y==0
  r.append(dict(case=k,seed=seed,lanes=N,static_before=x,static_after=y,active_T_before=xt,active_T_after=yt,mutant_failure_lanes=int(diff.sum()),equal_outputs=True))
  print(r[-1])
(P/'dirty-native-receipt.json').write_text(json.dumps({'scope':'exact local identity controls, not admitted complete-source rewrites','rows':r,'total_matched_lanes':len(r)*N,'total_native_executions':3*len(r)*N},indent=2))
