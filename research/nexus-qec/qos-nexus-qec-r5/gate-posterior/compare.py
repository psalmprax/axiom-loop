"""Fresh matched two-patch circuit comparison via sealed R5 exact posterior API."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.stats import binomtest,beta
from bell import build,noisy,decoder
from api import decode_circuit
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compare(b,shots):
    c,_=noisy(build(3,b,True));seed=20270105110000+(b=='z')
    sampler=c.compile_detector_sampler(seed=seed)
    ds,obs=sampler.sample(shots,separate_observables=True,bit_packed=True);obs=obs[:,0]
    m,dem,lookup,census,info=decoder(c)
    t=time.perf_counter_ns()
    corr=m.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    hybrid=corr.copy()
    for i,k in enumerate(ds):
        v=lookup.get(k.tobytes())
        if v is not None:hybrid[i]=v
    hybrid_ns=time.perf_counter_ns()-t
    t=time.perf_counter_ns()
    try:out=decode_circuit(c,ds,seed=seed+100)
    except (ValueError,AssertionError) as e:
        return dict(basis=b,shots=shots,seed=seed,passed=False,reason=repr(e),detectors=c.num_detectors)
    posterior_ns=time.perf_counter_ns()-t
    assert np.array_equal(corr,out['correlated'])
    p={'correlated':corr,'single_lookup_hybrid':hybrid,'order2':out['order2'],'order3':out['order3']}
    fails={k:int(np.sum(v!=obs)) for k,v in p.items()}
    paired={}
    for new in ('order2','order3'):
        for old in ('correlated','single_lookup_hybrid','order2'):
            if new==old:continue
            base=p[old]!=obs;candidate=p[new]!=obs
            a=int((base&~candidate).sum());z=int((~base&candidate).sum())
            paired[new+'_vs_'+old]=dict(baseline_only_failure=a,candidate_only_failure=z,one_sided_p=float(binomtest(a,a+z,.5,alternative='greater').pvalue) if a+z else 1.)
    return dict(passed=True,basis=b,shots=shots,seed=seed,detectors=c.num_detectors,failures=fails,paired=paired,catalogue=out['catalogue'],stats=out['stats'],unique_syndromes=out['unique_syndromes'],circuit_sha256=hashlib.sha256(str(c).encode()).hexdigest(),syndrome_sha256=hashlib.sha256(ds.tobytes()).hexdigest(),observable_sha256=hashlib.sha256(obs.tobytes()).hexdigest(),prediction_sha256={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in p.items()},hybrid_ns=hybrid_ns,posterior_ns=posterior_ns)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--shots',type=int,default=100000);x=a.parse_args();rows=[]
    for b in 'xz':
        r=compare(b,x.shots);rows.append(r);print(b,r.get('failures',r.get('reason')),flush=True)
        x.out.write_text(json.dumps(dict(campaign_id=json.loads((ROOT/'qos-nexus-qec-r5/campaign.json').read_text())['problem_id'],source_pins={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'qos-nexus-qec-r5/gate/receipt.json',ROOT/'qos-nexus-qec-r5/decoder/receipt.json',ROOT/'qos-nexus-qec-r5/decoder/api.py',ROOT/'qos-nexus-qec-r5/decoder/order3')},scope='native-basis d3 transversal two-patch Bell readout, full physical categorical p=.001. Order2/3 are exact truncated posteriors, fallback correlated matching. Not general gate fault tolerance.',rows=rows),indent=2)+'\n')
