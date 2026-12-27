"""Exact mod-8 transversal signed-phase solve on actual frozen CSS64/12.
No floating algebra, all contradictions carry explicit row-combination witnesses.
"""
from pathlib import Path
import itertools,json,math,random,time
import numpy as np
from protected_injection import bits,xorrows,syndrome,parity,frozen_data
HERE=Path(__file__).parent
def load():
 d=json.loads((HERE/'frozen/code.json').read_text())['code'];sx=list(map(int,d['sx']));lx=list(map(int,d['lx']))
 terms=json.loads((HERE/'frozen/results.json').read_text())['targets']
 return sx,lx,[(int(t['logical_mask']),int(t['exponent'])) for t in terms]
def matrix(sx,lx,stable_only=False):
 rows=sx+lx;n=len(rows);s=len(sx);eq=[];A=[]
 for d in (1,2,3):
  coeff=(-2)**(d-1)%8
  for idx in itertools.combinations(range(n),d):
   if stable_only and min(idx)>=s:continue
   v=(1<<64)-1
   for j in idx:v&=rows[j]
   eq.append((idx,coeff,v));A.append([coeff if v>>q&1 else 0 for q in range(64)])
 return np.array(A,dtype=np.int16),eq
def rhs(eq,ts,ns):
 out=np.zeros((len(eq),len(ts)),dtype=np.int16)
 for i,(idx,c,m) in enumerate(eq):
  if min(idx)<ns:continue
  label=sum(1<<(j-ns) for j in idx)
  for j,terms in enumerate(ts):out[i,j]=c*sum(a for t,a in terms if label&t==label)%8
 return out
