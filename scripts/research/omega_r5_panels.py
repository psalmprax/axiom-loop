"""Reproducible bounded scheduling, tensor search and experiment panels."""
import json,sys,random
from pathlib import Path
from axiom_gtc.omega_pebble import plan,lower
from apedp_dyn.omega_pebble_certificate import verify,optimal_cost
from apedp_dyn.omega_tower_certificate import verify_tensor,inverse
from omega.omega_discrimination_panel import design
from apedp_dyn.omega_panel_certificate import verify_panel
def run(root):
    rng=random.Random(822621);rows=[]
    for i in range(24):
        n=4;nodes=[]
        for j in range(6):
            a,b=rng.sample(range(n+j),2);nodes.append((rng.choice(['AND','AND','XOR']),a,b))
        outputs=rng.sample(range(n,n+6),2);budget=3+i%3
        pair={}
        for measure in (False,True):
            try:p=plan(n,nodes,outputs,budget,measurement=measure)
            except ValueError:continue
            a=lower(n,nodes,outputs,budget,p);cert=verify(n,nodes,outputs,budget,a);opt,states=optimal_cost(n,nodes,outputs,budget,measure)
            assert opt==a['costed'];pair[str(measure)]={**cert,'independent_optimum':opt,'independent_states':states}
        rows.append({'id':i,'nodes':nodes,'outputs':outputs,'budget':budget,'results':pair})
    tensor=[]
    for p in sorted(root.glob('tensor-*.txt')):
        a=p.read_text().splitlines();r,it,flips,expand=map(int,a[0].split());terms=[tuple(map(int,s.split())) for s in a[1:]]
        assert len(terms)==r;tensor.append({'seed':int(p.stem.split('-')[1]),'steps':it,'flips':flips,'expansions':expand,**verify_tensor(12,terms)})
    hypotheses=['correct','mutant1','mutant2','mutant3','alias'];values=[inverse(a,3) for a in range(8)]
    ps=[{'cost':1+i%3,'intervals':{h:[v,v] for h,v in zip(hypotheses,[values[i],values[i]^(1 if i in (0,3) else 0),values[i]^(2 if i in (1,3) else 0),values[i]^(4 if i in (2,3) else 0),values[i]])}} for i in range(8)]
    physical=[{'cost':a,'intervals':dict(zip(['null','linear','quadratic','confounded'],b))} for a,b in [(2,[(0,1),(3,4),(2,5),(0,1)]),(1,[(0,1),(0,2),(4,5),(0,1)]),(4,[(0,1),(3,4),(5,6),(0,1)])]]
    panels=[]
    for name,h,p in [('arithmetic_mutants',hypotheses,ps),('synthetic_physical_null', ['null','linear','quadratic','confounded'],physical)]:
        r=design(h,p);panels.append({'name':name,'hypotheses':h,'probes':p,'selection':r,'certificate':verify_panel(h,p,r)})
    return {'pebble':rows,'tensor_flip':tensor,'panels':panels}
if __name__=='__main__':
    root=Path(sys.argv[1]);r=run(root);(root/'panels.json').write_text(json.dumps(r,indent=2)+'\n')
    print('pebble',len(r['pebble']), 'strict wins',sum(x['results'].get('True',{}).get('costed',0)<x['results'].get('False',{}).get('costed',0) for x in r['pebble']), 'tensors',r['tensor_flip'],'panels',[x['certificate'] for x in r['panels']])
