"""Exact literal emitter and independent arbitrary-input Boolean ANF plus signed native replay."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
P=Path(__file__).parent
terms=json.loads((P/'prior-plan.json').read_text())['terms']
data=[list(map(int,l.split()))for l in (P/'multi-plan.txt').read_text().splitlines()]
total,active,cleanup,trials=data[0];order=data[1];plans=data[2:5]
assert sorted(order)==list(range(42)) and all(len(x)==42 for x in plans)
ends=[]
for x in data[5:8]:
 assert len(x)==1+2*x[0];ends.append(list(zip(x[1::2],x[2::2])))
def coeff(rows,m):
 # independent exhaustive coordinate recovery for 12-dimensional frame
 D={0:0}
 for i,r in enumerate(rows):
  D.update({k^r:v|(1<<i)for k,v in tuple(D.items())})
 assert len(D)==4096 and m in D
 return D[m]
def piv(x):return [i for i in range(12)if x>>i&1]
rows=[[1<<i for i in range(12)]for k in range(3)];ops=[];active_checks=0
def cx(axis,src,dst):
 rows[axis][dst]^=rows[axis][src]
 a,b=axis*12+src,axis*12+dst
 if axis==2:a,b=b,a
 ops.append((33,a,b))
for t,j in enumerate(order):
 for k in range(3):
  m=terms[j][k];p=plans[k][t];c=coeff(rows[k],m);assert c>>p&1
  for i in piv(c):
   if i!=p:cx(k,i,p)
  assert rows[k][p]==m;active_checks+=1
 ops.append((49,plans[0][t],12+plans[1][t],24+plans[2][t]))
assert sum(o[0]==33 for o in ops)==active
for k in range(3):
 for a,b in ends[k]:cx(k,a,b)
 assert rows[k]==[1<<i for i in range(12)]
assert sum(o[0]==33 for o in ops)==total and sum(o[0]==49 for o in ops)==42 and total==active+cleanup
def mul(a,b):
 y=0
 while b:
  if b&1:y^=a
  a<<=1
  if a&4096:a^=0x1053
  b>>=1
 return y
def inv(q):
 s=[{1<<i}for i in range(36)]
 for o,*ids in q:
  if o==33:a,b=ids;s[b]^=s[a]
  else:
   a,b,c=ids;prod=set()
   for x in s[a]:
    for y in s[b]:prod.symmetric_difference_update({x|y})
   s[c]^=prod
 for i in range(24):
  if s[i]!={1<<i}:return False
 for k in range(12):
  exp={1<<(24+k)}|{(1<<i)|(1<<(12+j))for i in range(12)for j in range(12)if mul(1<<i,1<<j)>>k&1}
  if s[24+k]!=exp:return False
 return True
assert inv(ops)
# All 42 omitted nonlinear gates, and all 357 omitted CX each must be detected
# (if redundant gate pairs happen, individual omission still nonidentity).
bad=0
for i in range(len(ops)):
 assert not inv(ops[:i]+ops[i+1:]),i;bad+=1
(P/'literal-ops.json').write_text(json.dumps(ops,separators=(',',':'))+'\n')
# Generic source-builder hook.
def emit(builder,left,right,target):
 regs=list(left)+list(right)+list(target);assert len(regs)==36 and len(set(regs))==36
 for o,*a in ops:
  if o==33:builder.cx(*(regs[i]for i in a))
  else:builder.ccx(*(regs[i]for i in a))
# Signed native replay on dirty input and arbitrary phase masks.
import kickmix as km
b=km.CircuitBuilder();q=[b.create_quantum_register(12,'x'+str(i))for i in range(3)];m=b.create_classical_register(36,'mask')
emit(b,*q)
for i,x in enumerate([i for r in q for i in r]):b.cz(x,m[i])
circ=b.finish_circuit();st=circ.operation_statistics();assert st.get('CX')==total and st.num_toffoli_like==42 and circ.num_qubits==36
circ.to_file(str(P/'multi-frame-test.kmb'))
rng=np.random.default_rng(3012320609);n=32768;x=rng.integers(0,4096,(3,n),dtype=np.uint64);masks=rng.integers(0,4096,(3,n),dtype=np.uint64)
x[0,:4096]=np.arange(4096);x[1,4096:8192]=np.arange(4096)
expect=x.copy();expect[2]^=np.array([mul(int(a),int(b))for a,b in zip(x[0],x[1])],dtype=np.uint64)
def bits(x):return np.array([(x>>i)&1 for i in range(12)],dtype=bool)
expected_phase=np.array([sum((int(a)&int(b)).bit_count()for a,b in zip(v,w))%2 for v,w in zip(expect.T,masks.T)],dtype=bool)
sim=km.Simulator(batch_size=n,seed=3012320611,counting_operations=True);sim.use_same_registers_as(circ)
for r,v in zip(q,x):sim.write_across_shots(r,bits(v))
sim.write_across_shots(m,np.concatenate([bits(v)for v in masks],axis=0))
sim.do(circ)
assert all(np.array_equal(sim.read_across_shots(r),bits(v))for r,v in zip(q,expect))
assert np.array_equal(sim.read_phase_flipped_across_shots(),expected_phase)
rec={'exact_arbitrary_input_ANF':True,'basis_pairs':144,'checked_outputs':36,'native_signed_shots':n,'CCX':42,'CX':total,'active_CX':active,'restoration_CX':cleanup,'qubits':36,'old_CX':558,'baseline_CX':1044,'search_trials':trials,'independent_coordinate_checks':active_checks,'omitted_gate_controls_rejected':bad,'fragment_sha256':hashlib.sha256((P/'multi-frame-test.kmb').read_bytes()).hexdigest(),'literal_ops_sha256':hashlib.sha256((P/'literal-ops.json').read_bytes()).hexdigest()}
(P/'verification.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
