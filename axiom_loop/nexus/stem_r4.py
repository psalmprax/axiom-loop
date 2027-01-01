"""R4: calibrated bivariate rational discovery with robust design-rank and range certificates.
Bounded synthetic studies only. Floating-point proposal does not justify admission.
SCIENTIA modular design certificate, GTC slice-polynomial arithmetic, MAG calibration
and APEDP directed interval/evidence are actual pinned companion calls.
"""
from __future__ import annotations
from fractions import Fraction as Q
from math import gcd,comb
from itertools import product
from pathlib import Path
import hashlib,json,random,sys
import numpy as np
import scipy.linalg as sla
import sympy as sp
from . import stem_upgrade as r2
from . import stem_r3 as r3

SEED=202612311755
X,Y=sp.symbols('x y')
DOM=(Q(1,4),Q(9,4))
DE= ((0,0),(1,0),(0,1),(1,1))
DENS=tuple((a,b,c,d) for a in range(1,4) for b,c,d in product(range(-2,3),repeat=3))
# Small integer coefficients; output units normalized by reference transfer.
DEV=(
 ('x_only',{(0,0):2,(1,0):3},{(0,0):1}),
 ('y_only',{(0,0):-2,(0,1):4,(0,2):1},{(0,0):1}),
 ('affine_cross',{(0,0):1,(1,0):2,(0,1):-1},{(0,0):1}),
 ('bilinear',{(0,0):3,(1,1):2,(0,1):1},{(0,0):1}),
 ('mixed_cubic',{(1,2):1,(2,1):-2,(1,0):3,(0,0):1},{(0,0):1}),
 ('rational_cross',{(0,0):3,(1,0):2,(0,1):-1,(2,1):1},{(0,0):2,(1,0):1,(0,1):1,(1,1):1}),
)
SPLITS={
 'training':tuple(product((Q(5,16),Q(10,16),Q(16,16),Q(22,16),Q(28,16),Q(33,16)),repeat=2)),
 'interpolation':tuple(product((Q(8,16),Q(15,16),Q(23,16),Q(30,16)),repeat=2)),
 'forward':tuple((Q(35,16),Q(i,16)) for i in range(6,33,3)),
 'replication':tuple((Q(i,16),Q(34,16)) for i in range(7,33,3)),
}
def sparse(coeff,terms):
    return {e:Q(c) for e,c in zip(terms,coeff) if c}
def evaluate(poly,v):
    return sum(c*v[0]**e[0]*v[1]**e[1] for e,c in poly.items())
def symbolic(poly):
    return sum(sp.Rational(c.numerator,c.denominator)*X**e[0]*Y**e[1] for e,c in poly.items())
def from_expr(expr):
    return {tuple(e):Q(str(c)) for e,c in sp.Poly(expr,X,Y,domain=sp.QQ).terms() if c}
def encode(poly):
    return [[list(e),str(c)] for e,c in sorted(poly.items())]
def decode(p):
    return {tuple(e):Q(c) for e,c in p}
def normalized(poly):
    return {e:c/poly[max(poly)] for e,c in poly.items()}
def mul_gtc(g,a,b):
    # GTC's independently pinned exact univariate arithmetic in coefficient slices.
    def slices(p):
        out={}
        for (i,j),v in p.items():
            row=out.setdefault(i,[])
            row.extend([Q(0)]*max(0,j+1-len(row)));row[j]=v
        return out
    out={}
    for i,ai in slices(a).items():
        for j,bj in slices(b).items():
            for k,c in enumerate(g.mul(ai,bj)):
                out[i+j,k]=out.get((i+j,k),Q(0))+c
    return {e:c for e,c in out.items() if c}
def canonical(m,n,d):
    if not d:raise ArithmeticError('zero denominator')
    frac=sp.cancel(symbolic(n)/symbolic(d))
    an,ad=map(from_expr,sp.fraction(frac))
    scale=ad[max(ad)];an={e:c/scale for e,c in an.items()};ad={e:c/scale for e,c in ad.items()}
    h=normalized(from_expr(sp.Poly(symbolic(d),X,Y,domain=sp.QQ).sqf_part().as_expr()))
    if mul_gtc(m['gtc'],n,ad)!=mul_gtc(m['gtc'],an,d):raise AssertionError('GTC cross-product mismatch')
    return an,ad,h

