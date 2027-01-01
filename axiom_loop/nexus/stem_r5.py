"""R5 generic trivariate contrast-law discovery and correlated calibration certificates.
Synthetic records only. Shared-bias cancellation is conditional on declared model.
MAG's exact affine identified sets, independent SCIENTIA rank checks, GTC exact
coefficient-slice cross multiplication and APEDP interval/evidence are actual pinned calls.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product,combinations
from math import gcd,comb
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
import hashlib,json,random,subprocess,sys
import numpy as np
import scipy.linalg as sla
import sympy as sp
from . import stem_upgrade as r2
from . import stem_r4 as r4

SEED=202612311935
XYZ=sp.symbols('x y z');DOM=(Q(1,4),Q(9,4))
DE=((0,0,0),(1,0,0),(0,1,0),(0,0,1))
DENS=tuple((a,b,c,d)for a in range(1,4)for b,c,d in product(range(-2,3),repeat=3))
DEV=[
 ('one_axis',{(0,0,0):3,(1,0,0):2},{(0,0,0):1}),
 ('two_axis',{(0,0,0):2,(1,1,0):3,(0,1,0):-2},{(0,0,0):1}),
 ('three_axis',{(1,0,0):2,(0,1,0):-1,(0,0,1):3,(1,0,1):1},{(0,0,0):1}),
 ('ratio',{(0,0,0):3,(1,0,1):2,(0,1,1):-1,(1,1,0):1},{(0,0,0):2,(1,0,0):1,(0,1,0):1,(0,0,1):1}),
]
SPLITS={
 'training':tuple(product((Q(5,16),Q(14,16),Q(24,16),Q(33,16)),repeat=3)),
 'interpolation':tuple(product((Q(9,16),Q(19,16),Q(29,16)),repeat=3)),
 'forward':tuple((Q(35,16),Q(i,16),Q(j,16))for i,j in product((8,16,24),repeat=2)),
 'replication':tuple((Q(i,16),Q(34,16),Q(j,16))for i,j in product((7,17,27),repeat=2)),
}
def load(repos):
    m,sources=r2.load(repos)
    slug='mag-grav';root=Path(repos[slug]);pin=r2.PINS[slug]
    # Import the actual joint solver and its exact rational helper from pinned paths.
    # No external package substitution; verify source bytes against immutable git.
    rels=['metrology/__init__.py','metrology/force_contrast.py','metrology/joint_interval.py']
    for rel in rels:
        path=root/rel;data=path.read_bytes()
        if subprocess.check_output(['git','-C',str(root),'show',pin+':'+rel])!=data:raise ValueError('source alteration '+rel)
        sources.append({'repository':'psalmprax/'+slug,'revision':pin,'path':rel,'sha256':hashlib.sha256(data).hexdigest()})
    sys.path.insert(0,str(root))
    try:
        # Own process namespace for this module; fail if an unrelated import is cached.
        import metrology.joint_interval as j
        import metrology.force_contrast as f
        if Path(j.__file__).resolve()!= (root/rels[2]).resolve() or Path(f.__file__).resolve()!=(root/rels[1]).resolve():
            raise ValueError('unexpected metrology import')
    finally:sys.path.pop(0)
    m['joint']=j
    return m,sources

def ev(p,xyz):
    return sum(c*xyz[0]**e[0]*xyz[1]**e[1]*xyz[2]**e[2] for e,c in p.items())
def sx(p):
    return sum(sp.Rational(c.numerator,c.denominator)*XYZ[0]**e[0]*XYZ[1]**e[1]*XYZ[2]**e[2]for e,c in p.items())
def from_expr(x):
    return {tuple(e):Q(str(c))for e,c in sp.Poly(x,*XYZ,domain=sp.QQ).terms()if c}
def encode(p):return [[list(e),str(c)]for e,c in sorted(p.items())]
def norm(p):
    return {e:c/p[max(p)]for e,c in p.items()}
def sparse(c,t):return {e:Q(v)for e,v in zip(t,c)if v}
def mul_gtc(g,a,b):
    def slices(p):
        out={}
        for (i,j,k),v in p.items():
            row=out.setdefault((i,j),[]);row.extend([Q(0)]*max(0,k+1-len(row)));row[k]=v
        return out
    out={}
    for (i,j),aa in slices(a).items():
        for (h,l),bb in slices(b).items():
            for k,c in enumerate(g.mul(aa,bb)):
                e=(i+h,j+l,k);out[e]=out.get(e,Q(0))+c
    return {e:c for e,c in out.items()if c}
def canonical(m,n,d):
    if not d:raise ArithmeticError('zero denominator')
    a,b=map(from_expr,sp.fraction(sp.cancel(sx(n)/sx(d))))
    k=b[max(b)];a={e:c/k for e,c in a.items()};b={e:c/k for e,c in b.items()}
    h=norm(from_expr(sp.Poly(sx(d),*XYZ,domain=sp.QQ).sqf_part().as_expr()))
    if mul_gtc(m['gtc'],n,b)!=mul_gtc(m['gtc'],a,d):raise AssertionError('GTC identity mismatch')
    return a,b,h

def centered(iv,p,xyz,er):
    shifted={}
    for e,c in p.items():
        for a in product(*(range(k+1)for k in e)):
            v=c
            for i,j,x in zip(e,a,xyz):v*=comb(i,j)*x**(i-j)
            shifted[a]=shifted.get(a,Q(0))+v
    out=iv.interval(0)
    for e,c in shifted.items():
        v=iv.interval(c)
        for radius,power in zip(er,e):
            if power:v=iv.mul(v,iv.interval(-radius**power if power%2 else 0,radius**power))
        out=iv.add(out,v)
    return out
def range_value(m,f,xyz,er):
    iv=m['interval'];n,d,h=f;di=centered(iv,d,xyz,er);hi=centered(iv,h,xyz,er)
    if di[0]<=0<=di[1] or hi[0]<=0<=hi[1]:raise ArithmeticError('domain not certified')
    z=iv.mul(centered(iv,n,xyz,er),iv.inv(di));return Q(z[0],iv.S),Q(z[1],iv.S)
def domain(m,f):
    iv=m['interval'];nodes=0
    def visit(lo,hi,depth):
        nonlocal nodes
        nodes+=1;xyz=tuple((a+b)/2 for a,b in zip(lo,hi));er=tuple((b-a)/2 for a,b in zip(lo,hi))
        a=centered(iv,f[1],xyz,er);b=centered(iv,f[2],xyz,er)
        if (a[0]>0 or a[1]<0) and (b[0]>0 or b[1]<0):return True
        if not depth:return False
        axis=max(range(3),key=lambda j:hi[j]-lo[j]);left=list(hi);right=list(lo);left[axis]=right[axis]=xyz[axis]
        return visit(lo,tuple(left),depth-1)and visit(tuple(right),hi,depth-1)
    return visit((DOM[0],)*3,(DOM[1],)*3,15),nodes

def measure(n,d,point,regime,rng,dimension):
    contrast=ev(n,point)/ev(d,point);pedestal=Q(rng.randint(-48,48),8)
    bias=Q(rng.randint(-48,48),8);transfer=Q(rng.choice((-1,1)),64) if regime=='noisy' else Q(0)
    # Pair channels measured at same declared common-bias state; unrelated pedestal cancels.
    error=Q(1,256);p=lambda:Q(rng.choice((-1,1)),1024) if regime=='noisy' else Q(0)
    units=[u for u,v in r2.UNIT.items()if v[0]==dimension]
    sensor=lambda y:r2.encode_reading(y+p(),error,rng.choice(units))
    delta=[Q(rng.choice((-1,1)),2**22) if regime=='noisy' else Q(0)for _ in range(3)]
    # Correlated coordinate drift; rectangular uncertainty is a conservative envelope.
    common=Q(rng.choice((-1,1)),2**22) if regime=='noisy' else Q(0)
    return {'coordinates':[str(v+e+common)for v,e in zip(point,delta)],'coordinate_bounds':[str(Q(1,2**19))]*3,
            'specimen_a':[sensor(pedestal+contrast+bias)],'specimen_b':[sensor(pedestal+bias)],
            'reference':[sensor(bias+transfer)],'transfer_bound':str(Q(1,32)),'dimension':dimension}

def calibration_document(doc,target=(1,-1,0,0)):
    rows=[]
    for name,c in [('specimen_a',[1,0,1,0]),('specimen_b',[0,1,1,0]),('reference',[0,0,1,1])]:
        for raw in doc[name]:
            v=r2.convert(raw,doc['dimension']);a,e=Q(v['estimate']),Q(v['hard_error_bound'])
            rows.append({'coefficients':c,'lower':str(a-e),'upper':str(a+e)})
    b=Q(doc['transfer_bound'])
    if b<0:raise ValueError('negative transfer bound')
    rows.append({'coefficients':[0,0,0,1],'lower':str(-b),'upper':str(b)})
    return {'rows':rows,'target':list(target)}
def calibrate(m,docs,keep_cert=True):
    out=[]
    for doc in docs:
        xyz=tuple(map(Q,doc['coordinates']));er=tuple(map(Q,doc['coordinate_bounds']))
        if len(xyz)!=3 or len(er)!=3 or min(er)<0 or any(x-e<DOM[0] or x+e>DOM[1] for x,e in zip(xyz,er)):raise ValueError('coordinate shape/bound')
        # Joint exact sharp interval and independent verifier; LP is only a proposer.
        model=calibration_document(doc);joint=m['joint'].identify(model)
        if joint['status']!='bounded' or not m['joint'].verify(model,joint):raise ValueError('joint contrast not certified')
        lo,hi=map(Q,joint['interval'])
        # Independent direct interval oracle for the paired case.
        slabs=[]
        for name in ('specimen_a','specimen_b'):
            vals=[r2.convert(v,doc['dimension'])for v in doc[name]]
            slabs.append(m['mag'].slab(vals))
        oracle=(slabs[0][0]-slabs[1][1],slabs[0][1]-slabs[1][0])
        if (lo,hi)!=oracle:raise AssertionError('sharp paired direct oracle differs')
        # Existing R4 reference transfer applied separately to both channels.
        ranges=[]
        for name in ('specimen_a','specimen_b'):
            a={'specimen':[r2.convert(v,doc['dimension'])for v in doc[name]],'reference':[r2.convert(v,doc['dimension'])for v in doc['reference']],
               'shared_transfer_bound':doc['transfer_bound']}
            rr=m['mag'].solve(a)
            if rr['decision']!='bounded_under_declared_assumptions' or not all(m['mag'].verify_witness(a,w)for w in rr['endpoint_witnesses']):raise ValueError('separate calibration refused')
            ranges.append(tuple(map(Q,rr['effect_interval'])))
        alo,ahi=ranges[0][0]-ranges[1][1],ranges[0][1]-ranges[1][0]
        if not alo<=lo<=hi<=ahi:raise AssertionError('joint interval not nested')
        out.append({'xyz':xyz,'er':er,'x':xyz[0],'xe':er[0],'xy':xyz[:2],
                    'lo':lo,'hi':hi,'y':(lo+hi)/2,'raw':(lo+hi)/2,
                    'separate_lo':alo,'separate_hi':ahi,'certificate':joint if keep_cert else None})
    return out

def rank_cert(m,rows,degree=3,selected_rows=None):
    im=m['implicit'];ver=m['implicit_verify'];iv=m['interval'];terms=im.monomials(3,degree);n=len(terms)
    pts=[r['xyz']for r in rows]
    if len(pts)<n:return {'passed':False,'reason':'insufficient observations'}
    if selected_rows is None:
        A=np.array([[float(ev({e:Q(1)},p))for e in terms]for p in pts])
        _,_,piv=sla.qr(A.T,pivoting=True,mode='economic');chosen=tuple(map(int,piv[:n]))
    else:
        chosen=tuple(selected_rows)
        if len(chosen)!=n or len(set(chosen))!=n or any(type(i)is not int or not 0<=i<len(rows)for i in chosen):raise ValueError('invalid recorded minor')
    selected=[pts[i]for i in chosen];pr=im.PRIMES[0];mod=im.mod_lift(selected,terms,pr)
    _,cc=im.rank_minor(mod,pr);rank=ver._rank_columns(mod.tolist(),pr)
    if len(cc)!=n or rank!=n:return {'passed':False,'reason':'exact modular rank refused','rank':rank}
    vals=[[ev({e:Q(1)},p)for e in terms]for p in selected];A0=sp.Matrix([[sp.Rational(str(z))for z in row]for row in vals]);R=[[Q(str(z))for z in row]for row in A0.inv().tolist()]
    if any(sum(R[i][k]*vals[k][j]for k in range(n))!=int(i==j)for i,j in product(range(n),repeat=2)):raise AssertionError('exact inverse identity')
    err=[]
    for i,index in enumerate(chosen):
        a=[]
        for j,e in enumerate(terms):
            lo,hi=map(lambda z:Q(z,iv.S),centered(iv,{e:Q(1)},rows[index]['xyz'],rows[index]['er']))
            a.append(max(abs(lo-vals[i][j]),abs(hi-vals[i][j])))
        err.append(sum(a))
    bounds=[sum(abs(R[i][k])*err[k]for k in range(n))for i in range(n)];mx=max(bounds)
    return {'passed':mx<1,'rank':n,'degree':degree,'independent_modular_rank':rank,'chosen_rows':list(chosen),
            'inverse_verified_exact':True,'neumann_upper_bound':str(mx),'row_upper_bounds':list(map(str,bounds)),
            'scope':'robust degree-three feature observability; conditional exact rational equality only'}

def panel(m,f,rows):
    result=[]
    for row in rows:
        try:lo,hi=range_value(m,f,row['xyz'],row['er'])
        except ArithmeticError:return False,result
        for sign in product((-1,0,1),repeat=3):
            p=tuple(v+k*e for v,k,e in zip(row['xyz'],sign,row['er']));u=ev(f[0],p)/ev(f[1],p)
            if not lo<=u<=hi:raise AssertionError('corner/center outside certificate')
        result.append({'coordinates':list(map(str,row['xyz'])),'bounds':list(map(str,row['er'])),'measured':[str(row['lo']),str(row['hi'])],
                       'predicted':[str(lo),str(hi)],'contained':row['lo']<=lo<=hi<=row['hi']})
    return all(r['contained']for r in result),result

def propose(m,rows):
    rank=rank_cert(m,rows);stats={'rank_certificate':rank,'proposal_labels':0,'exact_survivors':0}
    if not rank['passed']:return None,stats
    x=np.array([list(map(float,r['xyz']))for r in rows]);y=np.array([float(r['y'])for r in rows])
    width=np.array([float((r['hi']-r['lo'])/2)for r in rows])
    des=lambda terms:np.array([[a**e[0]*b**e[1]*c**e[2]for e in terms]for a,b,c in x])
    dv=des(DE)@np.array(DENS,dtype=float).T;found={}
    for degree in range(3):
        terms=m['implicit'].monomials(3,degree);V=des(terms);sc=np.sqrt(np.mean(V*V,axis=0));qq,rr=np.linalg.qr(V/sc,mode='reduced')
        co=np.linalg.solve(rr,qq.T@(y[:,None]*dv))/sc[:,None];nums=np.rint(co).astype('int64');p=V@nums
        stats['proposal_labels']+=len(DENS)
        keep=np.all(abs(p-y[:,None]*dv)<=abs(dv)*width[:,None]+1e-7*(1+abs(p)),axis=0)
        keep &= np.all(abs(nums)<=8,axis=0) & np.all(abs(dv)>1e-9,axis=0)
        for j in np.flatnonzero(keep):
            num=tuple(map(int,nums[:,j]));den=DENS[j]
            if gcd(*num,*den)!=1:continue
            f=canonical(m,sparse(num,terms),sparse(den,DE));key=json.dumps([encode(p)for p in f],separators=(',',':'))
            if key in found:continue
            ok,_=domain(m,f)
            if not ok or not all(r['lo']<=ev(f[0],r['xyz'])/ev(f[1],r['xyz'])<=r['hi']for r in rows):continue
            ok,_=panel(m,f,rows)
            if not ok:continue
            stats['exact_survivors']+=1
            cost=(sum(max((sum(e)for e in p),default=0)for p in f),sum(len(p)for p in f))
            found[key]=(cost,f)
    if not found:return None,stats
    best=min(k for k,_ in found.values());selected=[f for k,f in found.values()if k==best];stats['minimal_form_count']=len(selected)
    return (selected[0]if len(selected)==1 else None),stats

def bivar_baseline(m,rows):
    forms=[]
    for i,j in combinations(range(3),2):
        proj=[dict(r,xy=(r['xyz'][i],r['xyz'][j]),er=(r['er'][i],r['er'][j]),x=r['xyz'][i],xe=r['er'][i])for r in rows]
        f,_=r4.proposal(m,proj)
        if f is None:continue
        def embed(p):
            ans={}
            for (a,b),c in p.items():
                e=[0]*3;e[i]=a;e[j]=b;ans[tuple(e)]=c
            return ans
        forms.append((sum(max((sum(e)for e in p),default=0)for p in f),i,j,tuple(embed(p)for p in f)))
    return min(forms,key=lambda z:z[:3])[3]if forms else None

def verify(m,f,n,d,panels,rank=True):
    if f is None:return {'admitted':False,'exact_law_match':False,'canonical_form':None,'domain':False,'panels':{},'evidence_tier':'UNRESOLVED'}
    valid,nodes=domain(m,f);match=sp.Poly(sx(f[0])*sx(d)-sx(f[1])*sx(n),*XYZ).is_zero
    results={}
    for k,v in panels.items():
        ok,rs=panel(m,f,v);results[k]={'pass':ok,'rows':rs}
    admitted=bool(rank and valid and all(r['pass']for r in results.values()))
    l=m['evidence'].EvidenceLedger();l.add(m['evidence'].EvidenceTier.EMPIRICAL if admitted else m['evidence'].EvidenceTier.UNRESOLVED,'bounded synthetic contrast evidence only')
    return {'admitted':admitted,'exact_law_match':bool(match),'canonical_form':[encode(p)for p in f],
            'domain':valid,'domain_nodes':nodes,'panels':results,'evidence_tier':l.for_clearance().tier.value}

def fixture(laws,seed):
    rng=random.Random(seed);out=[]
    for i,(name,n,d)in enumerate(laws):
        n={e:Q(v)for e,v in n.items()};d={e:Q(v)for e,v in d.items()};dim='mass'if i%2 else 'length'
        for regime in ('exact','noisy'):
            b={k:[measure(n,d,point,regime,random.Random(rng.getrandbits(64)),dim)for point in pts]for k,pts in SPLITS.items()}
            out.append((name,regime,n,d,b,dim))
    return out
def blind_laws():
    rng=random.Random(SEED+71);terms=[e for e in product(range(3),repeat=3)if sum(e)<=2];out=[]
    for i in range(4):
        active=sorted(set(rng.sample(terms,5)+[(1,0,1),(0,1,0)]))
        n={e:rng.choice((-3,-2,-1,1,2,3))for e in active}
        d={(0,0,0):rng.randint(1,3),(1,0,0):rng.randint(0,2),(0,1,0):rng.randint(0,2),(0,0,1):rng.randint(0,2)}
        out.append(('blind_'+str(i),n,{e:v for e,v in d.items()if v}))
    return out

def linked(row,sources):
    from . import contract as c
    p={a['path']:a for a in sources};producer=p[r2.MODULES['implicit'][1]];verifier=p[r2.MODULES['interval'][1]]
    gtc=p[r2.MODULES['gtc'][1]];joint=p['metrology/joint_interval.py'];evr=p[r2.MODULES['evidence'][1]];imv=p[r2.MODULES['implicit_verify'][1]]
    dim=[1,0,0,0,0,0,0]if row['dimension']=='length'else[0,1,0,0,0,0,0]
    scalar=lambda v:c.rational(Q(v).numerator,Q(v).denominator)
    problem=c.make_problem(domain='physical',inputs={'normalized_output_unit':'mm'if row['dimension']=='length'else'g',
        'frozen_measurements':row['fixture'],'hashes':row['input_hashes'],'declared_domain':[[scalar(DOM[0]),scalar(DOM[1])]]*3},
        objective='Recover a bounded trivariate contrast law under declared paired common bias',
        assumptions=['Synthetic data only, no physical experiment','Declared shared specimen bias and bounded transfer uncertainty',
                     'Candidate prior is bounded, no holdout fitting','Inputs dimensionless; paired output units declared'],
        units={'x':[0]*7,'y':[0]*7,'z':[0]*7,'contrast':dim},constraints=['Sharp affine contrast calibration','Robust degree-three feature observability',
                      'Full-domain nonvanishing denominators and all frozen range containment'],
        provenance=[producer,verifier,gtc,joint,evr,imv])
    v=row['r5'];cand=c.make_candidate(problem,producer=producer,
        result={'canonical_numerator_denominator_exclusion':[[[e,scalar(a)]for e,a in q]for q in v['canonical_form']],
                'training_stats':row['stats']},provenance=[producer,gtc,joint])
    checks=[{'name':'robust_design_rank','passed':row['stats']['rank_certificate']['passed'],'evidence':row['stats']['rank_certificate']},
            {'name':'joint_calibration_witnesses','passed':True,'evidence':{'certificate_hash':r2.digest(row['calibration_certificates']),'count':sum(map(len,row['calibration_certificates'].values()))}},
            {'name':'domain_coverage','passed':v['domain'],'evidence':{'nodes':v['domain_nodes']}},
            *[{'name':k+'_containment','passed':a['pass'],'evidence':{'rows':len(a['rows']),'hash':r2.digest(a)}}for k,a in v['panels'].items()],
            {'name':'synthetic_evidence_gate','passed':v['admitted'],'evidence':{'actual_physical_status':'UNRESOLVED'}}]
    receipt=c.make_receipt(problem,cand,verifier=verifier,status='pass'if v['admitted']else'fail',checks=checks,provenance=[verifier,evr,joint,imv]);c.validate_receipt(receipt,problem,cand)
    return {'problem':problem,'candidate':cand,'receipt':receipt}

def study_panel(m,frozen,sources):
    hashes=[{k:r2.digest(v)for k,v in b.items()}for _,_,_,_,b,_ in frozen];rows=[]
    for (name,regime,n,d,b,dim),hh in zip(frozen,hashes):
        panels={k:calibrate(m,v)for k,v in b.items()}
        sep={k:[dict(r,lo=r['separate_lo'],hi=r['separate_hi'],y=(r['separate_lo']+r['separate_hi'])/2)for r in v]for k,v in panels.items()}
        old=bivar_baseline(m,sep['training'])
        new,stats=propose(m,panels['training']);alt,astats=propose(m,sep['training'])
        calibration={k:[r['certificate']for r in v]for k,v in panels.items()}
        widths=[(r['hi']-r['lo'],r['separate_hi']-r['separate_lo'])for v in panels.values()for r in v]
        row={'name':name,'regime':regime,'dimension':dim,'fixture':b,'input_hashes':hh,'truth_after_proposal':[encode(n),encode(d)],
             'stats':stats,'separate_stats':astats,'calibration_certificates':calibration,
             'joint_width_sum':str(sum(a for a,b in widths)),'separate_width_sum':str(sum(b for a,b in widths)),
             'strict_narrower':sum(a<b for a,b in widths),'calibration_count':len(widths),
             'r4_pair_portfolio':verify(m,old,n,d,sep),'r5_separate':verify(m,alt,n,d,sep,astats['rank_certificate']['passed']),
             'r5':verify(m,new,n,d,panels,stats['rank_certificate']['passed'])}
        if row['r5']['canonical_form'] is not None:row.update(linked(row,sources))
        assert hh=={k:r2.digest(v)for k,v in b.items()}
        rows.append(row)
    totals={k:{'runs':len(rows),'admitted':sum(r[k]['admitted']for r in rows),'verified_exact':sum(r[k]['admitted']and r[k]['exact_law_match']for r in rows),
               'wrong_admitted':sum(r[k]['admitted']and not r[k]['exact_law_match']for r in rows)}for k in ('r4_pair_portfolio','r5_separate','r5')}
    return {'fixture_commitment':r2.digest(hashes),'totals':totals,'rows':rows,'calibration_count':sum(r['calibration_count']for r in rows),
            'strict_narrower':sum(r['strict_narrower']for r in rows),'joint_width_sum':str(sum(Q(r['joint_width_sum'])for r in rows)),
            'separate_width_sum':str(sum(Q(r['separate_width_sum'])for r in rows))}

def controls(m):
    rng=random.Random(SEED+82);n={(1,0,0):Q(1),(0,1,0):Q(1),(0,0,1):Q(1)};d={(0,0,0):Q(1)}
    doc=measure(n,d,(Q(1),)*3,'noisy',rng,'length');res=[]
    # Structural absence: without reference, individual effect unidentifiable, paired contrast remains identified.
    absent=dict(doc,reference=[]);contrast=calibration_document(absent);effect=calibration_document(absent,(1,0,0,0))
    c=m['joint'].identify(contrast);a=m['joint'].identify(effect)
    res.append({'control':'missing_ref_individual_absence','passed':a['status']=='not_identified'and m['joint'].verify(effect,a)and c['status']=='bounded'and m['joint'].verify(contrast,c),
                'individual':a,'contrast':c})
    # Contradictory independent reference bounds force Farkas incompatibility.
    q=json.loads(json.dumps(doc));v=q['reference'][0].copy();v['estimate']=str(Q(v['estimate'])+100/r2.UNIT[v['unit']][1]);q['reference'].append(v)
    model=calibration_document(q);cert=m['joint'].identify(model)
    res.append({'control':'conflicting_references','passed':cert['status']=='inconsistent'and m['joint'].verify(model,cert),'certificate':cert})
    # Tampered bound proof rejected by exact checker.
    model=calibration_document(doc);good=m['joint'].identify(model);bad=json.loads(json.dumps(good));bad['interval'][1]='999'
    res.append({'control':'tampered_bound','passed':not m['joint'].verify(model,bad)})
    # Tight contrast identifies a wrong law that separate transferred intervals cannot exclude.
    row=calibrate(m,[doc])[0];mid=row['y'];wrong=mid+Q(1,32)
    f=canonical(m,{(0,0,0):wrong},d);joint_ok,_=panel(m,f,[row]);sep_ok,_=panel(m,f,[dict(row,lo=row['separate_lo'],hi=row['separate_hi'])])
    res.append({'control':'shared_systematic_cancellation_discriminates_wrong_law','passed':not joint_ok and sep_ok})
    # Near-planar coordinates: full center rank can be spurious under uncertain observations.
    pts=[(Q(i,16),Q(j,16),Q(i+j,32))for i,j in product(range(5,32,5),repeat=2)]
    rows=[]
    for k,p in enumerate(pts):
        q=list(p);q[2]+=Q((k*k+3*k)%17-8,2**24);rows.append({'xyz':tuple(q),'er':(Q(1,2**19),)*3})
    rank=rank_cert(m,rows);res.append({'control':'near_planar_coordinate_alias','passed':not rank['passed'],'rank':rank})
    for name,p in [('plane_pole',{(1,0,0):Q(1),(0,1,0):Q(-1)}),('interior_pole',{(0,0,1):Q(1),(0,0,0):Q(-1)})]:
        for remove in (False,True):
            f=canonical(m,p if remove else d,p);ok,nodes=domain(m,f);res.append({'control':name+('_removable'if remove else ''),'passed':not ok,'nodes':nodes})
    return res

def run_study(repos):
    m,sources=load(repos);out=(Path(repos.get('study_output','stem-r5-output'))/'stem_r5').resolve()
    if out.is_relative_to(Path(__file__).resolve().parent):raise ValueError('protected output path')
    out.mkdir(parents=True,exist_ok=True)
    locked=fixture(blind_laws(),SEED+91);lock=r2.digest([{k:r2.digest(v)for k,v in b.items()}for _,_,_,_,b,_ in locked])
    dev=study_panel(m,fixture(DEV,SEED),sources);hold=study_panel(m,locked,sources)
    if hold['fixture_commitment']!=lock:raise AssertionError('holdout fixture drift')
    neg=controls(m)
    passed=all(r['passed']for r in neg)and all(p['totals']['r5']['wrong_admitted']==0 and p['totals']['r5']['verified_exact']>p['totals']['r4_pair_portfolio']['verified_exact']and p['strict_narrower']==p['calibration_count']for p in (dev,hold))
    full={'study':'AXIOM-NEXUS-R5-STEM','seed':SEED,'sources':sources,'scope':'bounded trivariate synthetic contrast laws under declared shared bias, no physical experiment or noisy-law uniqueness',
          'baseline_scope':'actual R4 bivariate pair portfolio on separately reference-transferred contrast, common exact trivariate range verifier; R5 separate ablation',
          'holdout_lock':lock,'development':dev,'independent_holdout':hold,'controls':neg,'passed':passed}
    data=(json.dumps(full,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode();(out/'study.json').write_bytes(data)
    compact={k:v for k,v in full.items()if k not in ('development','independent_holdout')}
    for k in ('development','independent_holdout'):
        compact[k]={q:v for q,v in full[k].items()if q!='rows'}
        compact[k]['rows']=[{'name':r['name'],'regime':r['regime'],'stats':r['stats'],'outcomes':{a:{q:v for q,v in r[a].items()if q!='panels'}for a in ('r4_pair_portfolio','r5_separate','r5')}}for r in full[k]['rows']]
    compact['artifact_sha256']=hashlib.sha256(data).hexdigest();compact['artifact']='stem_r5/study.json'
    return compact
def verify_study_result(result,repos):
    """Independently replay exact calibration and linked R5 evidence without LP or fitting."""
    from .contract import validate_receipt
    m,_=load(repos);base=Path(repos.get('study_output','stem-r5-output'))
    artifact=base/'stem_r5'/'study.json';data=artifact.read_bytes()
    if hashlib.sha256(data).hexdigest()!=result['artifact_sha256']:raise ValueError('artifact hash mismatch')
    full=json.loads(data);counts={'joint_certificates':0,'r5_receipts':0,'range_rows':0,'rank_certificates':0}
    for panel_key in ('development','independent_holdout'):
        a=full[panel_key]
        if a['fixture_commitment']!=r2.digest([r['input_hashes']for r in a['rows']]):raise ValueError('fixture commitment mismatch')
        if a['totals']!=result[panel_key]['totals']:raise ValueError('compact summary mismatch')
        for row in a['rows']:
            if row['input_hashes']!={k:r2.digest(v)for k,v in row['fixture'].items()}:raise ValueError('frozen fixture mismatch')
            reconstructed={}
            for key,docs in row['fixture'].items():
                certs=row['calibration_certificates'][key]
                if len(certs)!=len(docs):raise ValueError('certificate count mismatch')
                reconstructed[key]=[]
                for doc,cert in zip(docs,certs):
                    model=calibration_document(doc)
                    if cert['status']!='bounded'or not m['joint'].verify(model,cert):raise ValueError('joint certificate rejected')
                    lo,hi=map(Q,cert['interval']);reconstructed[key].append({'xyz':tuple(map(Q,doc['coordinates'])),
                        'er':tuple(map(Q,doc['coordinate_bounds'])),'lo':lo,'hi':hi})
                    counts['joint_certificates']+=1
            if rank_cert(m,reconstructed['training'],selected_rows=row['stats']['rank_certificate'].get('chosen_rows'))!=row['stats']['rank_certificate']:raise ValueError('rank certificate mismatch')
            counts['rank_certificates']+=1
            if row['r5']['canonical_form'] is None:continue
            validate_receipt(row['receipt'],row['problem'],row['candidate']);counts['r5_receipts']+=1
            f=tuple({tuple(e):Q(c)for e,c in p}for p in row['r5']['canonical_form'])
            ok,nodes=domain(m,f)
            if ok!=row['r5']['domain']or nodes!=row['r5']['domain_nodes']:raise ValueError('domain replay mismatch')
            for key,rr in reconstructed.items():
                ok,entries=panel(m,f,rr)
                if {'pass':ok,'rows':entries}!=row['r5']['panels'][key]:raise ValueError('range replay mismatch')
                counts['range_rows']+=len(entries)
    if full['holdout_lock']!=full['independent_holdout']['fixture_commitment']:raise ValueError('holdout lock mismatch')
    if not all(c['passed']for c in full['controls']):raise ValueError('adverse controls refused')
    return {'passed':True,**counts,'scope':'pure exact certificate and interval replay; no fitting or new LP'}

if __name__=='__main__':
    repos={p:str(Path(sys.argv[1])/p)for p in r2.PINS};repos['study_output']=sys.argv[2]if len(sys.argv)>2 else'stem-r5-output'
    r=run_study(repos);print(json.dumps(r,sort_keys=True,separators=(',',':')));sys.exit(0 if r['passed']else 1)
