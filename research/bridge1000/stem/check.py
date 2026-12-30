"""Independent receipt-only checker. Does not import discovery/generator.
Reconstruct proposed representations from serialized input and replay exact
domain-specific predicates and witnesses."""
import json,hashlib,collections
from pathlib import Path
from fractions import Fraction as F
import sympy as S
D=Path(__file__).parent
def M(a):return S.Matrix([[S.sympify(v)for v in row]for row in a])
def V(a):return S.Matrix([S.sympify(v)for v in a])
def e(a,b):
 z=S.expand(a-b)
 return z==0 or S.cancel(z)==0
def eq(A,B):return A.shape==B.shape and all(e(a,b)for a,b in zip(A,B))
def norm(x,y,H):return (x.conjugate().T*H*y)[0]
def metric(r):
 d=r['input'];C,H,A=M(d['C']),M(d['H']),M(d['A'])
 if r['status']=='refused':
  k=V(r['witness_kernel']);assert k!=S.zeros(len(k),1)and C*k==S.zeros(C.rows,1);return
 X=C.inv();G=(C.conjugate().T*H*C).applyfunc(S.expand);B=(X*A*C).applyfunc(S.expand);D=(G.inv()*B.conjugate().T*G).applyfunc(S.expand)
 assert eq(D,X*H.inv()*A.conjugate().T*H*C)
 if r['status']=='pass':
  assert eq(G,M(r['chart_metric']))and eq(B,M(r['chart_operator']))and eq(D,M(r['metric_adjoint']))
  x=V(r['trial_vector']);assert e(norm(C*x,C*x,H),S.sympify(r['norm']))
 else:
  u,v=V(r['witness_u']),V(r['witness_v'])
  if d['claim']=='naive identity metric':
   a=norm(C*u,C*v,H);b=norm(u,v,S.eye(len(u)));assert e(a,S.sympify(r['physical']))and e(b,S.sympify(r['naive']))and not e(a,b)
  else:
   a=norm(B*u,v,G);b=norm(u,B.conjugate().T*v,G);c=norm(u,D*v,G)
   assert e(a,c)and not e(a,b)and e(a,S.sympify(r['left']))and e(b,S.sympify(r['naive_right']))
def divergence(r):
 d=r['input'];u,v,x,y=S.symbols('u v x y');X=V(d['chart']);J=X.jacobian([u,v])
 if r['status']=='refused':
  p=V(d['point']);assert J.det().subs({u:p[0],v:p[1]})==0
  assert J.subs({u:p[0],v:p[1]})*V(r['kernel'])==S.zeros(2,1);return
 f=V(d['field']);phys=(S.diff(f[0],x)+S.diff(f[1],y)).subs({x:X[0],y:X[1]})
 W=J.inv()*f.subs({x:X[0],y:X[1]});jac=J.det();correct=(S.diff(jac*W[0],u)+S.diff(jac*W[1],v))/jac
 assert e(correct,phys)
 if r['status']=='pass':assert e(correct,S.sympify(r['divergence']))
 else:
  p=V(r['witness']);sub={u:p[0],v:p[1]};naive=S.diff(W[0],u)+S.diff(W[1],v)
  aa=phys.subs(sub);bb=naive.subs(sub)
  assert e(aa,S.sympify(r['correct']))and e(bb,S.sympify(r['naive']))and not e(aa,bb)
def conservation(r):
 d=r['input'];m=V(d['cell_measures']);n=len(m);edges=d['edges'];B=S.zeros(n,len(edges))
 for j,(a,b)in enumerate(edges):
  for i in range(n):B[i,j]=int(i==a)-int(i==b)
 if r['status']=='refused':
  C=M(d['chart']);assert C.rank()==r['rank']<n and C*V(r['kernel'])==S.zeros(n,1);return
 u=V(d['u']);M0=S.diag(*m)
 if d['claim']=='closed diffusion energy dissipation':
  k=V(d['conductance']);f=S.diag(*k)*B.T*u;delta=-M0.inv()*B*f
  assert e((m.T*delta)[0],0)and e((u.T*M0*delta)[0],S.sympify(r['energy_derivative']))
  assert (u.T*M0*delta)[0]<=0;return
 C=M(d['C']);f=V(d['flux']);dt=S.sympify(d['dt']);du=-dt*M0.inv()*B*f;boundary=(S.ones(1,n)*B*f)[0];cov=m.T*C.inv();dy=C*du
 assert e((cov*dy)[0]+dt*boundary,0)and eq(cov,M(r['transported_covector']))
 if r['status']=='pass':assert eq(du,V(r['direct_cell_update']))
 else:
  naive=sum(dy)+dt*boundary;assert not e(naive,0)and e(naive,S.sympify(r['naive_residual']))
