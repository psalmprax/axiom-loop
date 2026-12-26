"""Reproducible held-out synthetic nonlinear panel, no planted inverse pairs."""
from collections import Counter
import json,random,time
from axiom_loop.research.omega_nonlinear_campaign import *
from axiom_loop.research.omega_campaign import Campaign
from axiom_loop.quantum import synthesis
from apedp_dyn.quantum_invariants import Unsupported
from itertools import combinations,permutations

def panel(seed,n,count=96):
    rng=random.Random(seed);metrics=Counter();baseline=Campaign(policy='adaptive',edge_budget=500000);book=RuleBook()
    gs=[('X',i) for i in range(n)]+[('CX',i,j) for i,j in permutations(range(n),2)]+[('CCX',i,j,k) for k in range(n) for i,j in combinations([q for q in range(n) if q!=k],2)]+[('CZ',i,j) for i,j in combinations(range(n),2)]+[('CCZ',*q) for q in combinations(range(n),3)]
    elapsed=[0.0,0.0]
    for _ in range(count):
        ref=[]
        for i in range(rng.randint(8,16)):
            choices=[g for g in gs if not ref or g!=ref[-1]]
            ref.append(rng.choice(choices))
        a=tuple(ref);c=Circuit(tuple(range(n)),(),a)
        t=time.perf_counter();race=[synthesis.simplify(c).gates]
        # Existing affine graph search and deterministic quadratic/joint rank synthesis.
        report=baseline.run(c);race.append(Circuit.from_data(report['selected']).gates)
        try:
            inv,targets=synthesis.discovery(c)
            race.extend(synthesis.compile_update(c,inv,targets,method=method,pivot=pivot).gates for method in ('rank','joint') for pivot in (0,1,2))
        except (Unsupported,ValueError,ArithmeticError):pass
        b=min((x for x in race if exact(n,a,x).status=='EXACT'),key=cost);elapsed[0]+=time.perf_counter()-t
        t=time.perf_counter();r=optimize_block(a,book,Counter(),passes=3)
        # Compare whole-circuit synthesis as well as DP and retain strongest existing baseline.
        r=min((b,r,book.discover(n,a)),key=cost);elapsed[1]+=time.perf_counter()-t
        if exact(n,a,r).status!='EXACT':raise AssertionError("candidate")
        metrics['source_costed']+=cost(a)[0];metrics['baseline_costed']+=cost(b)[0];metrics['r2_costed']+=cost(r)[0]
        metrics['source_gates']+=len(a);metrics['baseline_gates']+=len(b);metrics['r2_gates']+=len(r)
        metrics['strict_costed_wins']+=int(cost(r)[0]<cost(b)[0]);metrics['strict_lex_wins']+=int(cost(r)<cost(b))
        metrics['basis_checks']+=1<<n
    return dict(seed=seed,width=n,cases=count,metrics=dict(metrics),baseline_seconds=elapsed[0],r2_seconds=elapsed[1],memory_rules=len(book.rules),search=dict(book.stats))
if __name__=='__main__':print(json.dumps([panel(65019,3),panel(89173,4)],sort_keys=True))
