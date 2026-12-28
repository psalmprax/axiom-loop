"""Non-neural evidence-guided controller with replayable checkpoints.

The search budget is a count of candidate attempts; actual verification gate
evaluations and runtime are metered separately. Predictions never admit a
candidate. The reference itself must satisfy its clean contract.
"""
from collections import defaultdict
from pathlib import Path
import math,random,time,json
from ..checkpoint_io import atomic_bytes, checkpoint_lock
from .model import Circuit,digest,objective,resources
from .synthesis import discovery,compile_update,simplify,Unsupported
from .verify import certify
from scientia_x.quantum_basis import frontier

POLICIES=('conventional','apedp','apedp_gtc','apedp_scientia','full_uniform','full_heuristic','full_answer','full_path','full_egd','full_egd_transfer')

def bucket(action):
    return (action['method'], min(3,len(action['path'])))

class Estimator:
    """Smoothed empirical answer and route-success frequencies.

    Route success = exact candidate with strict score gain versus reference.
    Horizon success is an empirical trajectory event, not an independence
    product of individual probabilities. Training records include observed
    attempts only; unfinished routes are not negative labels.
    """
    def __init__(self,records=()):
        self.records=tuple(records)
        self.groups=defaultdict(list)
        for r in self.records:self.groups[bucket(r['action'])].append(r)
    def predict(self,action,horizon,current_gain=0.0):
        rs=self.groups.get(bucket(action),[])
        # Candidate correctness and improvement are separate probabilities.
        n=len(rs);a=(1+sum(r['exact'] for r in rs))/(2+n)
        p=(1+sum(r['exact'] and r['gain']>current_gain for r in rs))/(2+n)
        gains=[r['gain']-current_gain for r in rs if r['exact'] and r['gain']>current_gain]
        gain=(sum(gains)/len(gains)) if gains else .05
        # Direct empirical success within up to horizon observed actions of
        # same method, by training task. Do not count unobserved tails.
        by=defaultdict(list)
        for r in self.records:
            if r['action']['method']==action['method']:by[r['case']].append(r)
        windows=[]
        for vals in by.values():
            if len(vals)>=horizon:
                windows.extend(any(x['exact'] and x['gain']>current_gain for x in vals[j:j+horizon]) for j in range(len(vals)-horizon+1))
        hp=(1+sum(windows))/(2+len(windows))
        return dict(answer=a,improvement=p,path=hp,mean_gain=gain,n=n,uncertainty=1/math.sqrt(n+1),horizon=horizon)

def actions(targets,policy,seed,transfer=()):
    full=policy.startswith('full')
    if policy=='conventional':return [dict(method='cancel',path=[],pivot=0,origin='baseline')]
    out=[dict(method='cancel',path=[],pivot=0,origin='baseline')]
    if targets is None:return out
    paths=frontier(max(1,len(targets)),16,seed,transfer=transfer) if full or policy=='apedp_scientia' else (((),'identity'),)
    methods=('monomial','rank','joint') if full or policy=='apedp_gtc' else ('monomial',)
    for path,origin in paths:
        for method in methods:
            for pivot in (0,1) if method in ('rank','joint') and (full or policy=='apedp_gtc') else (0,):
                out.append(dict(method=method,path=[list(p) for p in path],pivot=pivot,origin=origin))
    return out

def select(pending,policy,est,rng,attempt,remaining,current_gain=0.0):
    # Fixed baseline first. Exploration reservation every fifth choice.
    if attempt==0:return 0
    if policy in ('full_uniform','apedp_scientia'):return rng.randrange(len(pending))
    if policy in ('full_egd','full_egd_transfer') and attempt%5==0:return rng.randrange(len(pending))
    def score(a):
        e=est.predict(a,min(remaining,3),current_gain if policy in ('full_egd','full_egd_transfer') else 0.0)
        if policy=='full_answer':return e['answer']
        if policy=='full_path':return e['path']
        if policy in ('full_egd','full_egd_transfer'):
            # Unit is attempts. Actual gate evaluations separately metered.
            return e['improvement']*e['mean_gain']+0.05*e['path']+0.02*e['uncertainty']+(0.005 if a['origin']=='transfer' else 0)
        if policy=='full_heuristic':return {'joint':3,'rank':2,'monomial':1,'cancel':0}[a['method']]-.03*len(a['path'])
        return -pending.index(a)
    return max(range(len(pending)),key=lambda i:(score(pending[i]),-i))

