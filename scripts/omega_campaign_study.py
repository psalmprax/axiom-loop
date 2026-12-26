"""Matched bounded campaign: deterministic baseline, adaptive exact search,
transfer, independent falsification, and restart semantics."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json,random,time
from axiom_loop.research.omega_campaign import Campaign,Journal,design_probe,costs
from axiom_loop.quantum.model import Circuit
from axiom_loop.quantum.verify import certify

def cases(seed,count=96):
    rng=random.Random(seed)
    for i in range(count):
        n=3+i%2;g=[]
        for _ in range(rng.randrange(5,18)):
            a,b=rng.sample(range(n),2);g.append(('CX',a,b))
        if i%3==0:g.append(('Z',rng.randrange(n)))
        if i%5==0:g.append(('X',rng.randrange(n)))
        if i%11==0:g.extend([('CCX',0,1,2)]*2)
        yield Circuit(tuple(range(n)),(),tuple(g))

def panel(seed):
    source=list(cases(seed));arms={}
    for policy in ('gaussian','adaptive'):
        c=Campaign(policy=policy);stats=Counter();s=time.perf_counter_ns()
        for ref in source:
            r=c.run(ref);best=Circuit.from_data(r['selected']);cert=certify(ref,best,max_inputs=4)
            if cert.status!='EXACT':raise RuntimeError('independent certificate failed')
            stats['exact_cases']+=1;stats['basis_checks']+=cert.assignments;stats['source_cnot_equiv']+=r['source_cost'][2];stats['selected_cnot_equiv']+=r['selected_cost'][2];stats['source_toffoli']+=r['source_cost'][1];stats['selected_toffoli']+=r['selected_cost'][1];stats['source_gates']+=r['source_cost'][3];stats['selected_gates']+=r['selected_cost'][3];stats['changed']+=ref.id!=best.id;stats['route_'+r['route']]+=1
        arms[policy]={'metrics':dict(stats),'edge_work':c.edge_work,'graph_proofs':c.graphs,'elapsed_ns':time.perf_counter_ns()-s}
    return dict(seed=seed,arms=arms)

def main():
    a,b=panel(20261225),panel(7819204);failures=[]
    for n in (3,4):
        r=Circuit(tuple(range(n)),(),(('CZ',0,1),));v=Campaign().run(r);failures.append(dict(width=n,verdict=v['claim_verdict'],experiment=v['experiment_design']))
    ref=Circuit((0,1,2,3),(),(('CX',0,1),('CX',1,2),('CX',2,3),('CX',0,1),('CX',1,2),('CX',3,2)))
    with TemporaryDirectory() as d:
        p=Path(d)/'journal.json';first=Campaign(journal=Journal(p)).run(ref)
        resumed=Journal(p);second=Campaign(edge_budget=0,journal=resumed).run(Circuit(ref.wires,(),ref.gates+(('X',0),)))
        transfer=dict(first=first['route'],second=second['route'],replayed_events=len(Journal(p).events),second_edge_work=0,source_cost=second['source_cost'],selected_cost=second['selected_cost'])
    print(json.dumps(dict(panels=[a,b],negative_controls=failures,transfer=transfer,external_competition_verified=False),sort_keys=True))
if __name__=='__main__':main()