def solve(A0,B0):
 n,k=A0.shape;num=B0.shape[1];A=A0.astype(np.int16).copy();B=B0.astype(np.int16).copy()
 # D tracks row combination coefficients of ORIGINAL pivot equations;
 # each nonpivot row retains coefficient 1 on its own original equation.
 D=np.zeros((n,k),dtype=np.int16);active=np.ones(n,dtype=bool);alive=np.ones(num,dtype=bool)
 piv=[];orig=[];m=8;witness={}
 def contradiction(i,j,divisor):
  terms=[(int(i),1)]+[(int(o),int(v)) for o,v in zip(orig,D[i,:len(orig)]) if v%8]
  a=np.zeros(k,dtype=np.int64);b=0
  for q,v in terms:a+=v*A0[q];b+=v*int(B0[q,j])
  assert np.all(a%divisor==0) and b%divisor!=0,(i,j,divisor)
  witness[int(j)]={'divisor':divisor,'rhs_mod_divisor':int(b%divisor),'row_combo':terms}
  alive[j]=False;B[:,j]=0
 while m>1:
  inds=np.flatnonzero(active)
  # All-zero rows with nonzero RHS give full mod8 contradiction.
  for j in np.flatnonzero(alive):
   bad=inds[(np.sum(A[inds]!=0,axis=1)==0)&(B[inds,j]!=0)]
   if len(bad):contradiction(int(bad[0]),int(j),8)
  loc=np.argwhere(A[inds]&1)
  if not len(loc):
   for j in np.flatnonzero(alive):
    bad=inds[B[inds,j]&1!=0]
    if len(bad):contradiction(int(bad[0]),int(j),16//m)
   A[inds]//=2;B[inds]//=2;m//=2;continue
  ri,p=map(int,loc[0]);i=int(inds[ri]);v=int(A[i,p]);inv=pow(v,-1,m)
  A[i]=(A[i]*inv)%m;B[i]=(B[i]*inv)%m;D[i]=(D[i]*inv)%8
  # The pivot original equation coefficient is inv. D[i] contains only
  # earlier-pivot origins, then add its own coefficient at new column.
  j=len(orig);orig.append(i);D[i,j]=inv
  row=A[i].copy();b=B[i].copy();piv.append((p,m,row,b))
  active[i]=False;inds=np.flatnonzero(active);coef=A[inds,p].copy();use=inds[coef!=0];c=coef[coef!=0,None]
  A[use]=(A[use]-c*row)%m;B[use]=(B[use]-c*b)%m;D[use]=(D[use]-c*D[i])%8
 # Back substitute. Every pivot mod m has 8/m high-bit choices.
 free=sorted(set(range(k))-{p for p,m,row,b in piv})
 def back(target=None,free_col=None,high_col=None):
  x=np.zeros(k,dtype=np.int16)
  if free_col is not None:x[free_col]=1
  for p,m,row,b in reversed(piv):
   q=0 if target is None else int(b[target]);x[p]=(q-int(np.dot(row.astype(np.int64),x)))%m
   if p==high_col:x[p]+=m
  return x
 sol={int(j):back(int(j)) for j in np.flatnonzero(alive)}
 generators=[back(free_col=q) for q in free]+[back(high_col=p) for p,m,row,b in piv if m<8]
 for j,v in sol.items():assert np.all((A0.astype(np.int64)@v-B0[:,j])%8==0)
 for v in generators:assert np.all(A0.astype(np.int64)@v%8==0)
 return sol,witness,generators,{'pivots_by_modulus':{str(m):sum(mm==m for _,mm,_,_ in piv) for m in (8,4,2)},'free_variables':free,'solution_count_homogeneous':str(8**len(free)*math.prod(8//m for _,m,_,_ in piv))}
def poly(v,eq,ns):
 out=[]
 for idx,c,m in eq:
  if min(idx)<ns:continue
  a=c*sum(int(v[q]) for q in bits(m))%8
  if a:out.append((sum(1<<(i-ns) for i in idx),a))
 return out
def run():
 sx,lx,terms=load();A,E=matrix(sx,lx);T=[[t] for t in terms]+[terms];B=rhs(E,T,len(sx))
 sol,wit,gens,stats=solve(A,B)
 H,He=matrix(sx,lx,True);_,_,kernel,kstats=solve(H,np.zeros((len(H),0),dtype=np.int16))
 logical=[poly(v,E,len(sx)) for v in kernel];rng=random.Random(7418)
 checks=0
 for v,p in zip(kernel,logical):
  for _ in range(128):
   s=rng.randrange(1<<len(sx));l=rng.randrange(1<<len(lx));x=xorrows(s,sx)^xorrows(l,lx)
   assert sum(int(v[q]) for q in bits(x))%8==sum(a for mask,a in p if mask&l==mask)%8
   checks+=1
 # Additional all 12 singleton and 66 pair targets for every exponent 1..7.
 # One combined solve, exact modular witnesses saved compactly.
 alltargets=[[(m,a)] for m,_ in terms for a in range(1,8)]
 B2=rhs(E,alltargets,len(sx));s2,w2,_,_=solve(A,B2)
 # Cert feasibility space consists of transversal logical Zs and any
 # possible actual higher logical interaction; do not infer from sample.
 out={'schema':'axiom.r15.transversal.mod8.v1','equations':len(E),'physical_variables':64,'stabilizer_rank':len(sx),'logical_rank':len(lx),'full_target_solver':stats,'actual_78_targets':[{'logical_mask':t,'exponent':a,'feasible':i in sol,'solution':sol[i].tolist() if i in sol else None,'witness':wit.get(i)} for i,(t,a) in enumerate(terms)],'whole_layer':{'feasible':len(terms) in sol,'solution':sol[len(terms)].tolist() if len(terms) in sol else None,'witness':wit.get(len(terms))},'all_exponents_feasible': [{'logical_mask':alltargets[i][0][0],'exponent':alltargets[i][0][1],'solution':v.tolist()} for i,v in s2.items()],'all_exponents_infeasible_witnesses':[{'logical_mask':alltargets[i][0][0],'exponent':alltargets[i][0][1],**v} for i,v in w2.items()],'kernel_solver':kstats,'kernel_generators':[{'physical_exponents':v.tolist(),'logical_polynomial':p} for v,p in zip(kernel,logical)],'independent_affine_checks':checks,'eq_index_rule':'Lexicographic combinations of row indices for degrees 1,2,3; coeff=(-2)^(d-1) mod8; physical row is coeff times intersection support. Witness divisibility tested against exact original rows.'}
 (HERE/'transversal-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
 print('actual feasible',len(sol),'whole',out['whole_layer']['feasible'],'all exponent feasible',len(s2),'kernel',kstats,'logical_nonpauli',sum(any(a!=4 or mask.bit_count()!=1 for mask,a in p) for p in logical),'generator count',len(kernel),flush=True)
if __name__=='__main__':run()