def atomic(path,x):
    atomic_bytes(path,json.dumps(x,indent=2,allow_nan=False).encode())

def code_id():
    # Content identity includes all new participating modules.
    import inspect,apedp_dyn.quantum_invariants as a,axiom_gtc.gf2_quadratic as g,scientia_x.quantum_basis as s
    from . import model,synthesis,verify
    from .. import checkpoint_io
    from axiom_gtc import modular
    modules=(a,g,s,model,synthesis,verify,modular,checkpoint_io)
    files=[Path(inspect.getfile(m)).read_text() for m in modules]+[Path(__file__).read_text()]
    return digest(files)

def _run(ref,policy,budget,seed,records,transfer,path,stop_after):
    if policy not in POLICIES or type(budget) is not int or not 1<=budget<=256:raise ValueError("invalid bounded campaign")
    if len(ref.logical)>12:raise ValueError("exact acceptance bound")
    initial=certify(ref,ref,seed=seed)
    if initial.status!='EXACT':raise ValueError("invalid reference")
    try:inv,targets=discovery(ref)
    except Unsupported as e:inv,targets=None,None;unsupported=str(e)
    else:unsupported=None
    available=actions(targets,policy,seed,transfer if policy=='full_egd_transfer' else ())
    ident=dict(reference=ref.id,policy=policy,budget=budget,seed=seed,training=digest(records),transfer=digest(transfer),code=code_id(),actions=digest(available))
    if stop_after is not None and (type(stop_after) is not int or stop_after<0):
        raise ValueError("invalid attempt stop cursor")
    if path and Path(path).exists():
        state=json.loads(Path(path).read_text())
        if (type(state) is not dict or set(state)!={'schema','identity','reference','events','unsupported'}
            or state['schema']!='axiom.quantum.search/v2' or digest(state['identity'])!=digest(ident)
            or digest(state['reference'])!=ref.id or state['unsupported']!=unsupported
            or type(state['events']) is not list or len(state['events'])>min(budget,len(available))):
            raise ValueError("checkpoint identity/schema/cursor mismatch")
    else:
        state=dict(schema='axiom.quantum.search/v2',identity=ident,reference=ref.data(),events=[],unsupported=unsupported)
        if path:atomic(path,state)
    events=state['events'];pending=available.copy();best=ref;prior="0"*64;observed=list(records);est=Estimator(observed)
    adaptive=policy in ('full_egd','full_egd_transfer')
    def gain_of(c):return (resources(ref)['cost']-resources(c)['cost'])/max(1,resources(ref)['cost'])
    def observe(e):
        nonlocal est
        if adaptive and e['status']!='UNSUPPORTED':
            observed.append(dict(case=ref.id,action=e['action'],exact=e['exact'],success=e['success'],gain=e['gain']))
            est=Estimator(observed)
    def attempt(a,j,prediction):
        c=cert=None
        try:
            if a['method']=='cancel':c=simplify(ref)
            else:c=compile_update(ref,inv,targets,tuple(tuple(x) for x in a['path']),method=a['method'],pivot=a['pivot'])
        except (Unsupported,ValueError) as e:status='UNSUPPORTED';reason=str(e)
        else:
            cert=certify(ref,c,seed=seed+j)
            status=cert.status;reason=None
        ref_cost=resources(ref)['cost'];gain=(ref_cost-resources(c)['cost'])/max(1,ref_cost) if c and status=='EXACT' else 0
        body=dict(index=j,prior=prior,action=a,prediction=prediction,candidate=c.data() if c else None,
                  certificate=cert.data() if cert else None,status=status,reason=reason,exact=status=='EXACT',
                  success=bool(status=='EXACT' and gain>0),gain=gain,
                  verification_gate_evaluations=cert.assignments*(len(ref.gates)+len(c.gates)) if cert else 0)
        return c,body

    # Replay deterministic action, its actual compiled candidate, exact
    # certificate and all estimator feedback. A recomputed hash chain alone
    # cannot authorize forged gain/status/prediction or an unrelated circuit.
    for j,e in enumerate(events):
        if type(e) is not dict or 'hash' not in e:raise ValueError("checkpoint event schema")
        body={k:v for k,v in e.items() if k!='hash'}
        if e['hash']!=digest(body) or e.get('prior')!=prior or e.get('index')!=j:
            raise ValueError("checkpoint chain mismatch")
        a=pending.pop(select(pending,policy,est,random.Random(seed*1009+j),j,budget-j,gain_of(best)))
        prediction=est.predict(a,min(budget-j,3),gain_of(best) if adaptive else 0.0)
        c,expected=attempt(a,j,prediction)
        for k in ('wall_seconds','cpu_seconds'):
            x=body.pop(k,None)
            if type(x) not in (int,float) or not math.isfinite(x) or x<0:
                raise ValueError("invalid checkpoint timing")
        if digest(body)!=digest(expected):raise ValueError("checkpoint semantic replay mismatch")
        if c and expected['status']=='EXACT' and objective(c)<objective(best):best=c
        prior=e['hash'];observe(expected)
    new_attempts=0
    while pending and len(events)<budget and (stop_after is None or new_attempts<stop_after):
        j=len(events);idx=select(pending,policy,est,random.Random(seed*1009+j),j,budget-j,gain_of(best));a=pending.pop(idx)
        prediction=est.predict(a,min(budget-j,3),gain_of(best) if adaptive else 0.0);start=time.perf_counter();cpu=time.process_time()
        c,body=attempt(a,j,prediction)
        if c and body['status']=='EXACT' and objective(c)<objective(best):best=c
        body.update(wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu)
        body['hash']=digest(body);prior=body['hash'];events.append(body);observe(body);new_attempts+=1
        if path:atomic(path,state)
    return dict(identity=ident,unsupported=unsupported,reference=resources(ref),best=best.data(),best_resources=resources(best),best_id=best.id,
                complete=len(events)>=budget or not pending,attempts=len(events),remaining_actions=len(pending),
                initial_verification_gate_evaluations=initial.assignments*len(ref.gates)*2,events=events)

