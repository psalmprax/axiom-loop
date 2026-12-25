import json
from pathlib import Path
import numpy as np
from axiom_gtc.state_ensemble import optimize,ensemble_metrics
from apedp_dyn.ensemble_certificate import verify_ensembles
rng=np.random.default_rng(20261225)
def density(d,r):
    a=rng.normal(size=(d,r))+1j*rng.normal(size=(d,r));a=a@a.conj().T
    return a/np.trace(a)
def stats(rows):
    return dict(cases=len(rows),max_reconstruction_error=max(r['optimized']['reconstruction_error'] for r in rows),
      mean_baseline_gap=float(np.mean([r['baseline']['upper_gap'] for r in rows])),
      mean_optimized_gap=float(np.mean([r['optimized']['upper_gap'] for r in rows])),
      max_optimized_gap=max(r['optimized']['upper_gap'] for r in rows),
      max_overlap_deviation=max(r['optimized']['max_overlap_deviation'] for r in rows),
      average_success_improvement=float(np.mean([r['optimized']['success_with_information']-r['optimized']['success_without_information'] for r in rows])),
      max_independent_distance_discrepancy=max(abs(r['independent']['distance']-r['optimized']['average_trace_distance']) for r in rows),
      better_ensemble_count=sum(r['optimized']['upper_gap']<r['baseline']['upper_gap']-1e-12 for r in rows))
out={}
for d,ra,rb,count in [(2,2,2,128),(4,1,4,64),(8,1,8,32),(3,3,3,24),(4,4,4,24),(8,8,8,12)]:
    rows=[]
    for k in range(count):
        rho,sigma=density(d,ra),density(d,rb);a,b,rep=optimize(rho,sigma,seed=k,sweeps=32)
        assert rep['optimized']['reconstruction_error']<1e-10,rep
        assert rep['optimized']['upper_gap']>=-1e-10,rep
        rep['independent']=verify_ensembles(rho,sigma,a,b);rows.append(rep)
    key=f'd{d}-r{ra}-{rb}';out[key]=dict(summary=stats(rows),details=rows)
    print(key,out[key]['summary'],flush=True)
# Common 2D support embedded in 8D, and degenerate/parallel Bloch cases
rows=[]
for k in range(32):
    u,_=np.linalg.qr(rng.normal(size=(8,2))+1j*rng.normal(size=(8,2)))
    rho=u@density(2,2)@u.conj().T;sigma=u@density(2,2)@u.conj().T
    a,b,rep=optimize(rho,sigma);rep['independent']=verify_ensembles(rho,sigma,a,b);rows.append(rep)
out['common-rank2-in-8d']=dict(summary=stats(rows),details=rows)
print('common rank2',out['common-rank2-in-8d']['summary'],flush=True)
Path('r23/state-decomposition.json').write_text(json.dumps(out,indent=2))
