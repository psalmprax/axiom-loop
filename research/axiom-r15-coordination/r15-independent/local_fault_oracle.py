"""Numerical independent local unitary fault replay for all actual diagonal gadget types.
Exact structural support/trace argument in r15-diagonal/README is separate.
"""
from pathlib import Path
import itertools,json,numpy as np
from oracle import dense
R=Path(__file__).resolve().parents[1]
c=json.load(open(R/'r15-diagonal/circuit.json'))
types={}
for group in c['groups']:
 for g in group:
  q=g['wires'];idx={v:i for i,v in enumerate(q)}
  ticks=[]
  for tick in g['elementary_ticks']:
   ticks.append([(a[0],idx[a[1]],a[2]) if a[0]=='P8' else (a[0],idx[a[1]],idx[a[2]]) for a in tick])
  types.setdefault((len(q),g['phase']),ticks)
I=np.eye(2);X=np.array([[0,1],[1,0]],complex);Y=np.array([[0,-1j],[1j,0]],complex);Z=np.diag([1,-1]);PA=[I,X,Y,Z]
def pauli(labels):
 a=np.array([[1]],complex)
 for v in reversed(labels):a=np.kron(a,PA[v])
 return a
def unitary(n,ticks):return np.stack([dense(n,[g for t in ticks for g in t],i) for i in range(1<<n)],axis=1)
checks=0;maxid=0.;maxunit=0.;maxrecon=0.;out=[]
for (n,phase),ticks in sorted(types.items()):
 ops=list(itertools.product(range(4),repeat=n));ps=[pauli(p) for p in ops];d=1<<n;u=unitary(n,ticks)
 assert np.max(np.abs(u-np.diag([np.exp(1j*np.pi*phase/4) if j==d-1 else 1 for j in range(d)])))<1e-14
 local=0
 for ti,tick in enumerate(ticks):
  suffix=unitary(n,ticks[ti+1:]);occupied=set()
  sites=[]
  for g in tick:
   ws=g[1:2] if g[0]=='P8' else g[1:]
   sites.append(ws);occupied.update(ws)
  sites += [(j,) for j in range(n) if j not in occupied]
  for ws in sites:
   for lab in itertools.product(range(4),repeat=len(ws)):
    if not any(lab):continue
    labels=[0]*n
    for j,k in zip(ws,lab):labels[j]=k
    e=suffix@pauli(labels)@suffix.conj().T
    coef=np.array([np.trace(p.conj().T@e)/d for p in ps])
    maxid=max(maxid,abs(coef[0]));maxunit=max(maxunit,float(np.max(np.abs(e.conj().T@e-np.eye(d)))))
    rec=sum((a*p for a,p in zip(coef,ps)),np.zeros_like(e));maxrecon=max(maxrecon,float(np.max(np.abs(e-rec))))
    assert abs(coef[0])<1e-13
    local+=1;checks+=1
 out.append({'width':n,'exponent':phase,'local_branches':local})
print(json.dumps({'actual_gadget_types':len(types),'branch_replays':checks,'max_identity_component':maxid,'max_unitarity_error':maxunit,'max_pauli_reconstruction_error':maxrecon,'types':out,'scope':'complete local branch replay per distinct gate decomposition, including idle on active local wires. No whole physical syndrome circuit simulation here.'},indent=2))
