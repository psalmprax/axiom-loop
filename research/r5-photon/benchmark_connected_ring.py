"""Frozen connected-ring benchmark; first independent-block receipt unchanged."""
import hashlib, json, random, statistics, time, tracemalloc
from pathlib import Path
from connected_ring import *
from photon import components, compositions, polynomial

def measure(f):
    elapsed=[]
    for _ in range(3):
        pair_coef.cache_clear()
        t=time.perf_counter(); result=f(); elapsed.append(time.perf_counter()-t)
    pair_coef.cache_clear()
    tracemalloc.start()
    result=f(); _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    return result,{"seconds":elapsed,"median_seconds":statistics.median(elapsed),"peak_python_bytes":peak}

def panel(r,seed,count=512):
    rg=random.Random(seed)
    qlist=[]
    for _ in range(count//2):
        x=[rg.choice([j for j,c in enumerate(local) if c]) for local in r.local]
        q=[0]*(2*r.n)
        for i in range(r.n):
            j=(i+1)%r.n; k=r.totals[i]-x[i]+x[j]
            q[2*i+1]=rg.choice([v for v in range(k+1) if pair_coef(r.second,r.totals[i]-x[i],x[j],v)]);q[2*j]=k-q[2*i+1]
        qlist.append(tuple(q))
    for _ in range(count//2):
        q=[0]*(2*r.n)
        for _ in range(sum(r.inputs)):q[rg.randrange(len(q))]+=1
        qlist.append(tuple(q))
    return qlist

def run(n,seed):
    inputs=(1,1)*n; r=Ring(inputs); matrix=r.full_transfer()
    queries=panel(r,seed)
    assert len(components(matrix))==1
    def contracted():
        f=Ring(inputs)
        return [f.coefficient(q) for q in queries]
    def global_():
        g=polynomial(matrix,inputs)
        return g,[g.get(q,0) for q in queries]
    c,ct=measure(contracted)
    (g,v),gt=measure(global_)
    assert c==v
    assert all(r.coefficient(q)==a for q,a in g.items())
    # Since both expansions have mass 1 by the same orthogonal-layer identity,
    # exact matched support exhausting all probability mass certifies no extras.
    mass=sum(Fraction(a*a*occupation_factor(q),r.denominator) for q,a in g.items())
    assert mass==1
    t=time.perf_counter(); lookup=[g.get(q,0) for q in queries]; lookup_seconds=time.perf_counter()-t
    assert lookup==c
    return {"modes":2*n,"photons":sum(inputs),"connected_components":1,"query_seed":seed,
            "query_count":len(queries),"query_nonzero":sum(bool(a) for a in c),
            "complete_global_nonzero_coefficient_checks":len(g),"exact_reference_mass":str(mass),
            "boundary_trial_limit":min(r.totals)+1,
            "factorized_setup_and_queries":ct,"global_build_and_queries":gt,
            "global_prebuilt_lookup_seconds":lookup_seconds,
            "time_ratio":gt["median_seconds"]/ct["median_seconds"],"python_peak_ratio":gt["peak_python_bytes"]/ct["peak_python_bytes"]}

def main():
    report={"scope":"connected two-layer ring, exact integer coefficients, queries only; no general arbitrary optical circuit compression",
        "prior_receipt_sha256":hashlib.sha256(Path("receipt.json").read_bytes()).hexdigest(),
        "source_sha256":{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ("photon.py","connected_ring.py","benchmark_connected_ring.py","test_connected_ring.py")}}
    report["cases"]=[run(n,20261227+n) for n in (4,5,6,7)]
    r=Ring((1,0)*3)
    interference=[]
    for q in compositions(3,6):
        paths=r.contributions(q)
        if len(paths)>1:
            interference.append({"output":q,"paths":paths,"coefficient":r.coefficient(q),
                "coherent_squared":r.coefficient(q)**2,"incoherent_squared":sum(v*v for _,v in paths)})
    report["interference_examples"]=interference
    r=Ring((1,1)*32)
    assert len(components(r.full_transfer()))==1
    q=panel(r,20261290)
    def larger_queries():
        f=Ring((1,1)*32)
        return [f.coefficient(x) for x in q]
    values,t=measure(larger_queries)
    # Larger panel intentionally not baseline materialized.
    report["larger"]={"modes":64,"photons":64,"connected_components":1,"queries":len(q),"nonzero":sum(bool(a) for a in values),
        "boundary_trial_limit":min(r.totals)+1,"setup_and_queries":t,
        "query_value_sha256":hashlib.sha256(json.dumps(values).encode()).hexdigest(),"global_baseline":"not run; no measured ratio nor complete support count"}
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
