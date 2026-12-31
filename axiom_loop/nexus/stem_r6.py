"""R6 coupled-output geometry: exact multichannel contrast calibration and sparse tensor-row transfer.

Synthetic bounded records. Anchor equations must pass separate frozen panels; a
target with only four training measurements can be proposed as a bounded integer
linear combination of two independently admitted rational anchor functions.
No unrestricted noisy-law uniqueness or physical experiment is asserted.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product,combinations
from pathlib import Path
import copy,hashlib,json,random,sys
import sympy as sp
from . import stem_r5 as r5
from . import stem_upgrade as r2
from . import semantic as sx, semantic_r5 as sem
from . import transfer_r4 as tr
from .contract import content_id,validate_receipt

SEED=202612312243
Z=(0,0,0);ONE={Z:Q(1)}
# Distinct rational denominators make the selected target potentially quadratic
# in its denominator, outside the R5 affine-denominator prior.
DEV=[
 ('mixed_polynomial',({Z:2,(1,0,0):3,(0,1,1):1}, {Z:1}),({Z:-1,(0,0,1):2,(1,1,0):-2},{Z:1}),(2,-3)),
 ('different_poles',({Z:3,(1,0,1):2,(0,1,0):1},{Z:2,(1,0,0):1}),({Z:1,(0,1,1):-2,(0,0,1):3},{Z:1,(0,1,0):1}),(3,2)),
 ('rational_polynomial',({Z:1,(1,1,0):1,(0,0,1):2},{Z:2,(0,0,1):1}),({Z:3,(1,0,0):-2,(0,1,1):1},{Z:1}),(-2,1)),
]
TARGET_POINTS=((Q(5,16),Q(14,16),Q(33,16)),(Q(33,16),Q(5,16),Q(14,16)),
               (Q(14,16),Q(33,16),Q(5,16)),(Q(24,16),Q(24,16),Q(24,16)))
def qpoly(p):return {e:Q(v)for e,v in p.items()if v}
def add(a,b):
    out=dict(a)
    for e,v in b.items():out[e]=out.get(e,Q(0))+v
    return {e:v for e,v in out.items()if v}
def scale(p,k):return {e:v*k for e,v in p.items()if v*k}
def combine(m,f,g,a,b):
    if not a and not b:return ({},dict(ONE),dict(ONE))
    if not a:return (scale(g[0],b),g[1],g[2])
    if not b:return (scale(f[0],a),f[1],f[2])
    mul=lambda x,y:r5.mul_gtc(m['gtc'],x,y)
    n=add(scale(mul(f[0],g[1]),a),scale(mul(g[0],f[1]),b));d=mul(f[1],g[1])
    c=r5.canonical(m,n,d)
    # Retain inherited exclusions even when cancellation erases a denominator.
    h=r5.norm(r5.from_expr(sp.Poly(r5.sx(mul(c[2],mul(f[2],g[2]))),*r5.XYZ,domain=sp.QQ).sqf_part().as_expr()))
    if mul(n,c[1])!=mul(c[0],d):raise AssertionError('GTC canonical cross-product mismatch')
    return c[0],c[1],h

def law_value(law,p):return r5.ev(law[0],p)/r5.ev(law[1],p)
def measurement(l1,l2,weights,point,regime,rng,dimension,target=False,nonspan=False):
    a=law_value(l1,point);b=law_value(l2,point)
    g=weights[0]*a+weights[1]*b
    if nonspan:g+=point[0]*point[1]*(point[2]-1)
    base=Q(rng.randint(-48,48),8);ba=Q(rng.randint(-48,48),8);bb=Q(rng.randint(-48,48),8);bc=Q(rng.randint(-48,48),8)
    t=Q(rng.choice((-1,1)),8192)if regime=='noisy'else Q(0)
    error=Q(1,256);p=lambda:Q(rng.choice((-1,1)),1024)if regime=='noisy'else Q(0)
    units=[u for u,v in r2.UNIT.items()if v[0]==dimension]
    sensor=lambda y:r2.encode_reading(y+p(),error,rng.choice(units))
    delta=[Q(rng.choice((-1,1)),2**22)if regime=='noisy'else Q(0)for _ in range(3)]
    common=Q(rng.choice((-1,1)),2**22)if regime=='noisy'else Q(0)
    doc={'coordinates':[str(v+e+common)for v,e in zip(point,delta)],'coordinate_bounds':[str(Q(1,2**19))]*3,
         'dimension':dimension,'channels':{'s0':[sensor(base+ba)],'s1':[sensor(base+a+ba)],
                   's2':[sensor(base+bb)],'s3':[sensor(base+b+bb)]},'target_present':target,'transfer_bound':str(Q(1,4096))}
    if target:doc['channels'].update({'s4':[sensor(base+g+bc)],'bridge_CB':[sensor(bc-bb+t)]})
    return doc
# parameters = [f1,f2,g,pedestal,bA,bB,bC,t]
COEFF={'s0':[0,0,0,1,1,0,0,0],'s1':[1,0,0,1,1,0,0,0],
       's2':[0,0,0,1,0,1,0,0],'s3':[0,1,0,1,0,1,0,0],
       's4':[0,0,1,1,0,0,1,0],'bridge_CB':[0,0,0,0,0,-1,1,1]}
def model(doc,target):
    rows=[]
    for name in sorted(doc['channels']):
        for raw in doc['channels'][name]:
            v=r2.convert(raw,doc['dimension']);a,e=Q(v['estimate']),Q(v['hard_error_bound'])
            rows.append({'coefficients':COEFF[name],'lower':str(a-e),'upper':str(a+e)})
    b=Q(doc['transfer_bound'])
    if b<0:raise ValueError('negative transfer bound')
    rows.append({'coefficients':[0,0,0,0,0,0,0,1],'lower':str(-b),'upper':str(b)})
    return {'rows':rows,'target':[int(j==target)for j in range(8)]}
def calibrate(m,doc,target):
    q=model(doc,target);cert=m['joint'].identify(q)
    if cert['status']!='bounded'or not m['joint'].verify(q,cert):raise ValueError('target not independently identified')
    xyz=tuple(map(Q,doc['coordinates']));er=tuple(map(Q,doc['coordinate_bounds']))
    if len(xyz)!=3 or len(er)!=3 or min(er)<0 or any(x-e<r5.DOM[0]or x+e>r5.DOM[1]for x,e in zip(xyz,er)):raise ValueError('invalid coordinate box')
    lo,hi=map(Q,cert['interval'])
    # Independent direct interval reduction for the declared model.
    def slab(name):return m['mag'].slab([r2.convert(v,doc['dimension'])for v in doc['channels'][name]])
    aa,bb=slab('s1'if target==0 else 's3'if target==1 else 's4'),slab('s0'if target==0 else's2')
    expected=(aa[0]-bb[1],aa[1]-bb[0])
    if target==2:
        rr=slab('bridge_CB');bound=Q(doc['transfer_bound']);expected=(expected[0]-rr[1]-bound,expected[1]-rr[0]+bound)
    if expected!=(lo,hi):raise AssertionError('direct interval oracle disagrees')
    return {'xyz':xyz,'er':er,'x':xyz[0],'xe':er[0],'xy':xyz[:2],'lo':lo,'hi':hi,'y':(lo+hi)/2,'raw':(lo+hi)/2,'certificate':cert}

def span_rank(m,f,g,rows):
    iv=m['interval'];best=None
    for i,j in combinations(range(len(rows)),2):
        a,b=rows[i],rows[j]
        p,q=r5.range_value(m,f,a['xyz'],a['er']),r5.range_value(m,g,a['xyz'],a['er'])
        r,s=r5.range_value(m,f,b['xyz'],b['er']),r5.range_value(m,g,b['xyz'],b['er'])
        out=iv.sub(iv.mul(iv.interval(*p),iv.interval(*s)),iv.mul(iv.interval(*q),iv.interval(*r)))
        lo,hi=map(lambda z:Q(z,iv.S),out)
        if lo<=0<=hi:continue
        quality=min(abs(lo),abs(hi))
        if best is None or quality>best[0]:best=(quality,i,j,lo,hi)
    return {'passed':False,'reason':'anchor evaluation minor not interval certified'}if best is None else {'passed':True,'rows':[best[1],best[2]],'determinant_interval':[str(best[3]),str(best[4])],'scope':'conditional exact coefficient identifiability on verified 2D function span'}
def span_propose(m,f,g,rows):
    rank=span_rank(m,f,g,rows)
    stats={'span_rank':rank,'coefficient_labels':81,'training_feasible':0}
    if not rank['passed']:return None,None,stats
    values=[(r5.ev(f[0],r['xyz'])/r5.ev(f[1],r['xyz']),r5.ev(g[0],r['xyz'])/r5.ev(g[1],r['xyz']))for r in rows]
    selected=[]
    for a,b in product(range(-4,5),repeat=2):
        if not all(r['lo']<=a*x+b*y<=r['hi']for r,(x,y)in zip(rows,values)):continue
        cand=combine(m,f,g,a,b)
        valid,_=r5.domain(m,cand)
        if not valid:continue
        ok,_=r5.panel(m,cand,rows)
        if ok:selected.append((cand,(a,b)))
    stats['training_feasible']=len(selected)
    if len(selected)!=1:return None,None,stats
    return selected[0][0],list(selected[0][1]),stats

def verify(m,f,panels,rank=True):
    if f is None:return {'admitted':False,'canonical_form':None,'domain':False,'panels':{}}
    valid,nodes=r5.domain(m,f);out={}
    for k,v in panels.items():
        ok,rs=r5.panel(m,f,v);out[k]={'pass':ok,'rows':rs}
    admitted=bool(rank and valid and all(r['pass']for r in out.values()))
    l=m['evidence'].EvidenceLedger();l.add(m['evidence'].EvidenceTier.EMPIRICAL if admitted else m['evidence'].EvidenceTier.UNRESOLVED,'bounded synthetic coupled-output evidence only')
    return {'admitted':admitted,'canonical_form':[r5.encode(p)for p in f],'domain':valid,'domain_nodes':nodes,'panels':out,'evidence_tier':l.for_clearance().tier.value}

def fixture(laws,seed,nonspan=False):
    rng=random.Random(seed);out=[]
    for i,(name,l1,l2,weights)in enumerate(laws):
        l1=tuple(qpoly(p)for p in l1);l2=tuple(qpoly(p)for p in l2);dim='mass'if i%2 else'length'
        for regime in ('exact','noisy'):
            anchors={k:[measurement(l1,l2,weights,p,regime,random.Random(rng.getrandbits(64)),dim)for p in points]for k,points in r5.SPLITS.items()}
            targets={k:[measurement(l1,l2,weights,p,regime,random.Random(rng.getrandbits(64)),dim,target=True,nonspan=nonspan)
                        for p in (TARGET_POINTS if k=='training'else points)]for k,points in r5.SPLITS.items()}
            out.append((name,regime,l1,l2,weights,{'anchors':anchors,'target':targets},dim))
    return out
def blind_laws():
    rng=random.Random(SEED+971);terms=[e for e in product(range(3),repeat=3)if sum(e)<=2];out=[]
    for i in range(3):
        pair=[]
        for j in range(2):
            active=sorted(set(rng.sample(terms,5)+[(1,0,1),(0,1,0)]))
            n={e:rng.choice((-3,-2,-1,1,2,3))for e in active}
            d={Z:rng.randint(1,3),(1,0,0):rng.randint(0,2),(0,1,0):rng.randint(0,2),(0,0,1):rng.randint(0,2)}
            pair.append((n,{e:v for e,v in d.items()if v}))
        out.append(('blind_'+str(i),pair[0],pair[1],(rng.choice((-3,-2,1,2,3)),rng.choice((-3,-1,2,3)))))
    return out

def semantic_handoff(repos,sources,f,g,cand,weights,dimension):
    src=next(s for s in sources if s['repository']=='psalmprax/axiom-gtc')
    sci=sx._repo(repos,'non-neural-program-search');ss=sx._source(sci,'non-neural-program-search','src/scientia_x/verification.py');checker=sx._scientia(sci)
    unit=(1,0,0,0,0,0,0)if dimension=='length'else(0,1,0,0,0,0,0)
    names=('x','y','z');roles=[(x,x)for x in names]
    def expr(f,unit=unit):return tr.expression(*[r5.encode(p)for p in f],names,unit)
    comp=sx._const(0,unit)
    for w,u in zip(weights,(f,g)):
        if w:comp=sx._bin('add',comp,sx._bin('mul',sx._const(w),expr(u)))
    left=sx._poly_problem(roles,comp,ss,output_unit=unit)
    right=sx._poly_problem(roles,expr(cand),src,output_unit=unit)
    lc,rc=sem.certify(left),sem.certify(right)
    independent=sem.verify_certificate(left,lc,scientia_checker=checker)and sem.verify_certificate(right,rc,scientia_checker=checker)
    decision=sem.compare(left,right)
    wrong=sx._poly_problem(roles,expr(cand,(0,1,0,0,0,0,0)if dimension=='length'else(1,0,0,0,0,0,0)),src,
                           output_unit=(0,1,0,0,0,0,0)if dimension=='length'else(1,0,0,0,0,0,0))
    wrong_res=sem.compare(right,wrong)
    # Adding a new removable hole inside the physical domain cannot be silently erased.
    hole=copy.deepcopy(right);p=sx._bin('sub',sx._var('x'),sx._const(1));hole['inputs']['expression']=sx._bin('mul',hole['inputs']['expression'],sx._bin('div',p,p))
    hole_res=sem.compare(right,hole)
    return {'passed':independent and decision['status']=='EXACT_EQUIVALENT'and wrong_res['status']=='NOT_EQUIVALENT_IN_CONTRACT'and hole_res['status']=='NOT_EQUIVALENT_IN_CONTRACT',
            'independent_certificates':independent,'equivalence':decision,'wrong_units':wrong_res,'new_hole':hole_res,
            'anchor_expression':left,'canonical_expression':right,'anchor_certificate':lc,'canonical_certificate':rc,
            'source':ss,'scope':'exact algebra/domain only; semantic proof cannot promote failed measurement evidence'}

def link_measurement(row,sources,kind,anchor_ids=None):
    """Bind measurement, rational candidate, calibration proof, and anchor ancestry."""
    from . import contract as c
    p={a['path']:a for a in sources};producer=p[r2.MODULES['implicit'][1]];verifier=p[r2.MODULES['interval'][1]]
    gtc=p[r2.MODULES['gtc'][1]];joint=p['metrology/joint_interval.py'];evr=p[r2.MODULES['evidence'][1]];imv=p[r2.MODULES['implicit_verify'][1]]
    dim=[1,0,0,0,0,0,0]if row['dimension']=='length'else[0,1,0,0,0,0,0]
    scalar=lambda v:c.rational(Q(v).numerator,Q(v).denominator)
    target=kind=='target'
    if target:
        doc=row['fixture']['target'];evidence=row['r6'];stats=row['span_stats'];cal=row['calibration_certificates']['target']
    else:
        doc=row['fixture']['anchors'];evidence=row['anchor_results'][kind];stats=row['anchor_stats'][kind];cal=row['calibration_certificates']['anchors'][kind]
    if evidence['canonical_form'] is None:return None
    problem=c.make_problem(domain='physical',inputs={'normalized_output_unit':'mm'if row['dimension']=='length'else'g',
        'frozen_measurements':doc,'measurement_sha256':r2.digest(doc),'coordinate_domain':[[scalar(r5.DOM[0]),scalar(r5.DOM[1])]]*3,
        'target_channel':str(kind)},objective='Recover synthetic bounded correlated-channel contrast law',
        assumptions=['Synthetic data only, no physical experiment','Declared shared specimen biases and bounded reference bridge',
            'Bounded candidate prior; no holdout fitting','Inputs dimensionless; contrast output units declared'],
        units={'x':[0]*7,'y':[0]*7,'z':[0]*7,'contrast':dim},constraints=['Exact calibrated interval containment','Full-domain nonvanishing denominators'],
        provenance=[producer,verifier,gtc,joint,evr,imv])
    payload={'canonical_numerator_denominator_exclusion':[[[e,scalar(a)]for e,a in q]for q in evidence['canonical_form']],
             'training_stats':stats}
    if target:
        payload['anchor_receipt_ids']=anchor_ids;payload['span_coefficients']=row['inferred_weights']
    cand=c.make_candidate(problem,producer=producer,result=payload,provenance=[producer,gtc,joint])
    rank=stats['span_rank']if target else stats['rank_certificate']
    checks=[{'name':'robust_span_or_design_rank','passed':rank['passed'],'evidence':rank},
            {'name':'joint_calibration_witnesses','passed':True,'evidence':{'certificate_hash':r2.digest(cal),'count':sum(map(len,cal.values()))}},
            {'name':'domain_coverage','passed':evidence['domain'],'evidence':{'nodes':evidence['domain_nodes']}},
            *[{'name':k+'_containment','passed':v['pass'],'evidence':{'rows':len(v['rows']),'hash':r2.digest(v)}}for k,v in evidence['panels'].items()],
            {'name':'synthetic_evidence_gate','passed':evidence['admitted'],'evidence':{'actual_physical_status':'UNRESOLVED'}}]
    receipt=c.make_receipt(problem,cand,verifier=verifier,status='pass'if evidence['admitted']else'fail',checks=checks,provenance=[verifier,evr,joint,imv]);c.validate_receipt(receipt,problem,cand)
    return {'problem':problem,'candidate':cand,'receipt':receipt}

def run_panel(m,repos,sources,frozen):
    hashes=[r2.digest(b)for _,_,_,_,_,b,_ in frozen];rows=[]
    for (name,regime,l1,l2,truth_weights,b,dim),hh in zip(frozen,hashes):
        ap=[{k:[calibrate(m,d,i)for d in v]for k,v in b['anchors'].items()}for i in range(2)]
        tp={k:[calibrate(m,d,2)for d in v]for k,v in b['target'].items()}
        anchors=[r5.propose(m,p['training'])for p in ap]
        fa,fb=anchors[0][0],anchors[1][0]
        anchor_evidence=[verify(m,f,p,stats['rank_certificate']['passed'])for (f,stats),p in zip(anchors,ap)]
        if fa is None or fb is None or not all(a['admitted']for a in anchor_evidence):
            cand,weights,stats=None,None,{'span_rank':{'passed':False},'coefficient_labels':0,'training_feasible':0}
        else:cand,weights,stats=span_propose(m,fa,fb,tp['training'])
        baseline,bstats=r5.propose(m,tp['training'])
        old=verify(m,baseline,tp,bstats['rank_certificate']['passed'])
        result=verify(m,cand,tp,stats['span_rank']['passed']and all(a['admitted']for a in anchor_evidence))
        exact=False;semres=None
        if cand is not None:
            exact=sp.Poly(r5.sx(cand[0])*r5.sx(l1[1])*r5.sx(l2[1])-r5.sx(cand[1])*(truth_weights[0]*r5.sx(l1[0])*r5.sx(l2[1])+truth_weights[1]*r5.sx(l2[0])*r5.sx(l1[1])),*r5.XYZ).is_zero
            semres=semantic_handoff(repos,sources,fa,fb,cand,weights,dim)
        calibration={'anchors':[{k:[r['certificate']for r in v]for k,v in p.items()}for p in ap],
                     'target':{k:[r['certificate']for r in v]for k,v in tp.items()}}
        row={'name':name,'regime':regime,'dimension':dim,'fixture':b,'fixture_sha256':hh,'anchor_results':anchor_evidence,'anchor_stats':[a[1]for a in anchors],
             'r5_sparse':old,'r5_sparse_stats':bstats,'r6':result,'span_stats':stats,'truth_weights_after_proposal':list(truth_weights),
             'inferred_weights':weights,'exact_law_match':bool(exact),'semantic_handoff':semres,'calibration_certificates':calibration}
        row['anchor_links']=[link_measurement(row,sources,i)for i in range(2)]
        anchor_ids=[content_id(a['receipt'])for a in row['anchor_links']if a is not None]
        if result['canonical_form'] is not None:
            row['target_link']=link_measurement(row,sources,'target',anchor_ids)
            row['semantic_handoff']['measurement_receipt_id']=content_id(row['target_link']['receipt'])
            row['semantic_handoff']['parent_anchor_receipt_ids']=anchor_ids
            row['semantic_handoff']['measurement_admitted']=result['admitted']
        assert hh==r2.digest(b)
        rows.append(row)
    totals={'cases':len(rows),'r5_sparse_admitted':sum(r['r5_sparse']['admitted']for r in rows),
            'r6_admitted':sum(r['r6']['admitted']for r in rows),'r6_exact_admitted':sum(r['r6']['admitted']and r['exact_law_match']for r in rows),
            'wrong_admitted':sum(r['r6']['admitted']and not r['exact_law_match']for r in rows),
            'exact_weight_recovery':sum(r['inferred_weights']==r['truth_weights_after_proposal']for r in rows),
            'semantic_verified':sum(bool(r['semantic_handoff']and r['semantic_handoff']['passed'])for r in rows)}
    return {'fixture_commitment':r2.digest(hashes),'totals':totals,'rows':rows}

def controls(m,repos,sources):
    rng=random.Random(SEED+5);l1=({(1,0,0):Q(1)},dict(ONE));l2=({(0,1,0):Q(1)},dict(ONE))
    f=r5.canonical(m,*l1);g=r5.canonical(m,*l2);res=[]
    # Remove cross-bias bridge: target structurally unidentifiable, anchor contrast feasible.
    doc=measurement(l1,l2,(2,3),(Q(1),)*3,'noisy',rng,'length',target=True);missing=copy.deepcopy(doc);missing['channels'].pop('bridge_CB')
    a=model(missing,2);b=model(missing,0);ac=m['joint'].identify(a);bc=m['joint'].identify(b)
    res.append({'control':'missing_bridge_target_absence','passed':ac['status']=='not_identified'and m['joint'].verify(a,ac)and bc['status']=='bounded'and m['joint'].verify(b,bc),'target_certificate':ac,'anchor_certificate':bc})
    # Contradictory bridge readings with same declared nuisance produce Farkas proof.
    q=copy.deepcopy(doc);v=q['channels']['bridge_CB'][0].copy();v['estimate']=str(Q(v['estimate'])+100/r2.UNIT[v['unit']][1]);q['channels']['bridge_CB'].append(v)
    a=model(q,2);ac=m['joint'].identify(a);res.append({'control':'inconsistent_bridge','passed':ac['status']=='inconsistent'and m['joint'].verify(a,ac)})
    # Same anchor evaluations on diagonal => no robust coefficient minor.
    rows=[{'xyz':(Q(i,4),Q(i,4),Q(1)),'er':(Q(1,2**19),)*3,'lo':Q(i),'hi':Q(i)+1}for i in (2,3,4,5)]
    cand,_,stats=span_propose(m,f,g,rows);res.append({'control':'rank_deficient_anchor_span','passed':cand is None and not stats['span_rank']['passed']})
    # Out-of-span target matches only a training-plane nuisance: train z=1,
    # heldout z=2 reveals missing term x*y*(z-1). Semantic identity of the
    # inferred rational formula does not fix a failed measurement.
    weights=(2,3);base=combine(m,f,g,*weights);train=[];hold=[]
    for i,j in ((1,2),(2,1),(1,1),(2,2)):
        for z,arr in ((Q(1),train),(Q(2),hold)):
            p=(Q(i),Q(j),z)
            doc=measurement(l1,l2,weights,p,'noisy',rng,'length',target=True,nonspan=True)
            arr.append(calibrate(m,doc,2))
    cand,w,stats=span_propose(m,f,g,train)
    ev=verify(m,cand,{'training':train,'heldout':hold})
    semres=semantic_handoff(repos,sources,f,g,cand,w,'length')if cand is not None else None
    res.append({'control':'off_span_plane_alias_semantic_cannot_promote','passed':cand is not None and ev['panels']['training']['pass']and not ev['admitted']and bool(semres and semres['passed']),
                'semantic_equivalence_proved':bool(semres and semres['passed']),'measurement_admitted':ev['admitted'],'training_fit':bool(cand)})
    # Wrong signed target bounds and dropped pole must remain blocked.
    pole=({Z:Q(1)},{(1,0,0):Q(1),Z:Q(-1)})
    f0=r5.canonical(m,*pole);f1=r5.canonical(m,{Z:Q(1)},{Z:Q(1)})
    c=combine(m,f0,f1,1,1);valid,_=r5.domain(m,c)
    res.append({'control':'inherited_pole_not_erased','passed':not valid})
    return res

def run_study(repos):
    m,sources=r5.load(repos)
    out=(Path(repos.get('study_output','stem-r6-output'))/'stem_r6').resolve()
    if out.is_relative_to(Path(__file__).resolve().parent):raise ValueError('protected output path')
    out.mkdir(parents=True,exist_ok=True)
    sci=sx._repo(repos,'non-neural-program-search');sources.append(sx._source(sci,'non-neural-program-search','src/scientia_x/verification.py'))
    locked=fixture(blind_laws(),SEED+117);lock=r2.digest([r2.digest(b)for _,_,_,_,_,b,_ in locked])
    dev=run_panel(m,repos,sources,fixture(DEV,SEED));hold=run_panel(m,repos,sources,locked)
    if hold['fixture_commitment']!=lock:raise AssertionError('holdout fixture drift')
    neg=controls(m,repos,sources)
    passed=all(r['passed']for r in neg)and all(p['totals']['wrong_admitted']==0 and p['totals']['r6_exact_admitted']>p['totals']['r5_sparse_admitted']and p['totals']['semantic_verified']==p['totals']['r6_admitted']for p in (dev,hold))
    full={'study':'AXIOM-NEXUS-R6-STEM','seed':SEED,'sources':sources,'scope':'synthetic correlated multichannel contrast and bounded coupled-output rational span, four target training points; exact semantic handoff independent of empirical evidence',
          'holdout_lock':lock,'development':dev,'independent_holdout':hold,'controls':neg,'passed':passed}
    data=(json.dumps(full,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode();(out/'study.json').write_bytes(data)
    compact={k:v for k,v in full.items()if k not in ('development','independent_holdout')}
    for k in ('development','independent_holdout'):
        compact[k]={q:v for q,v in full[k].items()if q!='rows'}
        compact[k]['rows']=[{'name':r['name'],'regime':r['regime'],'span_stats':r['span_stats'],'inferred_weights':r['inferred_weights'],
              'truth_weights':r['truth_weights_after_proposal'],'r5_admitted':r['r5_sparse']['admitted'],'r6_admitted':r['r6']['admitted'],
              'exact_law_match':r['exact_law_match'],'semantic_verified':bool(r['semantic_handoff']and r['semantic_handoff']['passed'])}for r in full[k]['rows']]
    compact['artifact_sha256']=hashlib.sha256(data).hexdigest();compact['artifact']='stem_r6/study.json'
    return compact
def verify_study_result(result,repos):
    """Pure exact calibration, range, span and semantic ancestry replay. No fitting/LP."""
    m,_=r5.load(repos);base=Path(repos.get('study_output','stem-r6-output'))
    data=(base/'stem_r6'/'study.json').read_bytes()
    if hashlib.sha256(data).hexdigest()!=result['artifact_sha256']:raise ValueError('artifact hash mismatch')
    full=json.loads(data);sci=sx._repo(repos,'non-neural-program-search');checker=sx._scientia(sci)
    counts={'calibration_witnesses':0,'anchor_receipts':0,'target_receipts':0,'range_rows':0,'semantic_certificates':0,'span_certificates':0}
    def replay(doc,cert,target):
        if cert['status']!='bounded'or not m['joint'].verify(model(doc,target),cert):raise ValueError('calibration certificate rejected')
        lo,hi=map(Q,cert['interval']);counts['calibration_witnesses']+=1
        return {'xyz':tuple(map(Q,doc['coordinates'])),'er':tuple(map(Q,doc['coordinate_bounds'])),'lo':lo,'hi':hi}
    def decode(p):return tuple({tuple(e):Q(c)for e,c in poly}for poly in p)
    def ranges(f,panels,old):
        valid,nodes=r5.domain(m,f)
        if valid!=old['domain']or nodes!=old['domain_nodes']:raise ValueError('domain replay mismatch')
        for k,r in panels.items():
            ok,entries=r5.panel(m,f,r)
            if {'pass':ok,'rows':entries}!=old['panels'][k]:raise ValueError('range replay mismatch')
            counts['range_rows']+=len(entries)
        return bool(valid and all(v['pass']for v in old['panels'].values()))
    def bound_form(link,old):
        from .contract import rational
        f=[[[e,rational(Q(v).numerator,Q(v).denominator)]for e,v in p]for p in old['canonical_form']]
        if f!=link['candidate']['result']['canonical_numerator_denominator_exclusion']:raise ValueError('detached measured form')
        if (link['receipt']['status']=='pass')!=old['admitted']:raise ValueError('detached measurement admission')
    for panel_key in ('development','independent_holdout'):
        a=full[panel_key]
        if a['fixture_commitment']!=r2.digest([r['fixture_sha256']for r in a['rows']])or a['totals']!=result[panel_key]['totals']:raise ValueError('panel commitment mismatch')
        for row in a['rows']:
            if row['fixture_sha256']!=r2.digest(row['fixture']):raise ValueError('detached fixture')
            anchor_form=[];anchor_ids=[]
            for i in range(2):
                ap={}
                for k,docs in row['fixture']['anchors'].items():
                    certs=row['calibration_certificates']['anchors'][i][k]
                    if len(docs)!=len(certs):raise ValueError('certificate count mismatch')
                    ap[k]=[replay(d,c,i)for d,c in zip(docs,certs)]
                old=row['anchor_results'][i]
                if old['canonical_form'] is None:continue
                l=row['anchor_links'][i]
                validate_receipt(l['receipt'],l['problem'],l['candidate']);bound_form(l,old);counts['anchor_receipts']+=1
                anchor_ids.append(content_id(l['receipt']));f=decode(old['canonical_form']);anchor_form.append(f)
                if r5.rank_cert(m,ap['training'])!=row['anchor_stats'][i]['rank_certificate']:raise ValueError('anchor design proof mismatch')
                if (ranges(f,ap,old)and row['anchor_stats'][i]['rank_certificate']['passed'])!=old['admitted']:raise ValueError('anchor admission replay mismatch')
            tp={}
            for k,docs in row['fixture']['target'].items():
                certs=row['calibration_certificates']['target'][k]
                if len(docs)!=len(certs):raise ValueError('certificate count mismatch')
                tp[k]=[replay(d,c,2)for d,c in zip(docs,certs)]
            old=row['r6']
            if old['canonical_form'] is None:continue
            if len(anchor_form)!=2:raise ValueError('missing anchor forms')
            f=decode(old['canonical_form']);l=row['target_link'];validate_receipt(l['receipt'],l['problem'],l['candidate']);bound_form(l,old);counts['target_receipts']+=1
            if l['candidate']['result']['anchor_receipt_ids']!=anchor_ids:raise ValueError('anchor receipt ancestry mismatch')
            if span_rank(m,*anchor_form,tp['training'])!=row['span_stats']['span_rank']:raise ValueError('span proof mismatch')
            if combine(m,*anchor_form,*row['inferred_weights'])!=f:raise ValueError('detached combined form')
            counts['span_certificates']+=1
            if (ranges(f,tp,old)and row['span_stats']['span_rank']['passed']and all(a['admitted']for a in row['anchor_results']))!=old['admitted']:raise ValueError('target admission replay mismatch')
            h=row['semantic_handoff']
            if h['measurement_receipt_id']!=content_id(l['receipt'])or h['parent_anchor_receipt_ids']!=anchor_ids or h['measurement_admitted']!=old['admitted']:raise ValueError('semantic/measurement ancestry mismatch')
            if not sem.verify_certificate(h['anchor_expression'],h['anchor_certificate'],scientia_checker=checker)or not sem.verify_certificate(h['canonical_expression'],h['canonical_certificate'],scientia_checker=checker):raise ValueError('semantic proof replay rejected')
            # Reconstruct the exact expressions from the admitted measured forms,
            # not only the receipt IDs; a detached but individually valid proof refuses.
            fresh=semantic_handoff(repos,full['sources'],*anchor_form,f,row['inferred_weights'],row['dimension'])
            if not fresh['passed']or fresh['anchor_expression']!=h['anchor_expression']or fresh['canonical_expression']!=h['canonical_expression']:raise ValueError('semantic expression detached from measured form')
            counts['semantic_certificates']+=2
    if full['holdout_lock']!=full['independent_holdout']['fixture_commitment']:raise ValueError('holdout lock mismatch')
    if not all(r['passed']for r in full['controls']):raise ValueError('adverse controls refused')
    return {'passed':True,**counts,'scope':'pure exact certificate, ancestry, range and semantic replay; no fitting or LP'}

if __name__=='__main__':
    repos={p:str(Path(sys.argv[1])/p)for p in r2.PINS};repos['study_output']=sys.argv[2]if len(sys.argv)>2 else'stem-r6-output'
    r=run_study(repos);print(json.dumps(r,sort_keys=True,separators=(',',':')));sys.exit(0 if r['passed']else 1)
