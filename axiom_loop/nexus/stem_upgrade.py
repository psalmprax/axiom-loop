"""NEXUS R2 STEM: calibrated bounded synthetic law discovery across four repositories.

Training measurements only propose. Exact canonical law and directed interval
verification are separate; frozen holdout and replication do not change candidates.
No physical experiment or universal-law claim is made.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from types import ModuleType
import hashlib, json, random, subprocess, sys
from itertools import product
from math import gcd, comb

PINS={
 'non-neural-program-search':'e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7',
 'axiom-gtc':'eed94a2069f0011530ac3030bf68c30ec777ab29',
 'science':'c21bfb37d480104425bac447fd7571a894779f3b',
 'mag-grav':'5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc'}
MODULES={
 'implicit':('non-neural-program-search','src/scientia_x/implicit_geometry.py'),
 'noisy':('non-neural-program-search','src/scientia_x/implicit_noisy_geometry.py'),
 'implicit_verify':('non-neural-program-search','src/scientia_x/implicit_geometry_verify.py'),
 'regression':('non-neural-program-search','src/scientia_x/axiom_regression.py'),
 'gtc':('axiom-gtc','src/axiom_gtc/r40_rational_proof.py'),
 'mag':('mag-grav','metrology/reference_transfer.py'),
 'interval':('science','apedp_dyn/interval_ode/interval_math.py'),
 'evidence':('science','apedp/evidence.py')}
ROOT=Path(__file__).parent.parent
SEED=202612311027

@dataclass(frozen=True)
class Law:
    name:str
    num:tuple[int,...]
    den:tuple[int,...]
    dimension:str

LAWS=(Law('affine',(1,2),(1,),'length'),Law('quadratic',(1,-1,2),(1,),'length'),
      Law('cubic',(1,2,0,1),(1,),'length'),Law('inverse',(2,),(1,1),'mass'),
      Law('saturation',(0,3),(2,1),'mass'),Law('quadratic_ratio',(2,1,1),(1,2),'length'),
      Law('inverse_quadratic',(3,),(2,0,1),'mass'),Law('linear_ratio',(2,-1),(3,1),'mass'))
POLE=Law('interior_pole',(1,),(-2,1),'length')
UNIT={'mm':('length',Q(1)),'cm':('length',Q(10)),'um':('length',Q(1,1000)),
      'g':('mass',Q(1)),'kg':('mass',Q(1000)),'mg':('mass',Q(1,1000))}


def load(repos):
    modules={}; sources=[]
    pkg=ModuleType('_nexus_stem_scientia');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
    for name,(slug,rel) in MODULES.items():
        root=Path(repos.get(slug,ROOT/'repositories'/slug));pin=PINS[slug]
        if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=pin:raise ValueError('repository pin drift '+slug)
        path=root/rel;data=path.read_bytes()
        if subprocess.check_output(['git','-C',str(root),'show',pin+':'+rel])!=data:raise ValueError('source alteration '+rel)
        module_name=('_nexus_stem_scientia.'+path.stem if slug=='non-neural-program-search' else '_nexus_stem_'+name)
        spec=spec_from_file_location(module_name,path)
        if spec is None or spec.loader is None:raise RuntimeError('source loading failure')
        m=module_from_spec(spec);sys.modules[module_name]=m;spec.loader.exec_module(m);modules[name]=m
        sources.append({'repository':'psalmprax/'+slug,'revision':pin,'path':rel,'sha256':hashlib.sha256(data).hexdigest()})
    return modules,sources

def poly_value(poly,x):return sum(Q(a)*x**i for i,a in enumerate(poly))
def exact_y(law,x):return poly_value(law.num,x)/poly_value(law.den,x)
def trees(poly):
    node=('c',str(poly[-1]))
    for a in reversed(poly[:-1]):node=('p',('m',node,('x',)),('c',str(a)))
    return node

def relation_tree(terms):
    a={};b={}
    for ex,c in terms:
        i,j=ex
        if j>1:return None
        (a if j==0 else b)[i]=Q(c)
    if not b:return None
    n=tuple(-a.get(i,Q(0)) for i in range(max(a,default=0)+1))
    d=tuple(b.get(i,Q(0)) for i in range(max(b)+1))
    return ('d',trees(n),trees(d))

def encode_reading(y,e,unit):return {'estimate':str(y/UNIT[unit][1]),'hard_error_bound':str(e/UNIT[unit][1]),'unit':unit}
def convert(reading,dimension):
    dim,scale=UNIT[reading['unit']]
    if dim!=dimension:raise ValueError('incompatible declared units')
    y,e=Q(reading['estimate'])*scale,Q(reading['hard_error_bound'])*scale
    if e<0:raise ValueError('negative hard bound')
    return {'estimate':str(y),'hard_error_bound':str(e)}

def measure(law,x,rng,*,regime='noisy',bad=None):
    # Simulated independent repeated observations, unknown bias per point.
    # Proposal sees only these values; oracle truth is used solely for scoring.
    y=exact_y(law,x);bias=Q(rng.randint(-48,48),8)
    us=[k for k,v in UNIT.items() if v[0]==law.dimension]
    u=rng.choice(us);v=rng.choice(us)
    e=Q(1,256);tr=Q(1,1024)
    # Actual noisy centers are not the latent truth (independent bounded errors).
    perturb=Q(rng.choice((-1,1)),1024) if regime=='noisy' else Q(0)
    refpert=Q(rng.choice((-1,1)),2048) if regime=='noisy' else Q(0)
    dx=Q(rng.choice((-1,1)),16384) if regime=='noisy' else Q(0)
    raw=encode_reading(y+bias+perturb,e,u)
    ref=encode_reading(bias+refpert,e,v)
    doc={'x':str(x+dx),'x_bound':str(Q(1,8192)),'specimen':[raw],'reference':[ref],'shared_transfer_bound':str(tr),'base_unit':us[0],'dimension':law.dimension}
    if bad=='missing_reference':doc['reference']=[]
    if bad=='wrong_units':doc['reference'][0]['unit']='g' if law.dimension=='length' else 'mm'
    if bad=='negative_error':doc['specimen'][0]['hard_error_bound']='-1'
    if bad=='contradictory_reference':doc['reference'].append(encode_reading(bias+100,e,v))
    return doc

def calibrate(mag,rows):
    output=[]
    for row in rows:
        doc={k:[convert(r,row['dimension']) for r in row[k]] for k in ('specimen','reference')}
        doc['shared_transfer_bound']=row['shared_transfer_bound']
        ans=mag.solve(doc)
        if ans['decision']!='bounded_under_declared_assumptions':raise ValueError(ans['decision'])
        if not all(mag.verify_witness(doc,w) for w in ans['endpoint_witnesses']):raise AssertionError('MAG witness mismatch')
        lo,hi=map(Q,ans['effect_interval']);x=Q(row['x']);xe=Q(row['x_bound'])
        if xe<0:raise ValueError('negative input bound')
        output.append({'x':x,'xe':xe,'y':(lo+hi)/2,'lo':lo,'hi':hi,'raw':Q(doc['specimen'][0]['estimate']),'witnesses':ans['endpoint_witnesses']})
    return output

def candidate(mod,rows,*,mode='noisy',raw=False):
    data=[[r['x'],r['raw'] if raw else r['y']] for r in rows]
    if mode=='exact':
        proof=mod['implicit'].discover(data,degree=3,max_scope=2)
        terms=proof['generators']
        stats={'engine':'SCIENTIA implicit exact','generator_count':len(terms),'training_binding':proof['observations_sha256'],'chart_count':proof['resources']['charts']}
    else:
        # Proposal prior, not conversion of hard error to a Gaussian confidence level.
        # Known synthetic perturbations have independent signed two-point draws;
        # this fixed scale is a disclosed proposer tuning constant, not proof.
        proof=mod['noisy'].discover_noisy([[float(x),float(y)] for x,y in data],sigma=[1/16384,1/512],degree=3,max_scope=2,mode='lattice',max_coefficient=16)
        terms=[rec['terms'] for rec in proof['proposals'] if rec['scope']==[0,1]]
        stats={'engine':'SCIENTIA noisy implicit lattice','generator_count':len(terms),'training_binding':proof['training_binding'],'chart_count':proof['chart_fits']}
    candidates=[]
    for term in terms:
        e=relation_tree(term)
        if e is None:continue
        form=mod['gtc'].rational_form(e)
        if form[2]==mod['gtc'].Z:continue
        if form not in [f for f,_ in candidates]:candidates.append((form,e))
    if len(candidates)!=1:return None,stats,proof
    return candidates[0],stats,proof

def horner(iv,poly,x):
    v=iv.interval(0)
    for a in reversed(poly):v=iv.add(iv.mul(v,x),iv.interval(a))
    return v

def interval_value(iv,form,x,xe):
    xi=iv.interval(x-xe,x+xe);n,d,h=form
    # Preserve GTC domain ledger, including any canceled pole.
    hz=horner(iv,h,xi)
    if hz[0]<=0<=hz[1]:raise ArithmeticError('domain not certified over input interval')
    r=iv.mul(horner(iv,n,xi),iv.inv(horner(iv,d,xi)))
    return Q(r[0],iv.S),Q(r[1],iv.S)

def domain_check(iv,form,lo=Q(1,4),hi=Q(9,2),parts=256):
    # Partition fixed declared domain; any undecidable cell is refused.
    for i in range(parts):
        a=lo+(hi-lo)*i/parts;b=lo+(hi-lo)*(i+1)/parts
        try:interval_value(iv,form,(a+b)/2,(b-a)/2)
        except ArithmeticError:return False
    return True

def symbolic_oracle(form,law):
    # Independent SymPy cross multiplication; no GTC canonicalization used.
    import sympy as sp
    x=sp.Symbol('x')
    def poly(a):return sum(sp.Rational(v.numerator,v.denominator)*x**i for i,v in enumerate(map(Q,a)))
    n,d,h=form
    return sp.Poly(poly(n)*poly(law.den)-poly(d)*poly(law.num),x).is_zero

def evaluate_holdout(iv,form,rows):
    out=[];good=True
    for r in rows:
        try:lo,hi=interval_value(iv,form,r['x'],r['xe'])
        except ArithmeticError:return False,out
        # All values permitted by uncertain input under candidate must lie within
        # the calibrated hard-bound output interval, not mere interval overlap.
        ok=r['lo']<=lo<=hi<=r['hi'];good &= ok
        out.append({'x':str(r['x']),'x_hard_bound':str(r['xe']),'measurement_interval':[str(r['lo']),str(r['hi'])],'predicted_interval':[str(lo),str(hi)],'contained':bool(ok)})
    return good,out

def denominator_portfolio(m,rows,*,raw=False):
    """Fixed bounded rational-law prior. Actual SCIENTIA QR proposes numerator;
    exact lattice lift + GTC form + APEDP training interval gate selects before
    any holdout access. No guarantee outside the declared coefficient menu.
    """
    found={};tested=0;feasible=0
    for degree in range(3):
        for den in product(range(-3,4),repeat=degree+1):
            if den[-1]<=0 or gcd(*den)!=1:continue
            # Denominator nonzero at all training centers, no hidden label.
            if any(not poly_value(den,r['x']) for r in rows):continue
            tested+=1
            data=[(float(r['x']),float((r['raw'] if raw else r['y'])*poly_value(den,r['x']))) for r in rows]
            for numdeg in range(4):
                fit=m['regression'].fit(data,degree=numdeg)
                # Back-transform scaled polynomial coefficients then lift to small integers.
                arr=[sum(fit.coefficients[j]*comb(j,i)*(-fit.center)**(j-i)/fit.scale**j for j in range(i,numdeg+1)) for i in range(numdeg+1)]
                num=[round(x) for x in arr]
                if any(abs(x)>16 for x in num):continue
                while len(num)>1 and num[-1]==0:num.pop()
                t=('d',trees(tuple(num)),trees(den));f=m['gtc'].rational_form(t)
                if f[2]==m['gtc'].Z:continue
                # Baseline uses raw instrument values and same hard-bound width, not
                # corrected training labels; no reference leaks into baseline selection.
                train=[dict(r,lo=r['raw']-(r['hi']-r['lo'])/2,hi=r['raw']+(r['hi']-r['lo'])/2) for r in rows] if raw else rows
                if not all(r['lo']<=poly_value(f[0],r['x'])/poly_value(f[1],r['x'])<=r['hi'] for r in train):continue
                ok,_=evaluate_holdout(m['interval'],f,train)
                if not ok or not domain_check(m['interval'],f):continue
                feasible+=1
                # Prefer simplest function plus simplest domain ledger. A canceled
                # extra factor incurs additional exclusion complexity.
                complexity=(sum(len(p)-1 for p in f),sum(bool(v) for p in f for v in p))
                found[f]=(complexity,t)
    stats={'engine':'SCIENTIA scaled Vandermonde QR + denominator lattice','denominators_tested':tested,'training_feasible_forms':feasible,'distinct_training_feasible_forms':len(found),'prior':'primitive integer denominator deg<=2, coefficients [-3,3]; numerator degree<=3, coeff [-16,16]'}
    if not found:return None,stats
    best=min(v[0] for v in found.values());selected=[(f,t) for f,(k,t) in found.items() if k==best]
    stats['minimal_form_count']=len(selected)
    return (selected[0] if len(selected)==1 else None),stats

def encode_form(form):return [[str(v) for v in p] for p in form]
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def link_portfolio(row,sources):
    """Linked contract verifies candidate and frozen panels, not synthetic truth labels."""
    try:
        from axiom_loop.nexus import contract as c
    except ModuleNotFoundError:
        sys.path.insert(0,str(ROOT/'integration'))
        from axiom_loop.nexus import contract as c
    bypath={s['path']:s for s in sources}
    producer=bypath[MODULES['regression'][1]];verifier=bypath[MODULES['interval'][1]]
    mg=bypath[MODULES['mag'][1]];gtc=bypath[MODULES['gtc'][1]];ev=bypath[MODULES['evidence'][1]]
    prov=[producer,verifier,mg,gtc,ev]
    dim=[1,0,0,0,0,0,0] if row['dimension']=='length' else [0,1,0,0,0,0,0]
    def scalar(s):
        q=Q(s);return c.rational(q.numerator,q.denominator)
    problem=c.make_problem(domain='physical',inputs={'normalized_output_unit':'mm' if row['dimension']=='length' else 'g',
        'calibration_and_frozen_panels':row['fixture'],'hashes':row['input_hashes'],'declared_domain':[scalar('1/4'),scalar('9/2')]},
        objective='Recover bounded univariate polynomial or rational candidate from calibrated training observations',
        assumptions=['Synthetic data only, no physical experiment','Additive shared bias per observation; exact declared hard bounds','Fixed small-integer denominator and numerator prior; no holdout fitting','Inputs dimensionless and output unit declared'],
        units={'x':[0]*7,'y':dim},constraints=['Candidate defined over full declared domain','All candidate interval outputs contained in all frozen calibrated measurements'],provenance=prov)
    result=row['portfolio_integrated'];cand=c.make_candidate(problem,producer=producer,result={'canonical_numerator_denominator_exclusion':[[scalar(v) for v in poly] for poly in result['canonical_form']], 'training_stats':row['portfolio_proposal_stats']},provenance=[producer,mg,gtc])
    checks=[{'name':'domain_coverage','passed':result['domain_covered'],'evidence':{'fixed_cells':256}},
            *[{'name':k+'_containment','passed':v['pass'],'evidence':{'rows':len(v['rows']),'contained':sum(x['contained'] for x in v['rows']),'panel_receipt_sha256':digest(v)}} for k,v in result['panels'].items()],
            {'name':'APEDP_synthetic_evidence_gate','passed':result['evidence_tier']=='EMPIRICAL','evidence':{'synthetic_tier':result['evidence_tier'],'actual_physical_status':'UNRESOLVED'}}]
    receipt=c.make_receipt(problem,cand,verifier=verifier,status='pass' if result['admitted'] else 'fail',checks=checks,provenance=[verifier,ev])
    c.validate_receipt(receipt,problem,cand)
    return {'problem':problem,'candidate':cand,'receipt':receipt}

def run_study(repos:dict)->dict:
    m,sources=load(repos);rng=random.Random(SEED);runs=[]
    # Predeclared disjoint train, interpolation holdout, extrapolation and replication.
    train_x=[Q(i,16) for i in range(5,37)]
    interp_x=[Q(2*i+1,32) for i in range(5,21)]
    forward_x=[Q(i,32) for i in range(80,96)]
    replicate_x=[Q(i,32) for i in range(112,128)]
    for law in LAWS:
        for regime in ('exact','noisy'):
            # Independently seeded each split; freeze before proposing and record hashes.
            blocks={k:[measure(law,x,random.Random(rng.getrandbits(64)),regime=regime) for x in xs] for k,xs in [('training',train_x),('interpolation',interp_x),('forward',forward_x),('replication',replicate_x)]}
            assert all(len({row['x'] for row in block})==len(block) for block in blocks.values())
            calibrated={k:calibrate(m['mag'],v) for k,v in blocks.items()}
            c,stats,proof=candidate(m,calibrated['training'],mode=regime)
            b,bstat,_=candidate(m,calibrated['training'],mode=regime,raw=True)
            replay=None
            if regime=='exact':
                vals=lambda k:[[r['x'],r['y']] for r in calibrated[k]]
                replay=m['implicit_verify'].verify(proof,vals('training'),adjudication=vals('interpolation'),forward=vals('forward'),replication=vals('replication'))
            pc,pstats=denominator_portfolio(m,calibrated['training'])
            pb,pbstat=denominator_portfolio(m,calibrated['training'],raw=True)
            row={'exact_chart_independent_replay':replay,'portfolio_proposal_stats':pstats,'portfolio_baseline_stats':pbstat,'law':law.name,'regime':regime,'dimension':law.dimension,'baseline_proposal':b is not None,'baseline_stats':bstat,'proposal':c is not None,'proposal_stats':stats,'input_hashes':{k:digest(v) for k,v in blocks.items()},'fixture':blocks}
            for label,cand in [('baseline',b),('integrated',c),('portfolio_baseline',pb),('portfolio_integrated',pc)]:
                iseq=False;admit=False;domain=False;panels={};cert=None
                if cand is not None:
                    form,tree=cand;iseq=bool(symbolic_oracle(form,law));domain=domain_check(m['interval'],form)
                    assert form==m['gtc'].sympy_form(tree)
                    for k in ('training','interpolation','forward','replication'):
                        ok,entries=evaluate_holdout(m['interval'],form,calibrated[k]);panels[k]={'pass':ok,'rows':entries}
                    admit=domain and all(v['pass'] for v in panels.values())
                    cert=encode_form(form)
                ledger=m['evidence'].EvidenceLedger()
                if admit:ledger.add(m['evidence'].EvidenceTier.EMPIRICAL,'all synthetic calibrated interval panels and exact domain coverage')
                else:ledger.add(m['evidence'].EvidenceTier.UNRESOLVED,'candidate absent or verification gate refused')
                row[label]={'admitted':bool(admit),'synthetic_exact_law_match':iseq,'domain_covered':domain,'canonical_form':cert,'panels':panels,'evidence_tier':ledger.for_clearance().tier.value}
            if row['portfolio_integrated']['canonical_form'] is not None:
                row.update(link_portfolio(row,sources))
            runs.append(row)
    controls=[]
    for name in ('missing_reference','wrong_units','negative_error','contradictory_reference'):
        try:calibrate(m['mag'],[measure(LAWS[0],Q(1),rng,bad=name)]);refused=False;reason='unexpected admission'
        except ValueError as exc:refused=True;reason=str(exc)
        controls.append({'control':name,'refused':refused,'reason':reason})
    # Domain-hole control independent of observed samples; denominator pole not
    # hidden by cancellation. Holdout values can be finite yet interval must refuse.
    t=('d',trees((-2,1)),trees((-2,1)));f=m['gtc'].rational_form(t)
    controls.append({'control':'removable_pole_preserved','refused':not domain_check(m['interval'],f),'canonical_form':encode_form(f)})
    t=('d',trees(POLE.num),trees(POLE.den));f=m['gtc'].rational_form(t)
    controls.append({'control':'interior_pole','refused':not domain_check(m['interval'],f),'canonical_form':encode_form(f)})
    # Deliberately changed held-out output, known calibrated reference remains valid.
    a=measure(LAWS[0],Q(7,2),rng);v=a['specimen'][0];v['estimate']=str(Q(v['estimate'])+Q(10)/UNIT[v['unit']][1]);bad=calibrate(m['mag'],[a]);f=m['gtc'].rational_form(('d',trees(LAWS[0].num),trees(LAWS[0].den)))
    ok,_=evaluate_holdout(m['interval'],f,bad);controls.append({'control':'heldout_outcome_shift','refused':not ok})
    totals={k:{'runs':len(runs),'admitted':sum(r[k]['admitted'] for r in runs),'exact_matches':sum(r[k]['synthetic_exact_law_match'] for r in runs),'verified_exact':sum(r[k]['admitted'] and r[k]['synthetic_exact_law_match'] for r in runs)} for k in ('baseline','integrated','portfolio_baseline','portfolio_integrated')}
    return {'study':'AXIOM-NEXUS-R2-STEM','seed':SEED,'sources':sources,'scope':'univariate synthetic polynomial/rational laws, bounded observations, known simulated units and additive calibration model; empirical validation not physical evidence or unrestricted uniqueness','totals':totals,'runs':runs,'controls':controls,'passed':all(c['refused'] for c in controls) and totals['integrated']['verified_exact']>=10 and totals['portfolio_integrated']['verified_exact']>=totals['integrated']['verified_exact']}

if __name__=='__main__':
    out=run_study({});print(json.dumps(out,sort_keys=True,indent=2));sys.exit(0 if out['passed'] else 1)
