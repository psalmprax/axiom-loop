"""Frozen algorithm replay over new source fixtures, not used to fit search."""
import argparse,json,random,time,hashlib
from pathlib import Path
from itertools import combinations
from axiom_loop.quantum import reversible_designer as d
from apedp_dyn import vqc_batch_verifier
SEED=80623917

def cases():
    rng=random.Random(SEED)
    for n,r in ((5,2),(6,3),(7,3),(8,4)):
        for variant in range(2):
            P=[('CX',*rng.sample(range(n),2)) for _ in range(2*n)];g=[];terms=list(combinations(range(r),2));rng.shuffle(terms)
            for i,j in terms:
                # Independently constructed meaningful commuting target-vector
                # updates. Different target coordinate frames for each product.
                for _ in range(2):
                    T=list(range(r,n));Q=[('CX',*rng.sample(T,2)) for _ in range(3)];t=rng.choice(T)
                    g+=P+Q+[('CCX',i,j,t)]+Q[::-1]+P[::-1]
            yield f'hidden-invariant-quadratic-{n}-{variant}',n,g
    for n in (6,7,8):
        P=[('CX',*rng.sample(range(n),2)) for _ in range(n)];g=[]
        # Explicit independent cubic toggle commutator with distinct dirty
        # wires; no proposer monomial helper used to create fixture.
        for target in range(3,n-1):
            b=n-1;A=('CCX',0,1,b);B=('CCX',2,b,target);g+=P+[A,B,A,B]+P[::-1]
        yield f'hidden-invariant-cubic-{n}',n,g
    for n in (4,5,6,7,8):
        g=[]
        for i in range(4*n):
            op=rng.choice(['X','CX','CCX','SWAP']);g.append((op,*rng.sample(range(n),{'X':1,'CX':2,'CCX':3,'SWAP':2}[op])))
        yield f'generic-mixed-{n}',n,g
    for n in (4,6,8):
        g=[('CX',*rng.sample(range(n),2)) for _ in range(5*n)];yield f'generic-linear-{n}',n,g
    for name,g in [('empty',[]),('single-X',[('X',0)]),('single-CX',[('CX',0,1)]),('single-CCX',[('CCX',0,1,2)])]:yield name,3,g

def run():
    rows=[]
    for name,n,g in cases():
        t=time.perf_counter_ns();r=d.synthesize(n,g);elapsed=time.perf_counter_ns()-t;r['name']=name;r['elapsed_ns']=elapsed;rows.append(r)
        print(name,r['status'],r['degree'],r['control_rank'],r['baseline_metrics']['weighted_cost'],r['selected_metrics']['weighted_cost'],r['baseline_metrics']['ccx'],r['selected_metrics']['ccx'],flush=True)
    return {'seed':SEED,'source_sha256':hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest(),'verifier_sha256':hashlib.sha256(Path(vqc_batch_verifier.__file__).read_bytes()).hexdigest(),'scope':'exact phase-free reversible compiler; source fixtures generated after frozen algorithm; not global optimality','rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();a.out.write_text(json.dumps(run(),indent=2,sort_keys=True)+'\n')