def centered(iv,p,xy,er):
    shifted={}
    for (i,j),c in p.items():
        for a,b in product(range(i+1),range(j+1)):
            shifted[a,b]=shifted.get((a,b),Q(0))+c*comb(i,a)*comb(j,b)*xy[0]**(i-a)*xy[1]**(j-b)
    v=iv.interval(0)
    for (a,b),c in shifted.items():
        q=iv.interval(c)
        for radius,power in zip(er,(a,b)):
            if power:
                # Rigorous powers on [-r,r], using even-power positivity.
                q=iv.mul(q,iv.interval(-radius**power if power%2 else 0,radius**power))
        v=iv.add(v,q)
    return v
def range_value(m,f,xy,er):
    iv=m['interval'];n,d,h=f
    a=centered(iv,d,xy,er);b=centered(iv,h,xy,er)
    if a[0]<=0<=a[1] or b[0]<=0<=b[1]:raise ArithmeticError('pole/domain not certified')
    ans=iv.mul(centered(iv,n,xy,er),iv.inv(a))
    return Q(ans[0],iv.S),Q(ans[1],iv.S)
def domain_check(m,f):
    iv=m['interval'];d,h=f[1:];nodes=0
    def visit(lo,hi,depth):
        nonlocal nodes
        nodes+=1
        xy=tuple((a+b)/2 for a,b in zip(lo,hi));er=tuple((b-a)/2 for a,b in zip(lo,hi))
        a=centered(iv,d,xy,er);b=centered(iv,h,xy,er)
        if (a[0]>0 or a[1]<0) and (b[0]>0 or b[1]<0):return True
        if depth==0:return False
        axis=max(range(2),key=lambda j:hi[j]-lo[j]);mid=xy[axis]
        left=list(hi);right=list(lo);left[axis]=mid;right[axis]=mid
        return visit(lo,tuple(left),depth-1) and visit(tuple(right),hi,depth-1)
    return visit((DOM[0],DOM[0]),(DOM[1],DOM[1]),12),nodes

def measure(n,d,point,regime,rng,dimension):
    out=evaluate(n,point)/evaluate(d,point)
    proxy=r2.Law('proxy',(out,), (1,),dimension)
    raw=r2.measure(proxy,Q(1),rng,regime=regime)
    raw.pop('x');raw.pop('x_bound')
    er=Q(1,2**19)
    raw['coordinates']=[str(v+(Q(rng.choice((-1,1)),2**21) if regime=='noisy' else 0)) for v in point]
    raw['coordinate_bounds']=[str(er),str(er)]
    return raw
def calibrate(m,docs):
    rows=[]
    for doc in docs:
        xy=tuple(map(Q,doc['coordinates']));er=tuple(map(Q,doc['coordinate_bounds']))
        if len(xy)!=2 or len(er)!=2 or min(er)<0:raise ValueError('coordinate shape/bound')
        if any(v-r<DOM[0] or v+r>DOM[1] for v,r in zip(xy,er)):raise ValueError('coordinate outside declared domain')
        a=r2.calibrate(m['mag'],[dict(doc,x=str(xy[0]),x_bound=str(er[0]))])[0]
        rows.append(dict(a,xy=xy,er=er))
    return rows

