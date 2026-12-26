"""Optional independent local portfolio study; needs pinned GTC/APEDP modules."""
from collections import Counter
import random,json
from axiom_gtc.affine_quotient import compile_affine_window
from axiom_gtc.fixed_affine_quotient import compile_fixed_affine
from axiom_gtc.adaptive_affine_quotient import compile_adaptive_affine
from apedp_dyn.affine_quotient_certificate import verify_affine_window
from apedp_dyn.fixed_affine_certificate import verify_fixed_affine
from apedp_dyn.adaptive_affine_certificate import verify_adaptive_affine
from axiom_loop.quantum.resource_portfolio import evaluate_local_portfolio

ROUTES={'dynamic':(compile_affine_window,verify_affine_window),
        'fixed':(compile_fixed_affine,verify_fixed_affine),
        'adaptive':(compile_adaptive_affine,verify_adaptive_affine)}

def scalar(gates, x):
    phase=0
    for op,q,b,c in gates:
        assert b is None and c is None
        if op in ('X','CX','CCX'):
            if all(x>>j&1 for j in q[:-1]):x^=1<<q[-1]
        elif op in ('NEG','Z','CZ','CCZ'):phase^=int(all(x>>j&1 for j in q))
        elif op=='SWAP':
            a,t=q
            if (x>>a^x>>t)&1:x^=(1<<a)|(1<<t)
        else:raise AssertionError(op)
    return x,phase

def map_in(x, layout):
    return sum(((x>>q)&1)<<i for i,q in enumerate(layout) if q is not None)

def map_out(p, layout):
    return sum(((p>>i)&1)<<q for i,q in enumerate(layout) if q is not None)

def study(seed=20261225, trials=600):
    rng=random.Random(seed);stats=Counter();route_stats={name:Counter() for name in ROUTES}
    for _ in range(trials):
        n=rng.randrange(2,8);piv=rng.sample(range(n),rng.randrange(n));free=[q for q in range(n) if q not in piv]
        rows=[(1<<p)|sum(1<<q for q in free if rng.randrange(2))|(rng.randrange(2)<<n) for p in piv]
        source=[]
        for _ in range(rng.randrange(5,20)):
            op,k=rng.choice([('X',1),('CX',2),('SWAP',2),('CCX',3),('NEG',0),('Z',1),('CZ',2),('CCZ',3)])
            if k<=n:source.append((op,tuple(rng.sample(range(n),k)),None,None))
        report=evaluate_local_portfolio(n,rows,source,ROUTES)
        stats['selected_'+report['selected']]+=1
        stats['source_operations']+=report['source']['operations']
        stats['source_toffoli_like']+=report['source']['toffoli_like']
        for route in report['rejected']:route_stats[route['route']]['rejected']+=1
        for row in report['candidates']:
            name=row['route'];comp,verify=ROUTES[name];cert=comp(n,rows,source)
            route_stats[name]['verified']+=1
            route_stats[name]['local_width_reduced']+=row['local_width']<n
            route_stats[name]['noninferior_static_cost']+=row['noninferior_static_cost']
            for x in range(1<<n):
                if any((r&(x|(1<<n))).bit_count()&1 for r in rows):continue
                t,s=scalar(source,x);en,es=scalar(cert['encode'],x)
                p=map_in(en,cert['input_physical_to_original'])
                assert en==map_out(p,cert['input_physical_to_original'])
                y,ys=scalar(cert['operations'],p)
                zz=map_out(y,cert['output_physical_to_original'])
                assert y==map_in(zz,cert['output_physical_to_original'])
                z,zs=scalar(cert['decode'],zz)
                assert (z,es^ys^zs)==(t,s)
                route_stats[name]['independent_basis_checks']+=1
        selected=next((x for x in report['candidates'] if x['route']==report['selected']),None)
        cost=selected['total'] if selected else report['source']
        stats['selected_operations']+=cost['operations'];stats['selected_toffoli_like']+=cost['toffoli_like']
        stats['selected_local_width_reduced']+=selected is not None and selected['local_width']<n
        assert report['interface_width']==n and not report['full_circuit_verified'] and not report['competition_promotion']
    return {'mode':'synthetic_local_windows','seed':seed,'trials':trials,'portfolio':dict(stats),
            'routes':{k:dict(v) for k,v in route_stats.items()},'competition_promotion':False}
if __name__=='__main__':print(json.dumps(study(),sort_keys=True))