def stochastic(r):
 d=r['input'];K=[[[F(v)for v in row]for row in plane]for plane in d['kernel']];n=len(K);h=len(K[0][0])
 if r['status']=='refused':assert any(v<0 for p in K for q in p for v in q);return
 assert all(sum(q)==1 and min(q)>=0 for p in K for q in p)
 def contract(J,K):
  z=[F(0)]*h
  for i,row in enumerate(J):
   for j,w in enumerate(row):
    for o in range(h):z[o]+=w*K[i][j][o]
  return z
 if 'latent'in d:
  p=list(map(F,d['latent']));a=[[F(v)for v in row]for row in d['left_conditional']];b=[[F(v)for v in row]for row in d['right_conditional']]
  J=[[sum(p[z]*a[z][i]*b[z][j]for z in range(len(p))) for j in range(n)]for i in range(n)]
  assert J==[[F(v)for v in row]for row in r['joint']]and contract(J,K)==list(map(F,r['output']))
 else:
  p=list(map(F,d['p']));J=[[p[i]if i==j else F(0)for j in range(n)]for i in range(n)]
  if r['status']=='counterexample':
   Q=[[a*b for b in p]for a in p];A=contract(J,K);B=contract(Q,K)
   assert A==list(map(F,r['shared_output']))and B==list(map(F,r['independent_output']))and A[0]-B[0]==F(r['probability_gap'])>0
  else:
   perm=d['permutation'];assert set(perm)==set(range(n));J2=[[J[perm[a]][perm[b]]for b in range(n)]for a in range(n)];K2=[[K[perm[a]][perm[b]]for b in range(n)]for a in range(n)]
   assert contract(J,K)==contract(J2,K2)==list(map(F,r['new_output']))
def calculus(r):
 d=r['input'];x,u=S.symbols('x u')
 if r['status']=='refused':
  q=S.sympify(d['proposed_point']);assert S.sqrt(q*q)!=q and q<0;return
 if r['status']=='pass':
  p,q,g=map(S.sympify,[d['num'],d['den'],d['substitution']]);f=(p/q).subs(x,g);D=S.diff(f,u)
  assert e(D,S.sympify(r['derived']))
  for a,b in r['coefficient_oracle']:assert e(D.subs(u,S.sympify(a)),S.sympify(b))
 elif 'numerator'in d:
  p,q,w=map(S.sympify,[d['numerator'],d['denominator'],r['witness']]);assert q.subs(x,w)==p.subs(x,w)==0
  assert not r['source_defined'] and r['target_defined'] and e(S.cancel(p/q).subs(x,w),S.sympify(r['target_value']))
  for a,b,c in r['off_pole_oracle']:
   a,b,c=map(S.sympify,(a,b,c));assert q.subs(x,a)!=0 and e((p/q).subs(x,a),b)and e(S.diff(p/q,x).subs(x,a),c)
 else:
  f,g,w=map(S.sympify,[d['f'],d['g'],r['witness']])
  for a,b,c in r['equal_sample_jets']:
   a,b,c=map(S.sympify,(a,b,c));assert e(f.subs(x,a),g.subs(x,a))and e(S.diff(f,x).subs(x,a),S.diff(g,x).subs(x,a))
  assert e((g-f).subs(x,w),S.sympify(r['value_gap']))and not e((g-f).subs(x,w),0)
def quotient(r):
 d=r['input'];A=M(d['observation'])
 if r['status']=='refused':assert A.rank()==r['actual_rank']<d['declared_observed_rank'];return
 H=M(d['quadratic_form']);l=V(d['linear']);c=S.sympify(d['constant']);K=A.nullspace()
 assert eq(H,H.T)
 criterion=[eq(H*k,S.zeros(A.cols,1))and e((l.T*k)[0],0)for k in K]
 if r['status']=='pass':
  assert all(criterion);Q=M(r['quotient_form']);b=V(r['quotient_linear']);assert eq(H,A.T*Q*A) and eq(l,A.T*b)
 else:
  x,y=V(r['witness_x']),V(r['witness_y']);assert eq(A*x,A*y)and not all(criterion)
  def f(q):return (q.T*H*q)[0]+(l.T*q)[0]+c
  assert not e(f(x),f(y))and e(f(x),S.sympify(r['different_values'][0]))and e(f(y),S.sympify(r['different_values'][1]))
def main():
 data=json.loads((D/'cases.json').read_text());func={'metric-adjoint':metric,'coordinate-divergence':divergence,'finite-volume-conservation':conservation,'stochastic-contraction':stochastic,'symbolic-calculus':calculus,'quadratic-identifiability':quotient};assert len(data)==180 and [c['id']for c in data]==list(range(820,1000));hashes=set()
 rows=[]
 for r in data:
  z=hashlib.sha256(json.dumps(r['input'],sort_keys=True).encode()).hexdigest();assert z==r['input_sha256']and z not in hashes;hashes.add(z)
  func[r['family']](r);rows.append(dict(id=r['id'],family=r['family'],status=r['status'],exact_receipt_replayed=True))
  if r['id']%30==9:print('verified through',r['id'],flush=True)
 # Corrupt one admitted proof field per family; independent checker
 # must refuse each without altering the immutable original cases.
 import copy
 tampered=[]
 changes={
  'metric-adjoint':('metric_adjoint',True),
  'coordinate-divergence':('divergence',False),
  'finite-volume-conservation':('direct_cell_update',False),
  'stochastic-contraction':('output',False),
  'symbolic-calculus':('derived',False),
  'quadratic-identifiability':('quotient_form',True)}
 for k,(field,is_matrix) in changes.items():
  r=copy.deepcopy(next(r for r in data if r['family']==k and r['status']=='pass'))
  v=r[field]
  if is_matrix:v[0][0]=str(S.sympify(v[0][0])+1)
  elif isinstance(v,list):v[0]=str(S.sympify(v[0])+1)
  else:r[field]=str(S.sympify(v)+1)
  try:func[k](r)
  except (AssertionError,ValueError):tampered.append(dict(family=k,id=r['id'],corrupted_field=field,rejected=True))
  else:raise AssertionError('tamper accepted '+k)
 result=dict(verified=len(rows),unique_inputs=len(hashes),status=collections.Counter(r['status']for r in rows),all_exact=True,tampered_certificates_rejected=tampered,rows=rows)
 (D/'independent-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result['verified'],result['status'])
if __name__=='__main__':main()