def rank_cert(m,rows,degree=3):
    """Certify robust independent coordinate observability, not unique nonlinear inference."""
    im=m['implicit'];ver=m['implicit_verify'];iv=m['interval']
    terms=im.monomials(2,degree)
    points=[r['xy'] for r in rows]
    if len(points)<len(terms):return {'passed':False,'reason':'insufficient observations'}
    A=np.array([[float(evaluate({e:Q(1)},p)) for e in terms] for p in points])
    _,_,piv=sla.qr(A.T,pivoting=True,mode='economic');chosen=tuple(map(int,piv[:len(terms)]))
    # Exact SCIENTIA modular independent row minor; independent replay in verifier.
    selected=[points[i] for i in chosen]
    prime=im.PRIMES[0]
    mod=im.mod_lift(selected,terms,prime)
    rr,cc=im.rank_minor(mod,prime)
    replay=ver._rank_columns(mod.tolist(),prime)
    if len(cc)!=len(terms) or replay!=len(terms):return {'passed':False,'reason':'exact modular rank refused','rank':len(cc)}
    # Exact center determinant via unrelated SymPy rational matrix.
    exact=sp.Matrix([[sp.Rational(str(evaluate({e:Q(1)},p))) for e in terms] for p in selected]).det()
    if not exact:return {'passed':False,'reason':'center determinant refused'}
    # Full interval Gaussian elimination: each recorded pivot excludes zero even
    # when every true input varies over its declared box. No floating rank threshold.
    A=[[centered(iv,{e:Q(1)},rows[i]['xy'],rows[i]['er']) for e in terms] for i in chosen]
    pvs=[]
    for k in range(len(terms)):
        opts=[j for j in range(k,len(terms)) if not A[j][k][0]<=0<=A[j][k][1]]
        if not opts:return {'passed':False,'reason':'interval rank pivot unresolved','resolved_pivots':len(pvs)}
        j=max(opts,key=lambda j:min(abs(v) for v in A[j][k]))
        A[k],A[j]=A[j],A[k];pivot=A[k][k];pvs.append([str(Q(v,iv.S)) for v in pivot])
        for i in range(k+1,len(terms)):
            fact=iv.mul(A[i][k],iv.inv(pivot))
            for j in range(k+1,len(terms)):A[i][j]=iv.sub(A[i][j],iv.mul(fact,A[k][j]))
    return {'passed':True,'degree':degree,'rank':len(terms),'chosen_rows':list(chosen),
            'modular_rank':len(cc),'independent_modular_rank':replay,
            'center_determinant':str(exact),'interval_pivots':pvs,'prime':prime}

def rank_neumann(m,rows,degree=5):
    """Robust unisolvence of total-degree feature space by exact inverse norm.
    If ||R(A-A0)||_infty<1 for R=A0^-1, every possible matrix is nonsingular.
    Conditional on exact values at the same actual coordinates, cross-degree
    <=5 rational laws then have unique rational-function representation (up
    to reduction). Bounded readings alone are not exact values or uniqueness.
    """
    im=m['implicit'];ver=m['implicit_verify'];iv=m['interval'];terms=im.monomials(2,degree)
    points=[r['xy'] for r in rows];n=len(terms)
    if len(points)<n:return {'passed':False,'reason':'insufficient observations'}
    A=np.array([[float(evaluate({e:Q(1)},p))for e in terms]for p in points])
    _,_,piv=sla.qr(A.T,pivoting=True,mode='economic');chosen=tuple(map(int,piv[:n]))
    selected=[points[i]for i in chosen];pr=im.PRIMES[0];mod=im.mod_lift(selected,terms,pr)
    _,cc=im.rank_minor(mod,pr);rank=ver._rank_columns(mod.tolist(),pr)
    if len(cc)!=n or rank!=n:return {'passed':False,'reason':'exact modular cross-degree rank refused','rank':rank}
    values=[[evaluate({e:Q(1)},p)for e in terms]for p in selected]
    M=sp.Matrix([[sp.Rational(str(z))for z in row]for row in values])
    try:inverse=M.inv()
    except Exception as exc:return {'passed':False,'reason':'exact inverse refused','detail':type(exc).__name__}
    R=[[Q(str(z))for z in row]for row in inverse.tolist()]
    # Verify exact inverse independently using rational dot products.
    if any(sum(R[i][k]*values[k][j] for k in range(n))!=int(i==j) for i in range(n)for j in range(n)):
        raise AssertionError('exact inverse product mismatch')
    # Bound entry deviations with the actual APEDP outward-rounding engine.
    err=[]
    for row_i,index in enumerate(chosen):
        a=[]
        for j,e in enumerate(terms):
            lo,hi=map(lambda z:Q(z,iv.S),centered(iv,{e:Q(1)},rows[index]['xy'],rows[index]['er']))
            a.append(max(abs(lo-values[row_i][j]),abs(hi-values[row_i][j])))
        err.append(a)
    err_sums=list(map(sum,err))
    bounds=[sum(abs(R[i][k])*err_sums[k]for k in range(n))for i in range(n)]
    maximum=max(bounds)
    return {'passed':maximum<1,'degree':degree,'rank':n,'chosen_rows':list(chosen),
            'independent_modular_rank':rank,'prime':pr,'inverse_verified_exact':True,
            'neumann_upper_bound':str(maximum),'row_upper_bounds':list(map(str,bounds)),
            'scope':'robust feature rank; exact-value cross-product uniqueness conditional only'}

