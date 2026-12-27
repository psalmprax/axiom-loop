"""AXIOM-QDC R3 experimental versioned scalable discovery compiler."""
from apedp_dyn.omega_qdc_scalable import validate,normalize_linear,verify_linear,verify_segments,resources,MONOMIAL,CLIFFORD,MAX_WIDTH
from apedp_dyn.omega_qdc_certificate import digest
from apedp_dyn.omega_qdc_angle import verify_rz
from apedp_dyn.omega_qdc_measurement import verify_instrument
from apedp_dyn.omega_qdc_qec import verify_graph_encoder
from apedp_dyn.omega_qdc_hardware import verify_schedule
from scientia_x.omega_qdc_scalable import reed_muller_reduce,discover_graph_codes
from scientia_x.omega_qdc_angle import propose_rz
from axiom_gtc.omega_qdc_scalable import decode,lower,direct,zx_local,virtual_measurement,graph_encoder,gadget_windows
from axiom_gtc.omega_qdc_unitary import native,simplify
from omega.omega_qdc_fault_tolerant import schedule,estimate
from omega.omega_qdc_native import route_native

METRICS=('t','cx','gates','depth','width','two_qubit')

def _key(n,g,objective):
    r=resources(n,g);return tuple(r[m] for m in (*objective,*METRICS))

def _linear_options(n,rows,off,terms,k,seed,steps,policies):
    for e in ('reverse','sparse'):
        yield 'direct-parity-'+e,direct(n,rows,off,terms,k,elimination=e)
    for p in ('greedy','reverse','ordered'):
        yield 'retained-parity-'+p,lower(n,rows,off,terms,k,policy=p,elimination='reverse' if p=='reverse' else 'sparse')
    for p in policies:
        tt,moves=reed_muller_reduce(terms,n,policy=p,seed=seed,steps=steps)
        if moves:
            yield 'phase-code-'+p,lower(n,rows,off,tt,k,policy='greedy',elimination='sparse')
            yield 'phase-code-direct-'+p,direct(n,rows,off,tt,k,elimination='reverse')

def _segment_candidates(n,g,objective,seed,steps):
    yield 'native',tuple(native(g))
    yield 'local',simplify(native(g))
    if all(op in CLIFFORD for op,*_ in g):yield 'zx-color-change',native(zx_local(g))
    if all(op in MONOMIAL for op,*_ in g):
        yield 'local-gadget-phase-code',gadget_windows(n,g,lambda t:reed_muller_reduce(t,n,policy='coordinate',seed=seed,steps=steps)[0])
        rows,off,ph,k=decode(n,g)
        yield from _linear_options(n,rows,off,ph,k,seed,steps,('coordinate','active','hybrid'))

def _partition(g,prefer,cap=512):
    i=0
    while i<len(g):
        if g[i][0] not in (CLIFFORD if prefer=='clifford' else MONOMIAL):kind=MONOMIAL if prefer=='clifford' else CLIFFORD
        else:kind=CLIFFORD if prefer=='clifford' else MONOMIAL
        j=i+1
        while j<len(g) and j-i<cap and g[j][0] in kind:j+=1
        yield i,j;i=j

