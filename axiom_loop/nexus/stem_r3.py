"""AXIOM-NEXUS R3: bounded synthetic STEM laws, vectorized search and exact range certificates.

Search is a floating-point proposal filter only; SCIENTIA independently replays each survivor.
GTC preserves denominator domain exclusions. APEDP outward interval arithmetic independently
certifies a range using a centered derivative and monotone endpoint evaluation. MAG reference
transfer and APEDP evidence tiers remain unchanged. No physical-law or general uniqueness claim.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from math import gcd, comb, floor, ceil
from pathlib import Path
import hashlib,json,random,sys,time
import numpy as np
from . import stem_upgrade as r2

SEED=202612311359
# Predeclared finite test families; [1/4, 9/2] dimensionless input.
LAWS=(
 r2.Law('new_affine',(-3,4),(1,),'length'),
 r2.Law('new_quadratic',(3,-4,1),(1,),'mass'),
 r2.Law('new_cubic',(-2,3,-2,1),(1,),'length'),
 r2.Law('new_inverse',(5,),(3,2),'mass'),
 r2.Law('new_quartic',(16,-32,24,-8,1),(1,),'length'),
 r2.Law('new_quintic',(-3,4,-3,2,-1,1),(1,),'mass'),
 r2.Law('new_cubic_den',(3,1),(2,0,1,1),'length'),
 r2.Law('new_quartic_ratio',(1,-4,3,-2,1),(2,1,1),'mass'),
 r2.Law('new_quintic_ratio',(1,-2,1,0,1,-1),(3,1,0,1),'length'),
 r2.Law('new_turning_ratio',(4,-4,1),(1,0,1),'mass'),
 r2.Law('new_fractional',(3,-1,2),(2,),'length'),
 r2.Law('new_signed_den',(3,1,1),(3,-1,1,1),'mass'),
)
SPLITS={'training':tuple(Q(i,32) for i in range(9,113,2)),
        'interpolation':tuple(Q(i,32) for i in range(12,104,4)),
        'forward':tuple(Q(i,64) for i in range(232,257,2)),
        'replication':tuple(Q(i,64) for i in range(261,285,2))}
DENOMINATORS=tuple(den for deg in range(4) for den in product(range(-3,4),repeat=deg+1)
                   if den[-1]>0)

def measure(law,x,rng,regime):
    doc=r2.measure(law,x,rng,regime=regime)
    # A *declared* higher-resolution input sensor, same for all comparison arms.
    # Preserve uncertain input: error bound 1/2^19, perturbation 1/2^21.
    dx=Q(rng.choice((-1,1)),2**21) if regime=='noisy' else Q(0)
    doc['x']=str(x+dx);doc['x_bound']=str(Q(1,2**19))
    return doc

def centered(iv,poly,x,xe):
    # Exact change of variable x+t; interval Horner in small t.
    a=tuple(sum(Q(poly[j])*comb(j,i)*x**(j-i) for j in range(i,len(poly)))
            for i in range(len(poly)))
    return r2.horner(iv,a,iv.interval(-xe,xe))

def range_value(m,form,x,xe):
    iv=m['interval'];g=m['gtc'];n,d,h=form
    hz=centered(iv,h,x,xe);dz=centered(iv,d,x,xe)
    if hz[0]<=0<=hz[1] or dz[0]<=0<=dz[1]: raise ArithmeticError('domain not certified over input interval')
    dn=g.sub(g.mul(g.deriv(n),d),g.mul(n,g.deriv(d)))
    drv=centered(iv,dn,x,xe)
    if drv[0]>=0 or drv[1]<=0:
        endpoints=[r2.poly_value(n,z)/r2.poly_value(d,z) for z in (x-xe,x+xe)]
        v=iv.interval(min(endpoints),max(endpoints));kind='monotone_endpoint'
    else:
        v=iv.mul(centered(iv,n,x,xe),iv.inv(centered(iv,d,x,xe)));kind='centered_horner'
    lo,hi=Q(v[0],iv.S),Q(v[1],iv.S)
    # Second rigorous enclosure when feasible; intersection remains rigorous.
    try:
        a,b=r2.interval_value(iv,form,x,xe);lo=max(lo,a);hi=min(hi,b)
    except ArithmeticError:pass
    if lo>hi:raise AssertionError('incompatible independent interval enclosures')
    return lo,hi,kind

def domain_check(m,form,lo=Q(1,4),hi=Q(9,2)):
    iv=m['interval'];d,h=form[1:]
    # Only nonvanishing excluded domain polynomial is required. Do not ignore a canceled pole.
    def recurse(a,b,depth):
        z=centered(iv,h,(a+b)/2,(b-a)/2);w=centered(iv,d,(a+b)/2,(b-a)/2)
        if (z[0]>0 or z[1]<0) and (w[0]>0 or w[1]<0):return True
        if depth==0:return False
        mid=(a+b)/2
        return recurse(a,mid,depth-1) and recurse(mid,b,depth-1)
    return recurse(lo,hi,10)

def eval_panel(m,form,rows):
    out=[]
    for r in rows:
        try:
            lo,hi,kind=range_value(m,form,r['x'],r['xe'])
        except ArithmeticError:return False,out
        ok=r['lo']<=lo<=hi<=r['hi']
        n,d,_=form
        # Exact independent interior point control; not used in range proof.
        sample=[r2.poly_value(n,r['x']+k*r['xe']/4)/r2.poly_value(d,r['x']+k*r['xe']/4) for k in range(-4,5)]
        assert all(lo<=v<=hi for v in sample)
        out.append({'x':str(r['x']),'x_hard_bound':str(r['xe']),'measurement_interval':[str(r['lo']),str(r['hi'])],
                    'predicted_interval':[str(lo),str(hi)],'contained':bool(ok),'method':kind})
    return all(r['contained'] for r in out),out

def proposal(m,rows,*,raw=False):
    """Fixed denominator prior, vectorized QR proposal, exact survivor gate. No holdout access."""
    xs=np.array([float(r['x']) for r in rows]);ys=np.array([float(r['raw'] if raw else r['y']) for r in rows])
    center=(xs.min()+xs.max())/2;scale=np.max(abs(xs-center));z=(xs-center)/scale
    dp=np.array([list(d)+[0]*(4-len(d)) for d in DENOMINATORS],dtype=float).T
    values=np.vander(xs,4,increasing=True)@dp
    widths=np.array([float((r['hi']-r['lo'])/2) for r in rows])
    train=[dict(r,lo=r['raw']-(r['hi']-r['lo'])/2,hi=r['raw']+(r['hi']-r['lo'])/2) for r in rows] if raw else rows
    found={};screened=0;qr_replayed=0;exact_forms=0;expanded=0
    for degree in range(6):
        V=np.vander(z,degree+1,increasing=True)
        q,r=np.linalg.qr(V,mode='reduced')
        coef=np.linalg.solve(r,q.T@(ys[:,None]*values))
        transform=np.array([[comb(j,i)*(-center)**(j-i)/scale**j if j>=i else 0 for j in range(degree+1)] for i in range(degree+1)])
        unrounded=transform@coef
        nums=np.rint(unrounded).astype('int64')
        reconstructed=np.vander(xs,degree+1,increasing=True)@nums
        # Only a proposal filter: allow generous roundoff slack before exact gate.
        valid=np.all(abs(reconstructed-ys[:,None]*values)<=abs(values)*widths[:,None]+1e-7*(1+abs(reconstructed)),axis=0)
        valid &= np.all(abs(nums)<=32,axis=0) & np.all(abs(values)>1e-9,axis=0)
        # Exact screening for nearest rounding first. For high-order laws with
        # no feasible previous form, also search floor/ceil neighborhoods on
        # continuous fits consistent with the training hard bounds.
        candidates=[(int(k),tuple(map(int,nums[:,k]))) for k in np.flatnonzero(valid)]
        if degree>=4 and not found:
            continuous=V@coef
            plausible=np.all(abs(continuous-ys[:,None]*values)<=2*abs(values)*widths[:,None]+1e-7*(1+abs(continuous)),axis=0)
            plausible &= np.all(abs(unrounded)<=33,axis=0) & np.all(abs(values)>1e-9,axis=0) & ~valid
            xv=np.vander(xs,degree+1,increasing=True)
            for k in np.flatnonzero(plausible):
                choices=[(floor(v),ceil(v)) if abs(v-round(v))>=0.15 else (round(v),) for v in unrounded[:,k]]
                variants=np.array(list(product(*choices)),dtype='int64').T
                expanded+=variants.shape[1]
                rv=xv@variants
                keep=np.all(abs(rv-ys[:,None]*values[:,k,None])<=abs(values[:,k,None])*widths[:,None]+1e-7*(1+abs(rv)),axis=0)
                keep &= np.all(abs(variants)<=32,axis=0)
                candidates.extend((int(k),tuple(map(int,variants[:,j]))) for j in np.flatnonzero(keep))
        for k,num in candidates:
            screened+=1;den=DENOMINATORS[k]
            if gcd(*den,*num)!=1:continue # primitive combined integral form, not denominator alone
            # Independent SCIENTIA Householder QR replay of vectorized proposer.
            fit=m['regression'].fit([(float(x),float(y*d)) for x,y,d in zip(xs,ys,values[:,k])],degree=degree)
            coeff=[sum(fit.coefficients[j]*comb(j,i)*(-fit.center)**(j-i)/fit.scale**j for j in range(i,degree+1)) for i in range(degree+1)]
            menu=[(floor(v),ceil(v)) if abs(v-round(v))>=0.15 else (round(v),) for v in coeff]
            if not all(a in opts for a,opts in zip(num,menu)):continue
            qr_replayed+=1
            t=('d',r2.trees(num),r2.trees(den));f=m['gtc'].rational_form(t)
            if f in found:continue
            if f[2]==m['gtc'].Z or not domain_check(m,f):continue
            if not all(r['lo']<=r2.poly_value(f[0],r['x'])/r2.poly_value(f[1],r['x'])<=r['hi'] for r in train):continue
            exact_forms+=1
            ok,_=eval_panel(m,f,train)
            if not ok:continue
            complexity=(sum(len(p)-1 for p in f),sum(bool(v) for p in f for v in p))
            found[f]=(complexity,t)
    stats={'engine':'vectorized scaled QR + independent SCIENTIA Householder replay + exact GTC/APEDP gate',
           'denominators':len(DENOMINATORS),'vectorized_candidates':6*len(DENOMINATORS),
           'expanded_lattice_neighbors':expanded,'screened_survivors':screened,'independent_qr_replays':qr_replayed,'exact_midpoint_forms':exact_forms,
           'feasible_forms':len(found),'prior':'joint primitive integer numerator/denominator; den deg<=3 coeff[-3,3]; num deg<=5 coeff[-32,32]; bounded floor/ceil neighbors'}
    if not found:return None,stats
    best=min(v[0] for v in found.values());selected=[(f,t) for f,(k,t) in found.items() if k==best]
    stats['minimal_form_count']=len(selected)
    return (selected[0] if len(selected)==1 else None),stats

def verify(m,candidate,law,blocks,method):
    if candidate is None:return {'admitted':False,'exact_law_match':False,'canonical_form':None,'panels':{},'domain':False,'evidence_tier':'UNRESOLVED'}
    f,t=candidate
    assert f==m['gtc'].sympy_form(t)
    domain=domain_check(m,f) if method=='r3' else r2.domain_check(m['interval'],f)
    panels={}
    for k,v in blocks.items():
        ok,rows=eval_panel(m,f,v) if method=='r3' else r2.evaluate_holdout(m['interval'],f,v)
        panels[k]={'pass':ok,'rows':rows}
    admitted=domain and all(v['pass'] for v in panels.values())
    ledger=m['evidence'].EvidenceLedger()
    ledger.add(m['evidence'].EvidenceTier.EMPIRICAL if admitted else m['evidence'].EvidenceTier.UNRESOLVED,
               'synthetic exact-domain and frozen calibration panels only' if admitted else 'refused')
    return {'admitted':admitted,'exact_law_match':bool(r2.symbolic_oracle(f,law)),'canonical_form':r2.encode_form(f),
            'panels':panels,'domain':domain,'evidence_tier':ledger.for_clearance().tier.value}

def link(row,sources):
    """Receipt binds exact form and frozen panel checks, not a physical truth claim."""
    from . import contract as c
    bypath={a['path']:a for a in sources}
    producer=bypath[r2.MODULES['regression'][1]]
    verifier=bypath[r2.MODULES['interval'][1]]
    mag=bypath[r2.MODULES['mag'][1]]
    gtc=bypath[r2.MODULES['gtc'][1]]
    ev=bypath[r2.MODULES['evidence'][1]]
    dim=[1,0,0,0,0,0,0] if row['dimension']=='length' else [0,1,0,0,0,0,0]
    def scalar(s):
        q=Q(s);return c.rational(q.numerator,q.denominator)
    problem=c.make_problem(domain='physical',inputs={'normalized_output_unit':'mm' if row['dimension']=='length' else 'g',
        'calibration_and_frozen_panels':row['fixture'],'hashes':row['input_hashes'],'declared_domain':[scalar('1/4'),scalar('9/2')]},
        objective='Recover bounded univariate polynomial or rational candidate from calibrated training observations',
        assumptions=['Synthetic data only, no physical experiment','Additive shared bias per observation; exact declared hard bounds',
          'Fixed denominator and numerator prior; no holdout fitting','Inputs dimensionless and output unit declared'],
        units={'x':[0]*7,'y':dim},constraints=['Candidate defined over full declared domain',
           'All candidate interval outputs contained in all frozen calibrated measurements'],provenance=[producer,verifier,mag,gtc,ev])
    result=row['r3'];cand=c.make_candidate(problem,producer=producer,
        result={'canonical_numerator_denominator_exclusion':[[scalar(v) for v in poly] for poly in result['canonical_form']],
                'training_stats':row['r3_stats']},provenance=[producer,mag,gtc])
    checks=[{'name':'domain_coverage','passed':result['domain'],'evidence':{'adaptive_bisection_max_depth':10}},
        *[{'name':k+'_containment','passed':v['pass'],'evidence':{'rows':len(v['rows']),
           'contained':sum(x['contained'] for x in v['rows']),'panel_receipt_sha256':r2.digest(v)}} for k,v in result['panels'].items()],
        {'name':'APEDP_synthetic_evidence_gate','passed':result['admitted'],
         'evidence':{'synthetic_tier':result['evidence_tier'],'actual_physical_status':'UNRESOLVED'}}]
    receipt=c.make_receipt(problem,cand,verifier=verifier,status='pass' if result['admitted'] else 'fail',checks=checks,provenance=[verifier,ev])
    c.validate_receipt(receipt,problem,cand)
    return {'problem':problem,'candidate':cand,'receipt':receipt}

def range_challenge(m):
    """Fixed known-law stress panel: same measurement on each enclosure method.
    These are verification tests, not fitted-law discoveries.
    """
    rng=random.Random(SEED+733)
    laws=[
        (r2.Law('quadratic_turn',(1,-2,1),(1,),'length'),Q(1)),
        (r2.Law('quartic_turn',(16,-32,24,-8,1),(1,),'mass'),Q(2)),
        (r2.Law('rational_turn',(4,-4,1),(1,1),'length'),Q(2)),
        (r2.Law('quartic_turn_shift',(81,-108,54,-12,1),(1,),'mass'),Q(3)),
    ]
    rows=[]
    for law,root in laws:
        f=m['gtc'].rational_form(('d',r2.trees(law.num),r2.trees(law.den)))
        for i in (-3,-2,-1,1,2,3):
            x=root+Q(i,256);doc=r2.measure(law,x,rng,regime='noisy')
            doc['x']=str(x);doc['x_bound']=str(Q(1,32))
            a=r2.calibrate(m['mag'],[doc])
            old,old_rows=r2.evaluate_holdout(m['interval'],f,a)
            new,new_rows=eval_panel(m,f,a)
            rows.append({'law':law.name,'measurement':doc,'canonical_form':r2.encode_form(f),
                         'r2_admitted':old,'r3_admitted':new,'r2':old_rows,'r3':new_rows})
    return {'scope':'24 known-law synthetic range certificate stress cases, no fitting',
            'cases':len(rows),'r2_admitted':sum(r['r2_admitted'] for r in rows),
            'r3_admitted':sum(r['r3_admitted'] for r in rows),'rows':rows}

def independent_holdout(m,sources=None):
    """Second predeclared structural panel after freezing R3 proposal rules.
    No adaption from this panel; each arm sees only its own training observations.
    """
    rng=random.Random(SEED+89173)
    # Independent deterministic coefficient draw and positive denominator prior.
    # Families are selected by degree, not by inspecting performance.
    cases=[]
    for i,(nd,dd) in enumerate(((1,0),(2,0),(3,1),(4,0),(5,0),(4,2),(5,3),(3,3))):
        num=tuple(rng.randint(-6,6) for _ in range(nd))+(rng.choice((-3,-2,-1,1,2,3)),)
        den=(rng.randint(1,3),)+tuple(rng.randint(0,3) for _ in range(max(0,dd-1)))+(rng.randint(1,3),) if dd else (rng.randint(1,3),)
        law=r2.Law('blind_'+str(i),num,den,'length' if i%2==0 else 'mass')
        for regime in ('exact','noisy'):
            b={k:[measure(law,x,random.Random(rng.getrandbits(64)),regime) for x in xs] for k,xs in SPLITS.items()}
            cases.append((law,regime,b))
    commitment=r2.digest([{k:r2.digest(v) for k,v in b.items()} for _,_,b in cases])
    rows=[]
    for law,regime,b in cases:
        blocks={k:r2.calibrate(m['mag'],v) for k,v in b.items()}
        old,ostats=r2.denominator_portfolio(m,blocks['training'])
        new,nstats=proposal(m,blocks['training'])
        row={'law':law.name,'regime':regime,'dimension':law.dimension,'fixture':b,
             'input_hashes':{k:r2.digest(v) for k,v in b.items()},'r2_stats':ostats,'r3_stats':nstats,
             'r2':verify(m,old,law,blocks,'r2'),'r3':verify(m,new,law,blocks,'r3')}
        if sources and row['r3']['canonical_form'] is not None:row.update(link(row,sources))
        rows.append(row)
    totals={k:{'runs':len(rows),'admitted':sum(r[k]['admitted'] for r in rows),
               'exact_matches':sum(r[k]['exact_law_match'] for r in rows),
               'verified_exact':sum(r[k]['admitted'] and r[k]['exact_law_match'] for r in rows),
               'wrong_admitted':sum(r[k]['admitted'] and not r[k]['exact_law_match'] for r in rows)}
            for k in ('r2','r3')}
    return {'fixture_commitment':commitment,'totals':totals,'rows':rows,
            'scope':'second finite independently seeded structural holdout, published irrespective of outcome'}

def _run_full(repos):
    m,sources=r2.load(repos);rng=random.Random(SEED);runs=[];controls=[]
    # Construct and hash *all* panels before fitting. Train-only proposal code receives only training rows.
    fixtures=[(law,regime,{k:[measure(law,x,random.Random(rng.getrandbits(64)),regime) for x in xs] for k,xs in SPLITS.items()})
              for law in LAWS for regime in ('exact','noisy')]
    fixture_hashes=[{k:r2.digest(v) for k,v in b.items()} for _,_,b in fixtures]
    for (law,regime,b),hashes in zip(fixtures,fixture_hashes):
        blocks={k:r2.calibrate(m['mag'],v) for k,v in b.items()}
        old,ostats=r2.denominator_portfolio(m,blocks['training'])
        new,nstats=proposal(m,blocks['training'])
        raw,rstats=proposal(m,blocks['training'],raw=True)
        row={'law':law.name,'regime':regime,'dimension':law.dimension,'fixture':b,'input_hashes':hashes,
             'r2_stats':ostats,'r3_stats':nstats,'raw_stats':rstats,'r2':verify(m,old,law,blocks,'r2'),
             'r3':verify(m,new,law,blocks,'r3'),'r3_old_range':verify(m,new,law,blocks,'r2'),
             'r3_uncalibrated':verify(m,raw,law,blocks,'r3')}
        assert hashes=={k:r2.digest(v) for k,v in b.items()}
        if row['r3']['canonical_form'] is not None:row.update(link(row,sources))
        runs.append(row)
    # R2 noisy cubic panel unchanged, isolate certificate improvement only.
    old_rng=random.Random(r2.SEED);r2_cubic=None
    for law in r2.LAWS[:3]:
        for regime in ('exact','noisy'):
            b={k:[r2.measure(law,x,random.Random(old_rng.getrandbits(64)),regime=regime) for x in xs] for k,xs in [('training',[Q(i,16) for i in range(5,37)]),('interpolation',[Q(2*i+1,32) for i in range(5,21)]),('forward',[Q(i,32) for i in range(80,96)]),('replication',[Q(i,32) for i in range(112,128)])]}
            if law.name=='cubic' and regime=='noisy':
                blocks={k:r2.calibrate(m['mag'],v) for k,v in b.items()}
                candidate,stats=r2.denominator_portfolio(m,blocks['training'])
                a=verify(m,candidate,law,blocks,'r2');c=verify(m,candidate,law,blocks,'r3')
                # Measurement-design certificate, not a retroactive repair: find a
                # sufficient tighter input radius under unchanged measured output bounds.
                repairs=[]
                if candidate is not None:
                    f,_=candidate
                    for panel,measurements in blocks.items():
                        for measurement,check in zip(measurements,c['panels'][panel]['rows']):
                            if check['contained']:continue
                            x=measurement['x'];xe=measurement['xe']
                            lo,hi=Q(0),xe
                            def accepted(radius):
                                a0,b0,_=range_value(m,f,x,radius)
                                return measurement['lo']<=a0<=b0<=measurement['hi']
                            if not accepted(lo):continue
                            for _ in range(20):
                                mid=(lo+hi)/2
                                if accepted(mid):lo=mid
                                else:hi=mid
                            repairs.append({'panel':panel,'x':str(x),'declared_radius':str(xe),
                                            'sufficient_radius':str(lo),'first_refused_radius':str(hi),
                                            'sufficient_radius_fraction':str(lo/xe)})
                r2_cubic={'r2':a,'r3':c,'unchanged_fixture_hashes':{k:r2.digest(v) for k,v in b.items()},'proposal':stats,
                          'measurement_design_only':repairs}
    # Negative controls independent of truth matching.
    for name in ('missing_reference','wrong_units','negative_error','contradictory_reference'):
        try:r2.calibrate(m['mag'],[r2.measure(LAWS[0],Q(1),rng,bad=name)]);refused=False
        except ValueError:refused=True
        controls.append({'control':name,'refused':refused})
    for name,t in [('removable_pole',('d',r2.trees((-2,1)),r2.trees((-2,1)))),('interior_pole',('d',r2.trees((1,)),r2.trees((-2,1))))]:
        f=m['gtc'].rational_form(t);controls.append({'control':name,'refused':not domain_check(m,f)})
    # A wrong held-out output cannot be excused as proposer improvement.
    law=LAWS[0];a=measure(law,Q(4),rng,'noisy');v=a['specimen'][0];v['estimate']=str(Q(v['estimate'])+Q(10)/r2.UNIT[v['unit']][1])
    f=m['gtc'].rational_form(('d',r2.trees(law.num),r2.trees(law.den)))
    ok,_=eval_panel(m,f,r2.calibrate(m['mag'],[a]));controls.append({'control':'heldout_outcome_shift','refused':not ok})
    # Deliberately too-wide uncertain input and valid, narrower measured output: must refuse even at exact center.
    row={'x':Q(4),'xe':Q(1,4),'lo':Q(129,10),'hi':Q(131,10)}
    ok,_=eval_panel(m,f,[row]);controls.append({'control':'overwide_input_not_discarded','refused':not ok})
    totals={k:{'runs':len(runs),'admitted':sum(r[k]['admitted'] for r in runs),
               'exact_matches':sum(r[k]['exact_law_match'] for r in runs),
               'verified_exact':sum(r[k]['admitted'] and r[k]['exact_law_match'] for r in runs),
               'wrong_admitted':sum(r[k]['admitted'] and not r[k]['exact_law_match'] for r in runs)}
            for k in ('r2','r3','r3_old_range','r3_uncalibrated')}
    challenge=range_challenge(m)
    holdout=independent_holdout(m,sources)
    return {'study':'AXIOM-NEXUS-R3-STEM','seed':SEED,'sources':sources,
            'scope':'bounded synthetic univariate rational law prior, exact directed range certification; no physical inference',
            'development_panel':True,'fixture_commitment':r2.digest(fixture_hashes),'totals':totals,'runs':runs,'controls':controls,
            'r2_noisy_cubic_replay':r2_cubic,'range_challenge':challenge,'independent_holdout':holdout,
            'passed':all(c['refused'] for c in controls) and totals['r3']['wrong_admitted']==0 and totals['r3']['verified_exact']>totals['r2']['verified_exact'] and challenge['r3_admitted']>challenge['r2_admitted'] and holdout['totals']['r3']['wrong_admitted']==0 and holdout['totals']['r3']['verified_exact']>=holdout['totals']['r2']['verified_exact']}

def run_study(repos):
    out=(Path(repos.get('study_output','stem-r3-output'))/'stem_r3').resolve()
    if out.is_relative_to(Path(__file__).resolve().parent):raise ValueError('study output must be outside protected module')
    out.mkdir(parents=True,exist_ok=True)
    full=_run_full(repos)
    artifact=out/'study.json'
    data=(json.dumps(full,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    artifact.write_bytes(data)
    compact={k:v for k,v in full.items() if k not in ('runs','r2_noisy_cubic_replay','range_challenge','independent_holdout')}
    compact['independent_holdout']={k:v for k,v in full['independent_holdout'].items() if k!='rows'}
    compact['range_challenge']={k:v for k,v in full['range_challenge'].items() if k!='rows'}
    compact['artifact_sha256']=hashlib.sha256(data).hexdigest()
    compact['artifact']='stem_r3/study.json'
    compact['runs']=[{'law':r['law'],'regime':r['regime'],'input_hashes':r['input_hashes'],
                       'r2_stats':r['r2_stats'],'r3_stats':r['r3_stats'],
                       **{k:{j:v for j,v in r[k].items() if j!='panels'} for k in ('r2','r3','r3_old_range','r3_uncalibrated')},
                       'receipt_status':r.get('receipt',{}).get('status')} for r in full['runs']]
    cubic=full['r2_noisy_cubic_replay']
    compact['r2_noisy_cubic_replay']={'unchanged_fixture_hashes':cubic['unchanged_fixture_hashes'],
               'r2_admitted':cubic['r2']['admitted'],'r3_admitted':cubic['r3']['admitted'],
               'r2_failed_rows':sum(not r['contained'] for v in cubic['r2']['panels'].values() for r in v['rows']),
               'r3_failed_rows':sum(not r['contained'] for v in cubic['r3']['panels'].values() for r in v['rows']),
               'measurement_design_only':cubic['measurement_design_only']}
    return compact

if __name__=='__main__':
    repos={p:str(Path(sys.argv[1])/p) for p in r2.PINS}
    repos['study_output']=sys.argv[2] if len(sys.argv)>2 else 'stem-r3-output'
    out=run_study(repos)
    print(json.dumps(out,sort_keys=True,separators=(',',':')))
    sys.exit(0 if out['passed'] else 1)