def evidence_panel(m,f,rows):
    out=[]
    for r in rows:
        try:lo,hi=range_value(m,f,r['xy'],r['er'])
        except ArithmeticError:return False,out
        n,d,_=f
        # Independently check all 9 center/corner combinations, not proof substitute.
        for signs in product((-1,0,1),repeat=2):
            xy=tuple(v+k*z for v,k,z in zip(r['xy'],signs,r['er']))
            val=evaluate(n,xy)/evaluate(d,xy)
            if not lo<=val<=hi:raise AssertionError('range enclosure mismatch')
        out.append({'coordinates':list(map(str,r['xy'])),'coordinate_bounds':list(map(str,r['er'])),
                    'measured':[str(r['lo']),str(r['hi'])],'predicted':[str(lo),str(hi)],
                    'contained':r['lo']<=lo<=hi<=r['hi']})
    return all(r['contained'] for r in out),out

def proposal(m,rows,raw=False):
    rank=rank_cert(m,rows)
    stats={'rank_certificate':rank,'denominator_labels':len(DENS),'proposal_labels':0,'exact_survivors':0}
    if not rank['passed']:return None,stats
    x=np.array([list(map(float,r['xy'])) for r in rows]);y=np.array([float(r['raw'] if raw else r['y']) for r in rows])
    width=np.array([float((r['hi']-r['lo'])/2) for r in rows])
    ds=np.array(DENS,dtype=float).T
    Vd=np.array([[a**e[0]*b**e[1] for e in DE] for a,b in x])
    dv=Vd@ds
    tr=[dict(r,lo=r['raw']-(r['hi']-r['lo'])/2,hi=r['raw']+(r['hi']-r['lo'])/2) for r in rows] if raw else rows
    found={}
    for degree in range(4):
        terms=m['implicit'].monomials(2,degree)
        V=np.array([[a**e[0]*b**e[1] for e in terms] for a,b in x])
        sc=np.sqrt(np.mean(V*V,axis=0));Qm,Rm=np.linalg.qr(V/sc,mode='reduced')
        coef=np.linalg.solve(Rm,Qm.T@(y[:,None]*dv))/sc[:,None]
        nums=np.rint(coef).astype('int64');reconstructed=V@nums
        stats['proposal_labels']+=len(DENS)
        valid=np.all(abs(reconstructed-y[:,None]*dv)<=abs(dv)*width[:,None]+1e-7*(1+abs(reconstructed)),axis=0)
        valid &= np.all(abs(nums)<=12,axis=0) & np.all(abs(dv)>1e-9,axis=0)
        for j in np.flatnonzero(valid):
            num=tuple(map(int,nums[:,j]));den=DENS[j]
            if gcd(*num,*den)!=1:continue
            n,d=sparse(num,terms),sparse(den,DE)
            f=canonical(m,n,d);key=json.dumps([encode(p) for p in f],separators=(',',':'))
            if key in found:continue
            domain,_=domain_check(m,f)
            if not domain:continue
            if not all(r['lo']<=evaluate(f[0],r['xy'])/evaluate(f[1],r['xy'])<=r['hi'] for r in tr):continue
            ok,_=evidence_panel(m,f,tr)
            if not ok:continue
            stats['exact_survivors']+=1
            complexity=(sum(max((sum(e) for e in p),default=0) for p in f),sum(len(p) for p in f))
            found[key]=(complexity,f)
    if not found:return None,stats
    best=min(k for k,_ in found.values());selected=[f for k,f in found.values() if k==best]
    stats['minimal_form_count']=len(selected)
    return (selected[0] if len(selected)==1 else None),stats

def project_axis(rows,i):
    return [dict(r,x=r['xy'][i],xe=r['er'][i])for r in rows]
def baseline(m,rows):
    # Actual R3 one-dimensional proposer, each axis independently; no holdout selection.
    forms=[]
    for i in range(2):
        f,stats=r3.proposal(m,project_axis(rows,i))
        if f is None:continue
        n,d,h=f[0]
        def embed(p):
            return {(j,0) if i==0 else (0,j):v for j,v in enumerate(p) if v}
        forms.append((sum(len(p)-1 for p in (n,d,h)),i,(embed(n),embed(d),embed(h))))
    if not forms:return None
    return min(forms,key=lambda a:(a[0],a[1]))[2]

