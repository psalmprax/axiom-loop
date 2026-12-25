"""Actual DQI-derived 12-bit bilinear kernel: exact proof and schedule search.

This is the nonlinear part of R20 A's invariant, not the whole affine
invariant or complete decoder. The independent certificate first enforces
the register typing that guarantees degree <=2, then tests all square-free
basis monomials of degree <=2 (all 667 assignments).
"""
import argparse,json,hashlib,time,random
from pathlib import Path
from axiom_gtc.gf2_schedule import schedule,direct
from scientia_x.quantum_basis import order_neighbours
from apedp_dyn.quantum_invariants import discover
from .model import Circuit,resources
from .verify import evaluate
from .controller import atomic

def tensor_from_invariants(p):
    rows=[x for x in p if len(x['p'])>1]
    if len(rows)!=12:raise ValueError("expected 12 quadratic invariants")
    tensor=[[0]*12 for _ in range(12)]
    for k,row in enumerate(rows):
        for m in row['p']:
            if len(m)==2:
                a,b=m
                if not 48<=a<60 or not 60<=b<72:raise ValueError("incorrect control ranges")
                tensor[a-48][b-60]^=1<<k
            elif len(m)>2:raise ValueError("not bilinear")
    return tensor,[x['q'] for x in rows]

def typed_certificate(c,tensor):
    n=len(tensor)
    if c.wires!=tuple(range(3*n)) or c.clean:raise ValueError("bad kernel layout")
    for g in c.gates:
        op,*q=g
        if op=='CX' and q[0]//n==q[1]//n:continue
        if op=='CCX' and q[0]//n==0 and q[1]//n==1 and q[2]//n==2:continue
        raise ValueError("gate outside degree-two certificate domain")
    # Independent scalar basis evaluation; polynomial of degree ≤2 on all wires.
    N=3*n;points=[0]+[1<<i for i in range(N)]+[(1<<i)|(1<<j) for i in range(N) for j in range(i+1,N)]
    mask=(1<<n)-1
    for p in points:
        a=p&mask;b=p>>n&mask;t=p>>(2*n)&mask
        for i in range(n):
            for j in range(n):
                if a>>i&1 and b>>j&1:t^=tensor[i][j]
        want=a|(b<<n)|(t<<(2*n));got,scratch,phase=evaluate(c,p)
        x=sum(v<<w for w,v in got)
        if x!=want or scratch or phase:raise ArithmeticError(dict(input=p,expected=want,actual=x,phase=phase))
    return dict(status='EXACT_TYPED_DEGREE_TWO',basis_assignments=len(points),phase_zero=True,arbitrary_target=True,degree_bound=2,circuit=c.id)

def run(field,relations,out,*,budget=128):
    st=time.perf_counter();field=Path(field);relations=Path(relations);data=json.loads(field.read_text())
    T,pivots=tensor_from_invariants(json.loads(relations.read_text()))
    if pivots!=data['pivots']:raise ValueError("field mapping mismatch")
    terms=data['terms'];n=12
    ref=Circuit(tuple(range(36)),(),direct(terms,n));rc=typed_certificate(ref,T)
    # APEDP symbolic recovery as a second check from the supplied source terms.
    inv=discover(ref.wires,ref.clean,ref.gates,max_inputs=36,max_product_work=4_000_000)
    if any(p for w,p in inv.deltas if w<24):raise ArithmeticError("control corruption")
    if len(terms)!=42:raise ValueError("unexpected source factor count")
    search=[];best=ref;best_order=tuple(range(len(terms)))
    def trial(order,greedy,seed):
        nonlocal best,best_order
        g,o=schedule(terms,n,order,greedy=greedy,tie_seed=seed);c=Circuit(ref.wires,(),g);r=resources(c)
        search.append(dict(order=o,greedy=greedy,seed=seed,resources=r))
        # Fixed width/Toffoli; optimize actual instructions then depth.
        if (len(c.gates),r['dependency_depth'])<(len(best.gates),resources(best)['dependency_depth']):
            best,best_order=c,o
    for seed in range(min(16,budget)):
        trial(None,True,seed)
    for k in range(len(search),budget):
        mutations=list(order_neighbours(best_order,9000+k,5))
        trial(mutations[0] if mutations else best_order,False,k)
    cert=typed_certificate(best,T)
    data=dict(scope='DQI R20 A-invariant quadratic component only',field_sha256=hashlib.sha256(field.read_bytes()).hexdigest(),
      relation_sha256=hashlib.sha256(relations.read_bytes()).hexdigest(),source_terms=len(terms),reference=ref.data(),reference_resources=resources(ref),reference_certificate=rc,
      best=best.data(),best_resources=resources(best),best_order=best_order,best_certificate=cert,attempts=len(search),search=search,seconds=time.perf_counter()-st)
    atomic(out,data)
    print(json.dumps({k:v for k,v in data.items() if k not in ('best','reference','search','best_order')},indent=2),flush=True)
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('field');p.add_argument('relations');p.add_argument('output');p.add_argument('--budget',type=int,default=128)
    a=p.parse_args();run(a.field,a.relations,a.output,budget=a.budget)