def compile_scalable(spec,*,objective=('t','cx','gates','depth'),seed=0,steps=128,angle_depth=7,bounds=None):
    if not isinstance(spec,dict) or spec.get('schema')!='axiom.qdc.scalable/v1':raise ValueError('R3 schema')
    if not isinstance(objective,(list,tuple)) or not objective or any(x not in METRICS for x in objective) or len(set(objective))!=len(objective) or type(seed) is not int or not 0<=seed<2**32 or type(steps) is not int or not 1<=steps<=8192:raise ValueError('search bounds')
    if bounds is not None and (not isinstance(bounds,dict) or any(k not in METRICS or type(v) is not int or v<0 for k,v in bounds.items())):raise ValueError('resource caps')
    caps=bounds or {}
    mode=spec.get('mode');ledger=[];certified=[];baseline=None
    if mode=='affine_phase':
        p=normalize_linear(spec);n=p['qubits'];rows=p['rows'];off=[(p['offset']>>i)&1 for i in range(n)];ph={}
        for m,k in p['phases']:ph[m]=(ph.get(m,0)+k)%8
        ph={m:k for m,k in ph.items() if k};gp=p['global_phase']
        def add(label,g):
            try:
                proof=verify_linear(p,g);c={'label':label,'gates':g,'width':n,'certificate':proof,'resources':resources(n,g)};certified.append(c);ledger.append({'label':label,'status':'CERTIFIED','resources':c['resources']})
            except ValueError as e:ledger.append({'label':label,'status':'REJECTED','reason':str(e)})
        add('direct-specification',direct(n,rows,off,ph,gp));baseline=certified[0] if certified else None
        try:
            for label,g in _linear_options(n,rows,off,ph,gp,seed,steps,('coordinate','active','hybrid')):add(label,g)
        except (ValueError,ArithmeticError) as e:ledger.append({'label':'remaining-search','status':'BOUNDED_STOP','reason':str(e)})
    elif mode=='source':
        if set(spec)!={'schema','mode','qubits','gates'}:raise ValueError('source specification')
        n=spec['qubits'];source=validate(n,spec['gates']);p={**spec,'gates':[list(g) for g in source]}
        for prefer in ('monomial','clifford'):
            out=[];bounds=[];baseline_out=[];baseline_bounds=[]
            for a,b in _partition(source,prefer):
                g=source[a:b];local=tuple(native(g));chosen=g;chosen_key=_key(n,g,objective)
                # Native basis is forced: compare native-in-basis proposals only.
                try:
                    verify_segments(n,g,local,[(len(g),len(local))]);chosen=local;chosen_key=_key(n,local,objective)
                except ValueError as e:raise ValueError('native lowering not certified') from e
                baseline_out+=local;baseline_bounds.append((b,len(baseline_out)))
                try:
                    for label,cand in _segment_candidates(n,g,objective,seed+a,steps):
                        try:
                            verify_segments(n,g,cand,[(len(g),len(cand))]);r=resources(n,cand);ledger.append({'label':label,'source_span':[a,b],'status':'CERTIFIED','resources':r})
                            key=_key(n,cand,objective)
                            if key<chosen_key:chosen=cand;chosen_key=key
                        except ValueError as e:ledger.append({'label':label,'source_span':[a,b],'status':'REJECTED','reason':str(e)})
                except (ValueError,ArithmeticError) as e:ledger.append({'label':'remaining-segment-search','source_span':[a,b],'status':'BOUNDED_STOP','reason':str(e)})
                out+=chosen;bounds.append((b,len(out)))
            proof=verify_segments(n,source,out,bounds);c={'label':prefer+'-segmented','gates':tuple(out),'width':n,'segments':bounds,'certificate':proof,'resources':resources(n,out)};certified.append(c)
            if baseline is None:
                bproof=verify_segments(n,source,baseline_out,baseline_bounds);baseline={'label':'native-source','gates':tuple(baseline_out),'width':n,'segments':baseline_bounds,'certificate':bproof,'resources':resources(n,baseline_out)}
        certified.append(baseline)
    elif mode=='rz':
        if set(spec)!={'schema','mode','numerator','denominator','epsilon_ppb'} or type(spec['epsilon_ppb']) is not int or not 0<=spec['epsilon_ppb']<=2000000000:raise ValueError('angle specification')
        p=spec;rr=propose_rz(spec['numerator'],spec['denominator'],angle_depth);n=1
        for i,(_,g) in enumerate(rr['proposals']):
            g=simplify(g)
            try:
                proof=verify_rz(spec['numerator'],spec['denominator'],g,spec['epsilon_ppb']);c={'label':f'mitm-{i}','width':1,'gates':g,'certificate':proof,'resources':resources(1,g)};certified.append(c);ledger.append({'label':c['label'],'status':'CERTIFIED','error_upper_ppb':proof['error_upper_ppb']})
            except ValueError as e:ledger.append({'label':f'mitm-{i}','status':'REJECTED','reason':str(e)})
    elif mode=='instrument':
        if set(spec)!={'schema','mode','data','width','gates','random_capability'} or type(spec['random_capability']) is not bool:raise ValueError('instrument specification')
        p=spec;n=spec['width'];g=spec['gates'];data=spec['data'];proof=verify_instrument(data,n,g,n,g);baseline={'label':'source-instrument','width':n,'gates':g,'certificate':proof,'resources':{'width':n,'gates':len(g)}};certified.append(baseline)
        if p['random_capability']:
            w,c=virtual_measurement(data,n,g)
            try:proof=verify_instrument(data,n,g,w,c);certified.append({'label':'virtual-hmr','width':w,'gates':c,'certificate':proof,'resources':{'width':w,'gates':len(c)}})
            except ValueError as e:ledger.append({'label':'virtual-hmr','status':'REJECTED','reason':str(e)})
        objective=('width','gates')
    else:raise ValueError('R3 mode')
    certified=[c for c in certified if all(k in c['resources'] and c['resources'][k]<=v for k,v in caps.items())]
    if not certified:return {'schema':'axiom.qdc.scalable-receipt/v1','status':'NO_CERTIFIED_FEASIBLE_CIRCUIT','problem':p,'ledger':ledger,'objective':list(objective)}
    key=lambda c:tuple(c['resources'][m] for m in objective)+(tuple(c['resources'][m] for m in METRICS if m in c['resources']))+(c['label'],)
    selected=min(certified,key=key)
    metrics=[m for m in METRICS if m in selected['resources']]
    pareto=[{'label':a['label'],'resources':a['resources']} for a in certified if not any(all(b['resources'][m]<=a['resources'][m] for m in metrics) and any(b['resources'][m]<a['resources'][m] for m in metrics) for b in certified)]
    return {'schema':'axiom.qdc.scalable-receipt/v1','status':'CERTIFIED','problem':p,'problem_sha256':digest(p),'objective':list(objective),'bounds':caps,'baseline':baseline,'selected':selected,'ledger':ledger,'pareto':pareto}