def verify(m,f,n,d,panels,rank=True):
    if f is None:return {'admitted':False,'exact_law_match':False,'canonical_form':None,'domain':False,'panels':{},'evidence_tier':'UNRESOLVED'}
    domain,nodes=domain_check(m,f)
    # Independent SymPy cross-multiplication, unconditioned by observed samples.
    match=sp.Poly(symbolic(f[0])*symbolic(d)-symbolic(f[1])*symbolic(n),X,Y).is_zero
    entries={}
    for k,v in panels.items():
        ok,rs=evidence_panel(m,f,v);entries[k]={'pass':ok,'rows':rs}
    admitted=bool(rank and domain and all(v['pass'] for v in entries.values()))
    l=m['evidence'].EvidenceLedger();l.add(m['evidence'].EvidenceTier.EMPIRICAL if admitted else m['evidence'].EvidenceTier.UNRESOLVED,'bounded synthetic certificate only')
    return {'admitted':admitted,'exact_law_match':bool(match),'canonical_form':[encode(p) for p in f],
            'domain':domain,'domain_nodes':nodes,'panels':entries,'evidence_tier':l.for_clearance().tier.value}

def fixture(laws,seed):
    rng=random.Random(seed);out=[]
    for i,(name,n,d) in enumerate(laws):
        for regime in ('exact','noisy'):
            dimension='length' if i%2==0 else 'mass'
            docs={k:[measure(n,d,point,regime,random.Random(rng.getrandbits(64)),dimension) for point in pts] for k,pts in SPLITS.items()}
            out.append((name,regime,n,d,docs,dimension))
    return out

def link(row,sources):
    from . import contract as c
    bypath={a['path']:a for a in sources}
    producer=bypath[r2.MODULES['implicit'][1]];verifier=bypath[r2.MODULES['interval'][1]]
    gtc=bypath[r2.MODULES['gtc'][1]];mag=bypath[r2.MODULES['mag'][1]]
    ev=bypath[r2.MODULES['evidence'][1]];imv=bypath[r2.MODULES['implicit_verify'][1]]
    dim=[1,0,0,0,0,0,0] if row['dimension']=='length' else [0,1,0,0,0,0,0]
    def scalar(s):
        q=Q(s);return c.rational(q.numerator,q.denominator)
    problem=c.make_problem(domain='physical',inputs={'normalized_output_unit':'mm' if row['dimension']=='length' else 'g',
        'calibration_and_frozen_panels':row['fixture'],'hashes':row['input_hashes'],
        'declared_domain':[[scalar(DOM[0]),scalar(DOM[1])],[scalar(DOM[0]),scalar(DOM[1])]]},
        objective='Recover bounded bivariate rational candidate from calibrated training observations',
        assumptions=['Synthetic data only, no physical experiment','Additive shared bias per observation; exact declared hard bounds',
          'Fixed small-integer numerator/denominator prior; no holdout fitting','Inputs dimensionless and output unit declared'],
        units={'x':[0]*7,'y':[0]*7,'output':dim},
        constraints=['Robust polynomial feature observability','Candidate defined over full declared domain',
           'All candidate interval outputs contained in all frozen calibrated measurements'],provenance=[producer,verifier,mag,gtc,ev,imv])
    result=row['r4'];cand=c.make_candidate(problem,producer=producer,
        result={'canonical_numerator_denominator_exclusion':[[[e,scalar(v)]for e,v in p]for p in result['canonical_form']],
                'training_stats':row['stats'],'conditional_cross_degree_observability':row['cross_degree_observability']},provenance=[producer,mag,gtc])
    checks=[{'name':'robust_design_rank','passed':row['stats']['rank_certificate']['passed'],
        'evidence':row['stats']['rank_certificate']},
        {'name':'domain_coverage','passed':result['domain'],'evidence':{'adaptive_bisection_max_depth':12,'visited_nodes':result['domain_nodes']}},
        *[{'name':k+'_containment','passed':v['pass'],'evidence':{'rows':len(v['rows']),
           'contained':sum(x['contained'] for x in v['rows']),'panel_receipt_sha256':r2.digest(v)}} for k,v in result['panels'].items()],
        {'name':'APEDP_synthetic_evidence_gate','passed':result['admitted'],
         'evidence':{'synthetic_tier':result['evidence_tier'],'actual_physical_status':'UNRESOLVED'}}]
    receipt=c.make_receipt(problem,cand,verifier=verifier,status='pass' if result['admitted'] else 'fail',checks=checks,provenance=[verifier,ev,imv])
    c.validate_receipt(receipt,problem,cand)
    return {'problem':problem,'candidate':cand,'receipt':receipt}

