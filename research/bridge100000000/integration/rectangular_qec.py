"""Small synthetic repetition-code robust recovery. Exact verification of rectangle vertices.
All inputs are prior matched models, expanded to independent data/readout/recovery marginals.
No hardware or general fault tolerance claim.
"""
from pathlib import Path
import sys,json,itertools,hashlib,time
from fractions import Fraction as F
import numpy as np
from scipy.optimize import linprog
import sympy as sp
P=Path(__file__).parent
sys.path.insert(0,str(P.parents[1]/'bridge1000000/integration'))
from peer_qec import probability_cells, value, STD, CMD, decode
from qec_robust import joint, expected, graph_correlated, certify, verify_certificate, YS
from qec_model import standard
M=len(CMD);N=4*M;policies=list(itertools.product(CMD,repeat=4))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def onehot(c):return [F(cmd==c[y]) for y in range(4) for cmd in CMD]
def exact_row(C,d,k):return [F(C[y,c][k],d) for y in range(4) for c in CMD]
def getval(model,p):
    a,b=model;return dot(a,p),dot(b,p)
def evalpolicy(models,p):return [getval(m,p) for m in models]
def admissible(v,base):return all(a>=c and b<=d for (a,b),(c,d) in zip(v,base))
def solve_vertex(A,B,E,h,x):
    # Recover exact primal from active face of numerical vertex using rational Gaussian elimination.
    rows=[(r,y)for r,y in zip(E,h)]
    for i,v in enumerate(x):
        if abs(v)<1e-8:rows.append(([F(j==i)for j in range(len(x))],F(0)))
    for r,y in zip(A,B):
        if abs(float(y)-sum(float(z)*v for z,v in zip(r,x)))<1e-8:rows.append((r,y))
    mat=sp.Matrix([[sp.Rational(v.numerator,v.denominator)for v in list(r)+[y]]for r,y in rows])
    rr,piv=mat.rref()
    if tuple(range(len(x)))!=piv:return None
    sol=[F(int(rr[j,-1].p),int(rr[j,-1].q))for j in range(len(x))]
    if any(v<0 for v in sol)or any(dot(r,sol)>y for r,y in zip(A,B))or any(dot(r,sol)!=y for r,y in zip(E,h)):return None
    return sol