def replay(r):
    if not isinstance(r,dict) or r.get('schema')!='axiom.qdc.scalable-receipt/v1' or r.get('status')!='CERTIFIED':raise ValueError('receipt')
    p=r['problem'];s=r['selected'];g=s['gates'];w=s['width'];m=p['mode']
    if digest(p)!=r['problem_sha256']:raise ValueError('problem digest')
    if m=='source':
        if w!=p['qubits']:raise ValueError('width')
        proof=verify_segments(w,p['gates'],g,s['segments']);res=resources(w,g)
    elif m=='affine_phase':
        if w!=p['qubits']:raise ValueError('width')
        proof=verify_linear(p,g);res=resources(w,g)
    elif m=='rz':
        if w!=1:raise ValueError('angle width')
        proof=verify_rz(p['numerator'],p['denominator'],g,p['epsilon_ppb']);res=resources(w,g)
    elif m=='instrument':
        if not p['random_capability'] and any(x[0]=='RANDOM' for x in g) and g!=p['gates']:raise ValueError('random capability')
        proof=verify_instrument(p['data'],p['width'],p['gates'],w,g);res={'width':w,'gates':len(g)}
    else:raise ValueError('mode')
    caps=r.get('bounds',{})
    if not isinstance(caps,dict) or any(k not in res or type(v) is not int or not 0<=v or res[k]>v for k,v in caps.items()):raise ValueError('resource caps')
    if digest(proof)!=digest(s['certificate']) or digest(res)!=digest(s['resources']):raise ValueError('receipt mismatch')
    return proof


def discover_code(n,seed=0,budget=4096):
    if type(n) is not int or not 3<=n<=10 or type(budget) is not int or not 1<=budget<=100000:raise ValueError('code search bounds')
    rr=discover_graph_codes(n,seed,budget);checked=[];rejected=0
    for c in rr['candidates']:
        g,p=graph_encoder(n,c['edges'],c['word'])
        try:proof=verify_graph_encoder(n,c['edges'],c['word'],c['checks'],p,g)
        except ValueError:rejected+=1;continue
        checked.append({**c,'encoder':g,'certificate':proof,'resources':resources(n,native(g))})
    best=min(checked,key=lambda c:(-c['certificate']['lower_bound'],c['resources']['cx'],c['certificate']['check_weight'],c['edges'],c['word'])) if checked else None
    return {'status':'CERTIFIED' if best else 'NO_CODE_FOUND','trials':rr['trials'],'distinct':rr['distinct'],'certified':len(checked),'rejected':rejected,'selected':best,'candidates':checked}


def hardware_plan(n,g,profile):
    g=validate(n,g);rows=schedule(n,g,profile);model=estimate(n,g,profile,rows);proof=verify_schedule(n,g,profile,rows)
    if model!=proof['model']:raise ValueError('hardware model mismatch')
    return {'profile':profile,'gates':g,'schedule':rows,'certificate':proof}

def export_qasm(r):
    replay(r)
    if r['problem']['mode']=='instrument':raise ValueError('instrument RANDOM capability has no portable QASM export')
    s=r['selected'];lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{s["width"]}] q;']
    for op,*q in s['gates']:
        if op.startswith('G'):lines.append(f'gphase({int(op[1])}*pi/4);')
        else:lines.append(f'{op.lower()} '+', '.join(f'q[{i}]' for i in q)+';')
    return '\n'.join(lines)+'\n'