def study_panel(m,laws,seed,sources,frozen=None):
    if frozen is None:frozen=fixture(laws,seed)
    hashes=[{k:r2.digest(v) for k,v in b.items()} for _,_,_,_,b,_ in frozen]
    rows=[]
    for (name,regime,n,d,b,dimension),hh in zip(frozen,hashes):
        panels={k:calibrate(m,v) for k,v in b.items()}
        old=baseline(m,panels['training'])
        new,stats=proposal(m,panels['training'])
        raw,rawstats=proposal(m,panels['training'],raw=True)
        cross_degree=rank_neumann(m,panels['training'])
        a={'name':name,'regime':regime,'dimension':dimension,'fixture':b,'input_hashes':hh,
           'truth_after_proposal':[encode(n),encode(d)],'r3_axis_portfolio':verify(m,old,n,d,panels),
           'r4':verify(m,new,n,d,panels,stats['rank_certificate']['passed']),
           'r4_uncalibrated':verify(m,raw,n,d,panels,rawstats['rank_certificate']['passed']),
           'stats':stats,'raw_stats':rawstats,'cross_degree_observability':cross_degree}
        assert hh=={k:r2.digest(v) for k,v in b.items()}
        if a['r4']['canonical_form'] is not None:a.update(link(a,sources))
        rows.append(a)
    totals={k:{'runs':len(rows),'admitted':sum(r[k]['admitted'] for r in rows),
               'verified_exact':sum(r[k]['admitted'] and r[k]['exact_law_match'] for r in rows),
               'wrong_admitted':sum(r[k]['admitted'] and not r[k]['exact_law_match'] for r in rows)}
            for k in ('r3_axis_portfolio','r4','r4_uncalibrated')}
    return {'fixture_commitment':r2.digest(hashes),'totals':totals,'robust_cross_degree_rank':sum(r['cross_degree_observability']['passed']for r in rows),'rows':rows}

def controls(m):
    rng=random.Random(SEED+50);res=[]
    n={(1,0):Q(1),(0,1):Q(1)};d={(0,0):Q(1)}
    # Exact and noisy diagonal, with unknown true coordinates in the reported boxes.
    for regime in ('exact','noisy'):
        docs=[measure(n,d,(t,t),regime,rng,'length') for t in (Q(i,16) for i in range(5,34))]
        rows=calibrate(m,docs);p,stats=proposal(m,rows)
        res.append({'control':'diagonal_'+regime,'refused':p is None and not stats['rank_certificate']['passed'],'rank':stats['rank_certificate']})
    # Distinct bounded perturbations make the reported centers full rank even
    # though latent diagonal points remain possible; interval pivots must fail.
    docs=[measure(n,d,(t,t),'exact',rng,'length') for t in (Q(i,16) for i in range(5,34))]
    for j,doc in enumerate(docs):
        doc['coordinates'][1]=str(Q(doc['coordinates'][1])+Q((j*j+3*j)%17-8,2**24))
    rows=calibrate(m,docs);p,stats=proposal(m,rows)
    res.append({'control':'near_diagonal_full_center_rank','refused':p is None and not stats['rank_certificate']['passed'],'rank':stats['rank_certificate']})
    for name,p in [('interior_pole',{(1,0):Q(1),(0,0):Q(-1)}),('diagonal_pole',{(1,0):Q(1),(0,1):Q(-1)})]:
        for removable in (False,True):
            f=canonical(m,p if removable else {(0,0):Q(1)},p)
            ok,nodes=domain_check(m,f);res.append({'control':name+('_removable' if removable else ''),'refused':not ok,'nodes':nodes})
    doc=measure(n,d,(Q(1),Q(1)),'noisy',rng,'length');doc['reference']=[]
    try:calibrate(m,[doc]);ref=False
    except ValueError:ref=True
    res.append({'control':'missing_reference','refused':ref})
    doc=measure(n,d,(Q(1),Q(1)),'noisy',rng,'length');v=doc['specimen'][0];v['estimate']=str(Q(v['estimate'])+10/r2.UNIT[v['unit']][1])
    f=canonical(m,n,d);ok,_=evidence_panel(m,f,calibrate(m,[doc]));res.append({'control':'heldout_outcome_shift','refused':not ok})
    doc=measure(n,d,(Q(1),Q(1)),'noisy',rng,'length');doc['coordinate_bounds']=['1/4','1/4'];ok,_=evidence_panel(m,f,calibrate(m,[doc]));res.append({'control':'overwide_coordinate_bounds','refused':not ok})
    return res