def lp(models,base,det):
    A=[];B=[]
    for (a,b),(x,y) in zip(models,base):
        A.extend([[-v for v in a]+[F(0)],b+[F(0)],[-v for v in a]+[F(1)]])
        B.extend([-x,y,F(0)])
    E=[[F(j//4==i)if j<N else F(0) for j in range(N+1)]for i in range(4)];h=[F(1)]*4
    res=linprog([0]*N+[-1],A_ub=np.asarray(A,float),b_ub=np.asarray(B,float),A_eq=np.asarray(E,float),b_eq=np.asarray(h,float),bounds=(0,None),method='highs')
    if not res.success:return det,None
    x=solve_vertex(A,B,E,h,res.x)
    if x is None:
        # Exact feasibility of rationalized proposal, never treat floats as certification.
        x=[F(float(v)).limit_denominator(10**8)for v in res.x]
        if any(v<0 for v in x)or any(dot(r,x)>y for r,y in zip(A,B))or any(dot(r,x)!=y for r,y in zip(E,h)):return det,None
    vals=evalpolicy(models,x[:-1])
    if not admissible(vals,base)or min(a for a,b in vals)<min(a for a,b in evalpolicy(models,det)):return det,None
    # Verify an optional exact LP dual bound. HiGHS duals are approximate; rational reconstruction must satisfy every dual constraint.
    y=[F(float(v)).limit_denominator(10**8)for v in res.ineqlin.marginals]
    z=[F(float(v)).limit_denominator(10**8)for v in res.eqlin.marginals]
    c=[F(0)]*N+[F(-1)]
    # Recover exact dual from the numerical nonzero support and primal positive coordinates.
    support=[i for i,v in enumerate(res.ineqlin.marginals)if abs(v)>1e-8]
    js=[j for j,v in enumerate(x) if v>0]
    def R(v):return sp.Rational(v.numerator,v.denominator)
    try:
        K=sp.Matrix([[R(A[i][j]) for i in support]+[R(E[i][j])for i in range(4)]for j in js])
        v,params=K.gauss_jordan_solve(sp.Matrix([R(c[j])for j in js]))
        v=v.subs({p:0 for p in params})
        y=[F(0)]*len(A)
        for i,w in zip(support,v):y[i]=F(int(w.p),int(w.q))
        z=[F(int(w.p),int(w.q))for w in v[len(support):]]
    except (ValueError,TypeError,AttributeError):pass
    dual_feasible=all(v<=0 for v in y)and all(sum(y[i]*A[i][j]for i in range(len(A)))+sum(z[i]*E[i][j]for i in range(4))<=c[j]for j in range(N+1))
    ub=-(dot(B,y)+dot(h,z)) if dual_feasible else None
    exact_optimum=ub==x[-1] if ub is not None else False
    return x[:-1],{'certified_primal_worst':str(x[-1]),'exact_dual_upper_bound':str(ub)if ub is not None else None,'exact_global_randomized_optimality':exact_optimum,'dual_y':list(map(str,y))if dual_feasible else None,'dual_z':list(map(str,z))if dual_feasible else None}
def mix(vectors,w):return [sum(a*b for a,b in zip(w,v))for v in zip(*vectors)]
def literal(ep,fp,r,p):
    # Independent latent pattern and stochastic recovery command summation.
    a=b=F(0)
    for e,z,ycmd in itertools.product(range(8),range(4),range(4)):
        y=2*((e&3).bit_count()%2^(z>>1))+((e&6).bit_count()%2^(z&1))
        cmd=CMD[ycmd];q=ep[e]*fp[z]*p[y*4+ycmd]
        for c,prob in [(0,r),(cmd,1-r)]:
            v=e^c;w=q*prob;a+=w*(v==0);b+=w*(v.bit_count()>=2)
    return a,b
def main():
 t=time.time();src=P.parents[1]/'bridge1000000/integration/qec-robust-receipt.json';old=json.loads(src.read_text());rows=[];oldbad=oldrecover=0;detwins=randwins=randbetter=exactduals=0;avg=[F(0)]*3;allreg=0
 for i,row in enumerate(old['rows']):
    ep=[list(map(F,z['data_error_pattern_probs']))for z in row['noise_profiles']]
    fp=[list(map(F,z['report_flip_pattern_probs']))for z in row['noise_profiles']]
    r=F(row['correction_failure']);rs=sorted(set([max(F(0),r-F(1,20)),r,min(F(1),r+F(1,20))]))
    vertices=list(itertools.product(range(3),range(3),range(len(rs))))
    models=[];raw=[]
    for j,k,h in vertices:
        C,d=probability_cells(ep[j],fp[k],rs[h]);models.append((exact_row(C,d,0),exact_row(C,d,1)));raw.append((C,d))
    std=onehot(STD);oldp=onehot(decode(row['policy']));base=evalpolicy(models,std);ov=evalpolicy(models,oldp)
    oldbad+=sum(not admissible([o],[b])for o,b in zip(ov,base))
    best=None
    # Fast integer oracle per vertex; compare feasible candidates with exact rational key.
    for c in policies:
        vv=[];ok=True
        for (C,d),(a,b) in zip(raw,base):
            v=value(C,c,d)
            if v[0]<a or v[1]>b:ok=False;break
            vv.append(v)
        if ok:
            key=(min(a for a,b in vv),sum(a for a,b in vv),-max(b for a,b in vv),tuple(-v for v in c))
            if best is None or key>best[0]:best=key,c
    assert best is not None;det=onehot(best[1]);dv=evalpolicy(models,det);rnd,cert=lp(models,base,det);rv=evalpolicy(models,rnd)
    assert admissible(dv,base)and admissible(rv,base)
    # Independent literal oracle baseline, deterministic and randomized across every actual vertex.
    for (j,k,h),bv,dv0,rv0 in zip(vertices,base,dv,rv):
        assert literal(ep[j],fp[k],rs[h],std)==bv
        assert literal(ep[j],fp[k],rs[h],det)==dv0
        assert literal(ep[j],fp[k],rs[h],rnd)==rv0
    # Independently mixed data/readout marginals and recovery failure.
    for a,b,c in [([F(1,3)]*3,[F(1,2),F(1,6),F(1,3)],F(1,3)),([F(1,4),F(1,2),F(1,4)],[F(1,7),F(4,7),F(2,7)],F(3,7)),([F(2,5),F(2,5),F(1,5)],[F(4,9),F(1,9),F(4,9)],F(5,9))]:
        e=mix(ep,a);f=mix(fp,b);g=rs[0]*(1-c)+rs[-1]*c;bv=literal(e,f,g,std)
        assert admissible([literal(e,f,g,det)],[bv])and admissible([literal(e,f,g,rnd)],[bv])
    aa=min(a for a,b in base);dd=min(a for a,b in dv);rr=min(a for a,b in rv)
    assert rr>=dd>=aa
    detwins+=dd>aa;randwins+=rr>aa;randbetter+=rr>dd;exactduals+=bool(cert and cert['exact_global_randomized_optimality'])
    avg=[a+b for a,b in zip(avg,[aa,dd,rr])]
    rows.append({'family':i,'vertices':len(vertices),'failure_bounds':list(map(str,rs)),'baseline_worst':str(aa),'deterministic_worst':str(dd),'randomized_worst':str(rr),'old_policy_regressing_vertices':sum(not admissible([o],[b])for o,b in zip(ov,base)),'deterministic_policy':list(best[1]),'randomized_policy':list(map(str,rnd)),'lp_certificate':cert,'vertex_receipts':[[list(map(str,z))for z in (b,d,v)]for b,d,v in zip(base,dv,rv)]})
    print(i,len(vertices),float(aa),float(dd),float(rr),flush=True)
 out={'scope':'synthetic X-only 3-bit repetition code; products of three data and three readout law vertices and two/three recovery omission vertices; guarantees convex hull of these product joints including independent mixtures, fixed policy; no general QEC/hardware claim','families':len(rows),'product_vertices':sum(x['vertices']for x in rows),'literal_vertex_metric_replays':sum(x['vertices']for x in rows)*3,'fresh_rectangular_mixture_checks':3*len(rows),'old_policy_regressing_vertices':oldbad,'new_deterministic_regressions':0,'new_randomized_regressions':0,'strict_deterministic_wins':detwins,'strict_randomized_wins':randwins,'randomized_beats_deterministic':randbetter,'exact_randomized_lp_dual_certificates':exactduals,'mean_worst_restoration':list(map(str,[x/len(rows)for x in avg])),'prior_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'seconds':time.time()-t,'rows':rows}
 (P/'rectangular-qec-receipt.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='rows'},flush=True)
if __name__=='__main__':main()
