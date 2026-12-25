"""Matched original 600-window panel plus independent seeded confirmation."""
from collections import Counter
import json, random
from scripts.artcog_ac07_portfolio import ROUTES
from axiom_loop.quantum.resource_portfolio import evaluate_local_portfolio
from axiom_loop.quantum.verified_resource_portfolio import evaluate_verified_portfolio

def study(seed,trials=600):
    rng=random.Random(seed);stats=Counter();routes=Counter()
    for _ in range(trials):
        n=rng.randrange(2,8);piv=rng.sample(range(n),rng.randrange(n));free=[q for q in range(n) if q not in piv]
        rows=[(1<<p)|sum(1<<q for q in free if rng.randrange(2))|(rng.randrange(2)<<n) for p in piv]
        source=[]
        for _ in range(rng.randrange(5,20)):
            op,k=rng.choice([('X',1),('CX',2),('SWAP',2),('CCX',3),('NEG',0),('Z',1),('CZ',2),('CCZ',3)])
            if k<=n:source.append((op,tuple(rng.sample(range(n),k)),None,None))
        old=evaluate_local_portfolio(n,rows,source,ROUTES)
        selection=next((x for x in old['candidates'] if x['route']==old['selected']),None)
        previous=selection['total'] if selection else old['source']
        report=evaluate_verified_portfolio(n,rows,source,ROUTES)
        for label,cost in [('source',report['source']),('previous',previous),('new',report['selected_cost'])]:
            for k in ('operations','toffoli_like'):stats[f'{label}_{k}']+=cost[k]
        for c in report['candidates']:stats['basis_checks']+=c['basis_assignments']
        stats['rejected_routes']+=len(report['rejected']);routes[report['selected']]+=1
        stats['selected_local_width_reduced']+=report['selected_local_width']<n
        assert report['interface_width']==n and not report['full_circuit_verified'] and not report['competition_promotion']
    return dict(seed=seed,trials=trials,metrics=dict(stats),selected=dict(routes))
if __name__=='__main__':print(json.dumps(dict(panels=[study(20261225),study(19076843)],competition_promotion=False),sort_keys=True))
