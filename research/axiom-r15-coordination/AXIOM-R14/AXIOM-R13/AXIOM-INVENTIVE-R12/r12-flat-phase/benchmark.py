"""Archived R11 compiler outputs + fresh dependent hidden parity phases."""
import argparse,json,random,itertools,time,hashlib
from pathlib import Path
from flat_phase import optimize,flat_cancel,_proxy,_poly
from constants_phase import cost
from scientia_x.quantum_sparse_phase import _route,_independent
from phase_portfolio import compile_phase

def run(root):
    r=json.load(open(root/'r11-receipt.json'));rows=[];start=time.perf_counter()
    large=json.load(open(root/'r6-panel.json'))['rows']
    for f in r['rows']:
        # Every archived actual source; fresh R11 nonlinear/cube/residue
        # phases receive a precise admission or fallback, not cherry-pick.
        n=f['n'];kw={'table':f['table']} if 'table' in f else {}
        if not kw:
            i=int(f['id'].split('-')[-1]);x=large[i];p={}
            for m,c in x['hidden_features']:
                v=[j for j in range(n) if m>>j&1]
                for d,k in ((1,c),(2,-2*c),(3,4*c)):
                    for js in itertools.combinations(v,d):
                        a=sum(1<<j for j in js);p[a]=(p.get(a,0)+k)%8
            kw={'monomials':[(m,c) for m,c in p.items() if c],'global_phase':3}
        t=time.perf_counter();q=optimize(n,**kw,incumbent=f,steps=4,flat_budget=2500)
        rows.append({'id':f['id'],'n':n,'family':f['family'],'incumbent':f['cost'],'selected':q['cost'],
                     'method':q['method'],'status':q['status'],'traces':q['traces'],'certificate':q['certificate'],
                     'gates':q['gates'],'global_phase':q['global_phase'],'verified_new_candidates':q.get('verified_new_candidates',0),
                     'candidate_costs':q.get('candidate_costs',{}),'elapsed_s':time.perf_counter()-t})
        if q['method']!='R11_incumbent':print(f['id'],f['cost']['native_gates'],q['cost']['native_gates'],q['method'],flush=True)
    # Independent fresh dependent parity source: random masks and odd/even
    # coefficients, more masks than width. A generator circuit is retained
    # for diagnostic comparison, not supplied to blind synthesis.
    rng=random.Random(437182)
    for n in (4,5,6,7,8):
        for rep in range(3):
            masks=rng.sample(range(1,1<<n),min(n+5,(1<<n)-1))
            coeff=[rng.randrange(1,8) for _ in masks];p=dict(zip(masks,coeff));off=rng.randrange(8)
            table=[(off+sum(c*((x&m).bit_count()&1) for m,c in p.items()))%8 for x in range(1<<n)]
            source=_independent(p,2000000);inc=compile_phase(n,table=table,beam_budget=700)
            t=time.perf_counter();q=optimize(n,table=table,incumbent=inc,steps=4,flat_budget=2500)
            rows.append({'id':f'dependent-{n}-{rep}','n':n,'family':'fresh_dependent_parities','table':table,
                         'source_cost':cost(n,source),'incumbent':inc['cost'],'selected':q['cost'],'method':q['method'],
                         'status':q['status'],'traces':q['traces'],'certificate':q['certificate'],'gates':q['gates'],'global_phase':q['global_phase'],
                         'verified_new_candidates':q.get('verified_new_candidates',0),'candidate_costs':q.get('candidate_costs',{}),'elapsed_s':time.perf_counter()-t})
            if q['method']!='R11_incumbent':print('fresh',n,rep,inc['cost']['native_gates'],q['cost']['native_gates'],flush=True)
    # Constructed relation positives: supplied representation deliberately
    # has redundant flat terms. This tests reduction, not blind inference.
    controls=[]
    for n,d in ((4,4),(5,4),(6,3),(8,2)):
        a=1<<(n-1) if n>d else 0
        F=[a^x for x in range(1<<d)]
        p={m:1<<(4-d) for m in F[:max(3,len(F)*3//4)] if m}
        q,trace,_=flat_cancel(n,p,steps=6,flat_budget=5000)
        assert _poly(n,p)==_poly(n,q)
        before=_route(n,p.items(),2000000,2000000)[0];after=_route(n,q.items(),2000000,2000000)[0]
        controls.append({'n':n,'dimension':d,'before_proxy':_proxy(p),'after_proxy':_proxy(q),'before':cost(n,before),'after':cost(n,after),'trace':trace})
    return {'source_sha256':hashlib.sha256((Path(__file__).parent/'flat_phase.py').read_bytes()).hexdigest(),
            'fresh_seed':437182,'rows':rows,'constructed_controls':controls,'elapsed_s':time.perf_counter()-start}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fixtures',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    a.out.write_text(json.dumps(run(a.fixtures),indent=2)+'\n')