def independent_laws():
    rng=random.Random(SEED+997)
    terms=tuple((i,j)for i in range(4) for j in range(4-i))
    out=[]
    for k in range(6):
        active=rng.sample(terms,5);active.append((1,1))
        n={e:Q(rng.choice((-3,-2,-1,1,2,3)))for e in set(active)}
        d={(0,0):Q(rng.randint(1,3)),(1,0):Q(rng.randint(0,2)),(0,1):Q(rng.randint(0,2)),(1,1):Q(rng.randint(0,2))}
        out.append(('blind_'+str(k),n,{e:c for e,c in d.items() if c}))
    return out

def run_study(repos):
    m,sources=r2.load(repos)
    out=(Path(repos.get('study_output','stem-r4-output'))/'stem_r4').resolve()
    if out.is_relative_to(Path(__file__).resolve().parent):raise ValueError('protected output path')
    out.mkdir(parents=True,exist_ok=True)
    dev_laws=[(name,{e:Q(v) for e,v in n.items()},{e:Q(v)for e,v in d.items()})for name,n,d in DEV]
    holdout_laws=independent_laws()
    locked=fixture(holdout_laws,SEED+341)
    lock=r2.digest([{k:r2.digest(v) for k,v in b.items()} for _,_,_,_,b,_ in locked])
    dev=study_panel(m,dev_laws,SEED,sources)
    holdout=study_panel(m,holdout_laws,SEED+341,sources,locked)
    if holdout['fixture_commitment']!=lock:raise AssertionError('holdout commitment changed')
    adversarial=controls(m)
    passed=all(c['refused']for c in adversarial) and all(p['totals']['r4']['wrong_admitted']==0 and p['totals']['r4']['verified_exact']>p['totals']['r3_axis_portfolio']['verified_exact'] for p in (dev,holdout))
    full={'study':'AXIOM-NEXUS-R4-STEM','seed':SEED,'sources':sources,'scope':'bounded bivariate synthetic rational-law prior; robust feature observability and exact range certificates, no physical evidence or unrestricted uniqueness','baseline_scope':'actual R3 univariate proposer run independently per axis with shared exact bivariate verification gate','holdout_lock':lock,'development':dev,'independent_holdout':holdout,'controls':adversarial,'passed':passed}
    data=(json.dumps(full,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    (out/'study.json').write_bytes(data)
    compact={k:v for k,v in full.items() if k not in ('development','independent_holdout')}
    for k in ('development','independent_holdout'):
        compact[k]={q:v for q,v in full[k].items() if q!='rows'}
        compact[k]['rows']=[{'name':r['name'],'regime':r['regime'],'stats':r['stats'],'cross_degree_observability':r['cross_degree_observability'],'outcomes':{a:{q:v for q,v in r[a].items() if q!='panels'}for a in ('r3_axis_portfolio','r4','r4_uncalibrated')}}for r in full[k]['rows']]
    compact['artifact_sha256']=hashlib.sha256(data).hexdigest();compact['artifact']='stem_r4/study.json'
    return compact
if __name__=='__main__':
    repos={p:str(Path(sys.argv[1])/p)for p in r2.PINS};repos['study_output']=sys.argv[2] if len(sys.argv)>2 else 'stem-r4-output'
    result=run_study(repos);print(json.dumps(result,sort_keys=True,separators=(',',':')));sys.exit(0 if result['passed']else 1)
