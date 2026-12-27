"""R4 versioned experimental compiler, exact selected receipt replay."""
from apedp_dyn.omega_qdc_symbolic import normalize,verify_symbolic
from apedp_dyn.omega_qdc_scalable import resources,validate
from apedp_dyn.omega_qdc_certificate import digest
from axiom_gtc.omega_qdc_symbolic import lower_symbolic
from axiom_gtc.omega_qdc_unitary import native
from scientia_x.omega_qdc_symbolic import factors
from .omega_qdc_scalable import compile_scalable,replay, METRICS
from .omega_qdc_external import run_backend,check

def symbolic_compile(p,*,objective=('ccx','ccz','width','gates'),max_width=256,seed=0,limits=(2,4,8),policies=('greedy','largest','random')):
    p=normalize(p)
    if not objective or any(k not in ('ccx','ccz','cx','width','gates') for k in objective) or len(set(objective))!=len(objective) or type(max_width) is not int or not 1<=max_width<=256:raise ValueError('objective')
    candidates=[];ledger=[]
    def add(label,fs):
        try:
            w,g=lower_symbolic(p,fs);proof=verify_symbolic(p,w,g)
            if w>max_width:raise ValueError('width cap')
            candidates.append({'label':label,'factors':fs,'width':w,'gates':g,'certificate':proof})
        except ValueError as ex:ledger.append({'label':label,'status':'REJECTED','reason':str(ex)})
    add('direct',[])
    for pol in policies:
        for cap in limits:add(f'{pol}-{cap}',factors(p['outputs'],p['phase'],pol,seed,cap))
    chosen=min(candidates,key=lambda x:tuple(x['certificate'][k] for k in (*objective,'gates','width'))) if candidates else None
    return {'schema':'axiom.qdc.symbolic-receipt/v1','problem':p,'objective':list(objective),'max_width':max_width,'status':'CERTIFIED' if chosen else 'NO_CERTIFIED_CANDIDATE','baseline':next((x for x in candidates if x['label']=='direct'),None),'selected':chosen,'ledger':ledger+[{k:v for k,v in x.items() if k!='gates'} for x in candidates]}
def replay_symbolic(r):
    if r.get('schema')!='axiom.qdc.symbolic-receipt/v1' or r.get('status')!='CERTIFIED':raise ValueError('symbolic receipt')
    s=r['selected'];p=verify_symbolic(r['problem'],s['width'],s['gates'])
    if digest(p)!=digest(s['certificate']) or s['width']>r['max_width']:raise ValueError('symbolic receipt mismatch')
    return p

def compile_portfolio(spec,*,objective=('t','cx','gates','depth'),bounds=None,engines=('internal','qiskit','tket','pyzx'),steps=128,seed=0):
    if spec.get('schema')!='axiom.qdc.scalable/v1' or spec.get('mode')!='source' or set(spec)!={'schema','mode','qubits','gates'}:raise ValueError('portfolio source schema')
    if not objective or len(set(objective))!=len(objective) or any(m not in METRICS for m in objective) or not engines or len(set(engines))!=len(engines) or any(e not in ('internal','qiskit','tket','pyzx') for e in engines):raise ValueError('portfolio arguments')
    caps=bounds or {}
    if not isinstance(caps,dict) or any(k not in METRICS or type(v) is not int or v<0 for k,v in caps.items()):raise ValueError('portfolio caps')
    n=spec['qubits'];g=validate(n,spec['gates']);r=compile_scalable(spec,objective=objective,steps=steps,seed=seed);candidates=[];ledger=[]
    def admit(engine,c,proof,selected=None):
        p=resources(n,c)
        if any(p[k]>v for k,v in caps.items()):return
        candidates.append({'engine':engine,'gates':c,'resources':p,'certificate':proof,'internal_receipt':selected})
    s=r['baseline'];admit('source',s['gates'],s['certificate'],{**r,'selected':s})
    if 'internal' in engines:
        s=r['selected'];replay(r);admit('internal',s['gates'],s['certificate'],r)
    for name in engines:
        if name=='internal':continue
        rr=run_backend(n,g,name,objective)
        for a in rr['attempts']:
            if a['status']=='CERTIFIED':admit(name+':'+a['name'],a['gates'],a['certificate'])
            ledger.append({k:v for k,v in a.items() if k!='gates'})
    # Source baseline has segmented proof; all else checked independent of proposer.
    # Replay of source uses the exact verified original native lowering, not scalar quotient.
    selected=min(candidates,key=lambda c:tuple(c['resources'][k] for k in (*objective,*METRICS))) if candidates else None
    return {'schema':'axiom.qdc.portfolio/v1','problem':spec,'bounds':caps,'objective':list(objective),'engines':list(engines),'status':'CERTIFIED' if selected else 'NO_CERTIFIED_CANDIDATE','selected':selected,'ledger':ledger,'candidates':[{k:v for k,v in c.items() if k not in ('gates','internal_receipt')} for c in candidates]}
def replay_portfolio(r):
    if r.get('schema')!='axiom.qdc.portfolio/v1' or r.get('status')!='CERTIFIED':raise ValueError('portfolio receipt')
    s=r['selected'];p=r['problem'];n=p['qubits'];g=s['gates'];engine=s['engine']
    if engine in ('internal','source'):
        rr=s['internal_receipt'];proof=replay(rr)
        if digest(rr['problem'])!=digest(p) or digest(rr['selected']['gates'])!=digest(g) or digest(proof)!=digest(s['certificate']):raise ValueError('internal receipt mismatch')
    else:
        checked,pp=check(n,p['gates'],g)
        if digest(checked)!=digest(g) or digest(pp['certificate'])!=digest(s['certificate']['certificate']):raise ValueError('external receipt mismatch')
        proof=pp
    if digest(resources(n,g))!=digest(s['resources']) or any(s['resources'][k]>v for k,v in r['bounds'].items()):raise ValueError('portfolio resources')
    return proof
