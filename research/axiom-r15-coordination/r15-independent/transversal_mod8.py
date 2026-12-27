"""Independent modular feasibility of actual CSS logical diagonal phase masks.
Expands all binary parities in the squarefree Z/8 polynomial basis of degree <=3.
Computes simultaneous modular row reduction, splitting unit pivots and even residuals.
No imports from QEC research engine.
"""
from pathlib import Path
import itertools,json,numpy as np
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'AXIOM-R14/r14-qec/result/frozen'
code=json.loads((F/'code.json').read_text())['code'];sx=list(map(int,code['sx']));lx=list(map(int,code['lx']))
targets=json.loads((F/'results.json').read_text())['targets']
basis=sx+lx;n=len(basis);s=len(sx);p=64
# all coefficients (degree4+ vanish exactly mod8). Output logical coordinates are last k bits.
rows=[];rhs=[];indices=[]
for k in (1,2,3):
 c=(-2)**(k-1)
 for js in itertools.combinations(range(n),k):
  mask=(1<<p)-1
  for j in js:mask&=basis[j]
  rows.append([c*((mask>>q)&1)%8 for q in range(p)])
  jm=sum(1<<(j-s) for j in js) if min(js)>=s else None
  rhs.append([c*t['exponent']%8 if jm is not None and jm&t['logical_mask']==jm else 0 for t in targets])
  indices.append(js)
A=np.array(rows,np.int16);B=np.array(rhs,np.int16)
# Include all logical parity targets exponent1..7 (single logical + pair); selected actual targets preserved.
def feasible(A,B):
 a=A.copy();b=B.copy();ok=np.ones(b.shape[1],bool);stages=[]
 for mod in (8,4,2):
  r=0;piv=[];m,n=a.shape
  for col in range(n):
   cand=np.flatnonzero(a[r:,col]&1)
   if not len(cand):continue
   j=r+int(cand[0]);a[[r,j]]=a[[j,r]];b[[r,j]]=b[[j,r]]
   inv=pow(int(a[r,col]),-1,mod);a[r]=(a[r]*inv)%mod;b[r]=(b[r]*inv)%mod
   factors=a[:,col].copy();factors[r]=0
   a=(a-factors[:,None]*a[r])%mod;b=(b-factors[:,None]*b[r])%mod
   piv.append(col);r+=1
   if r==m:break
  a=a[r:];b=b[r:]
  assert not np.any(a&1)
  bad=np.any(b&1,axis=0);ok&=~bad
  stages.append({'mod':mod,'unit_pivots':len(piv),'odd_residual_targets':int(bad.sum()),'remaining_rows':len(a)})
  a=a//2;b=b//2
 return ok,stages
ok,st=feasible(A,B)
out={'physical_qubits':p,'X_stabilizers':s,'logical_X_rows':len(lx),'polynomial_constraints':len(A),'target_count':len(targets),'feasible_count':int(ok.sum()),'feasible_targets':[t for t,v in zip(targets,ok) if v],'unit_elimination':st,'scope':'pure product of arbitrary single-wire P8 angles on frozen CSS computational support; no ancilla or code switching'}
print(json.dumps(out,indent=2))
