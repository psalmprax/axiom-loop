"""Experimental d5 actual GTC order2 with correlated fallback; full fault shots.
No exact physical-order posterior claim for larger codes (zero-signature fault
outcomes are marginalized by GTC). Frozen source pins as d3 adapter.
"""
from pathlib import Path
import argparse,hashlib,json,time
from collections import defaultdict
import numpy as np
import pymatching
from scipy.stats import beta,binomtest
from circuit_noise import circuit,sha
from fault_census import signature,paulis
from order2_adapter import load_gtc,COMMIT,PINS

def run(b,shots):
    t=time.perf_counter();c,locations=circuit(b,5);dem=c.detector_error_model(decompose_errors=True);width=c.num_detectors
    loc=[];keys={};domains=[]
    for i,inst in enumerate(c):
        op=inst.name
        if op not in ('X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'):continue
        stride=2 if op=='DEPOLARIZE2' else 1;d=15 if stride==2 else 3 if op=='DEPOLARIZE1' else 1
        for j in range(0,len(inst.targets_copy()),stride):
            keys[i,j]=len(loc);loc.append(defaultdict(int));domains.append(d)
    seen=set()
    for e in c.explain_detector_error_model_errors():
        sig=signature([t.dem_target for t in e.dem_error_terms])
        for q in e.circuit_error_locations:
            assert len(q.stack_frames)==1 and q.flipped_measurement is None
            k=(q.stack_frames[0].instruction_offset,q.instruction_targets.target_range_start);j=int(keys[k])
            alt=(j,paulis([p.gate_target for p in q.flipped_pauli_product]));assert alt not in seen;seen.add(alt)
            loc[j][sig]+=1
    for i,alts in enumerate(loc):
        missing=domains[i]-sum(alts.values());assert missing>=0
        if missing:alts[0,0]+=missing
    weights=[{k:.001*n/d for k,n in a.items()} for a,d in zip(loc,domains)]
    gtc=load_gtc().CategoricalOrderDecoder(width,1,weights,order=2)
    corr=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    seed=20270101210401+(100 if b=='z' else 0);sampler=c.compile_detector_sampler(seed=seed)
    cache={};counts={'correlated':0,'gtc_order2':0,'correlated_only_failure':0,'gtc_only_failure':0,'fallback':0,'unique_queries':0}
    h=hashlib.sha256();o=hashlib.sha256();p0h=hashlib.sha256();p1h=hashlib.sha256();times=[0,0]
    for i in range(0,shots,4096):
        ds,obs=sampler.sample(min(4096,shots-i),separate_observables=True,bit_packed=True);h.update(ds.tobytes());o.update(obs.tobytes())
        t0=time.perf_counter_ns();p0=corr.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0];times[0]+=time.perf_counter_ns()-t0
        t0=time.perf_counter_ns();k,inv=np.unique(ds,axis=0,return_inverse=True)
        a=[]
        for row in k:
            d=int.from_bytes(row.tobytes(),'little')
            if d not in cache:
                v,confidence,paths,checks,status=gtc.decode(d);cache[d]=v if status==0 else 255
            a.append(cache[d])
        pred=np.asarray(a,np.uint8)[inv];counts['fallback']+=int((pred==255).sum());p1=np.where(pred==255,p0,pred);times[1]+=time.perf_counter_ns()-t0
        x=p0!=obs[:,0];y=p1!=obs[:,0]
        counts['correlated']+=int(x.sum());counts['gtc_order2']+=int(y.sum());counts['correlated_only_failure']+=int((x&~y).sum());counts['gtc_only_failure']+=int((y&~x).sum())
        p0h.update(p0.tobytes());p1h.update(p1.tobytes())
    gtc.close();counts['unique_queries']=len(cache)
    a=counts['correlated_only_failure'];z=counts['gtc_only_failure']
    return {'passed':True,'scope':__doc__,'basis':b,'distance':5,'shots':shots,'seed':seed,'circuit_sha256':sha(c),'physical_locations':len(loc),
            'gtc_commit':COMMIT,'gtc_source_pins':PINS,'counts':counts,'paired_one_sided_pvalue':float(binomtest(a,a+z,p=.5,alternative='greater').pvalue) if a+z else 1.,
            'upper_each_alpha_0.0125':{k:float(beta.ppf(1-.0125,counts[k]+1,shots-counts[k])) for k in ('correlated','gtc_order2')},
            'syndrome_sha256':h.hexdigest(),'actual_sha256':o.hexdigest(),'correlated_prediction_sha256':p0h.hexdigest(),'gtc_prediction_sha256':p1h.hexdigest(),
            'correlated_decode_ns':times[0],'gtc_lookup_decode_ns':times[1],'wall_seconds':time.perf_counter()-t}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--shots',type=int,default=200000);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();r=run(a.basis,a.shots);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