def run(ref,*,policy='full_heuristic',budget=8,seed=0,records=(),transfer=(),checkpoint=None,stop_after=None):
    if checkpoint:
        p=Path(checkpoint)
        with checkpoint_lock(p):
            return _run(ref,policy,budget,seed,records,transfer,p,stop_after)
    return _run(ref,policy,budget,seed,records,transfer,None,stop_after)

def training_rows(campaign,case):
    return [dict(case=case,action=e['action'],exact=e['exact'],success=e['success'],gain=e['gain']) for e in campaign['events'] if e['status']!='UNSUPPORTED']

def calibration(campaigns):
    pairs=[]
    for c in campaigns:
        for e in c['events']:
            if e['status']=='UNSUPPORTED':continue
            pairs.append((e['prediction']['answer'],int(e['exact']),e['prediction']['improvement'],int(e['success'])))
    def stats(i):
        p=[(x[i],x[i+1]) for x in pairs];b=[]
        for lo in range(5):
            z=[(a,v) for a,v in p if min(4,int(a*5))==lo]
            if z:b.append(dict(n=len(z),predicted=sum(a for a,_ in z)/len(z),observed=sum(v for _,v in z)/len(z)))
        return dict(n=len(p),brier=sum((a-v)**2 for a,v in p)/len(p) if p else None,reliability=b)
    return dict(answer=stats(0),improvement=stats(2),path="reported as empirical horizon estimator; no out-of-sample horizon calibration yet")
