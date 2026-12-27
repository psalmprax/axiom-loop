import hashlib, json, statistics, time, tracemalloc
from pathlib import Path
from photon import *

def measure(fn):
    times=[]
    for _ in range(3):
        t=time.perf_counter(); result=fn(); times.append(time.perf_counter()-t)
    tracemalloc.start()
    result=fn()
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, {"seconds":times,"median_seconds":statistics.median(times),"peak_python_bytes":peak}

def main():
    report={"scope":"ideal passive linear optical transformations only; exact integer coefficients, real-integer rational probabilities; complex floating tests", "source_sha256":{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ("photon.py","benchmark.py","test_photon.py")}}
    cases=[]
    for n in (4,8,12,16,24,32,64):
        a=hadamard_pairs(n); inp=(1,1)*n
        f, ft=measure(lambda:Factorized(a,inp))
        q0=(2,0)*n; q1=(0,2)*n
        m={"modes":2*n,"photons":2*n,"support":f.support_size,"unique_stored_coefficients":f.stored_coefficients,"factorized":ft,"exact_probability":str(f.exact_probability(q0)), "exact_mass":str(f.exact_mass()), "query_checks":(f.exact_probability(q0)==Fraction(1,2**n) and f.exact_probability(q1)==Fraction(1,2**n) and f.coefficient((2,0)*(n-1)+(1,1))==0)}
        if n<=12:
            g, gt=measure(lambda:polynomial(a,inp))
            assert len(g)==f.support_size
            assert all(f.coefficient(q)==c for q,c in g.items())
            m.update(global_sparse=gt, full_coefficient_agreement=len(g), coefficient_ratio=len(g)/f.stored_coefficients, time_ratio=gt["median_seconds"]/ft["median_seconds"], python_peak_ratio=gt["peak_python_bytes"]/ft["peak_python_bytes"])
        else:
            m["global_sparse"]="not run; analytic support only, not a measured speedup"
        cases.append(m)
    report["structured"]=cases
    # Connected integer Walsh-like transfer; no cache split, exact probabilities
    a=((1,1,1,1),(1,-1,1,-1),(1,1,-1,-1),(1,-1,-1,1))
    inp=(1,1,1,1); f=Factorized(a,inp)
    checks=0; maxerr=0; total=Fraction(0)
    for q in compositions(4,4):
        p=f.exact_probability(q); total+=p; checks+=1
        maxerr=max(maxerr,abs(float(p)-direct_probability(a,inp,q)))
    assert total==1 and maxerr<1e-12
    report["connected_control"]={"blocks":len(f.blocks),"support":f.support_size,"stored_coefficients":f.stored_coefficients,"permutation_reference_checks":checks,"maximum_probability_error":maxerr,"exact_probability_mass":str(total)}
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