def whole_zx(spec,*,objective=('t','cx','gates','depth'),seed=0,steps=128):
    """Optional full ZX graph optimization with exact admission. External
    SDK remains a proposer; large mixed results that cannot be replayed reject.
    """
    from .omega_qdc_external import run_backend
    if spec.get('mode')!='source':raise ValueError('whole ZX requires source')
    result=compile_scalable(spec,objective=objective,seed=seed,steps=steps);n=spec['qubits'];external=run_backend(n,spec['gates'],'pyzx',objective=objective)
    baseline=result['selected'];s=external['selected'];choice='internal'
    if s and _key(n,s['gates'],objective)<_key(n,baseline['gates'],objective):choice='whole-zx'
    return {'schema':'axiom.qdc.whole-zx/v1','problem':spec,'internal':result,'pyzx':external,'selected_engine':choice,'selected':s if choice=='whole-zx' else baseline}

def replay_whole_zx(r):
    from .omega_qdc_external import check
    if not isinstance(r,dict) or r.get('schema')!='axiom.qdc.whole-zx/v1':raise ValueError('whole-ZX receipt')
    p=r['problem'];s=r['selected'];n=p['qubits'];g=s['gates']
    if r['selected_engine']=='internal':
        if digest(s)!=digest(r['internal']['selected']):raise ValueError('internal selected mismatch')
        return replay(r['internal'])
    if r['selected_engine']!='whole-zx' or digest(s)!=digest(r['pyzx']['selected']):raise ValueError('external selected mismatch')
    checked,proof=check(n,p['gates'],g)
    if tuple(map(tuple,checked))!=tuple(map(tuple,g)) or digest(proof['certificate'])!=digest(s['certificate']['certificate']) or resources(n,g)!=s['resources']:raise ValueError('whole-ZX exact replay mismatch')
    return proof


def co_design(n,g,profiles,*,max_physical_qubits=None,max_physical_cycles=None):
    """Select a certified estimate among supplied topology/factory profiles.
    Caller supplies already-routed gates; infeasible edge/budget profiles reject.
    No claims of physical realizability beyond this declared proxy model.
    """
    if not isinstance(profiles,(list,tuple)) or not 1<=len(profiles)<=128:raise ValueError('profile set')
    if any(v is not None and (type(v) is not int or v<1) for v in (max_physical_qubits,max_physical_cycles)):raise ValueError('hardware caps')
    candidates=[];ledger=[]
    for i,p in enumerate(profiles):
        try:h=hardware_plan(n,g,p);m=h['certificate']['model']
        except (ValueError,TypeError,KeyError,IndexError) as e:ledger.append({'profile':i,'status':'REJECTED','reason':str(e)});continue
        if m['status']!='MODEL_ESTIMATE_ONLY' or (max_physical_qubits is not None and m['physical_qubit_proxy']>max_physical_qubits) or (max_physical_cycles is not None and m['physical_cycle_proxy']>max_physical_cycles):ledger.append({'profile':i,'status':'MODEL_BOUND_NOT_MET','model':m});continue
        candidates.append(h);ledger.append({'profile':i,'status':'MODEL_FEASIBLE','model':m})
    return {'status':'MODEL_ESTIMATE_ONLY' if candidates else 'NO_MODEL_FEASIBLE_PROFILE','ledger':ledger,'selected':min(candidates,key=lambda h:tuple(h['certificate']['model'][k] for k in ('space_time_proxy','physical_qubit_proxy','physical_cycle_proxy'))) if candidates else None}


def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('problem',type=Path);p.add_argument('receipt',type=Path);p.add_argument('--qasm',type=Path);p.add_argument('--objective',default='t,cx,gates,depth');p.add_argument('--bounds',default='{}');p.add_argument('--angle-depth',type=int,default=7);p.add_argument('--whole-zx',action='store_true');a=p.parse_args();spec=json.loads(a.problem.read_text())
    r=whole_zx(spec,objective=a.objective.split(',')) if a.whole_zx else compile_scalable(spec,objective=a.objective.split(','),bounds=json.loads(a.bounds),angle_depth=a.angle_depth)
    a.receipt.write_text(json.dumps(r,indent=2)+'\n')
    if a.whole_zx:replay_whole_zx(r)
    elif r['status']=='CERTIFIED':replay(r)
    else:raise SystemExit(2)
    if a.qasm:
        if a.whole_zx:
            # Both optional candidate paths use the same validated native basis.
            s=r['selected'];lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{spec["qubits"]}] q;']
            for op,*q in s['gates']:
                lines.append(f'gphase({int(op[1])}*pi/4);' if op.startswith('G') else f'{op.lower()} '+', '.join(f'q[{i}]' for i in q)+';')
            a.qasm.write_text('\n'.join(lines)+'\n')
        else:a.qasm.write_text(export_qasm(r))
if __name__=='__main__':main()
