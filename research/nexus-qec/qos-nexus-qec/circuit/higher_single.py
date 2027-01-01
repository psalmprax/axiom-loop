"""Complete nonzero single-fault explanation audit for larger surface memories.
Independent deterministic injections of a fixed random subset check the
location mapping. Zero-signature faults are omitted by the Stim explanation
API, but included in total physical alternatives and are decoded by zero
syndrome. No double-fault guarantee or 10M union bound.
"""
import argparse,hashlib,json,random,time
from pathlib import Path
import numpy as np
import pymatching
from circuit_noise import circuit,sha
from fault_census import signature,paulis

def run(b,d):
    t=time.perf_counter();c,loc=circuit(b,d);num=c.num_detectors;eb=(num+7)//8
    total=loc['gate_2q_locations']*15+(loc['gate_1q_locations']+loc['idle_tick_locations'])*3+loc['reset_locations']+loc['readout_locations']
    expl=c.explain_detector_error_model_errors();ds=[];obs=[];counts=[];amb={};seen=set();samples=[];dig=hashlib.sha256()
    for e in expl:
        sig=signature([q.dem_target for q in e.dem_error_terms]);x,l=sig
        ds.append(x.to_bytes(eb,'little'));obs.append(l);counts.append(len(e.circuit_error_locations));amb.setdefault(x,set()).add(l)
        for q in e.circuit_error_locations:
            assert len(q.stack_frames)==1 and q.flipped_measurement is None
            i=q.stack_frames[0].instruction_offset
            k=(i,q.instruction_targets.target_range_start,paulis([p.gate_target for p in q.flipped_pauli_product]))
            assert k not in seen;seen.add(k)
            dig.update(repr((k,x,l)).encode())
            # Retain deterministically selected small subset of actual locations.
            if int.from_bytes(hashlib.sha256(repr(k).encode()).digest()[:2],'little')%100==0:samples.append((q,sig))
    a=np.frombuffer(b''.join(ds),dtype=np.uint8).reshape(-1,eb);v=np.array(obs);k=np.array(counts)
    dem=c.detector_error_model(decompose_errors=True);p=pymatching.Matching.from_detector_error_model(dem);q=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    x=p.decode_batch(a,bit_packed_shots=True,bit_packed_predictions=True)[:,0]
    y=q.decode_batch(a,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    assert len(seen)==k.sum()<=total
    z=np.zeros((1,eb),np.uint8)
    assert p.decode_batch(z,bit_packed_shots=True,bit_packed_predictions=True)[0,0]==0
    assert q.decode_batch(z,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[0,0]==0
    # Actual deterministic physical injection from each declared basis/distance.
    rng=random.Random(20270101202001+d+(100 if b=='z' else 0));samples=rng.sample(samples,min(32,len(samples)))
    for i,(e,sig) in enumerate(samples):
        j=e.stack_frames[0].instruction_offset
        injected=c[:j].without_noise();injected.append('E',[p.gate_target for p in e.flipped_pauli_product],1);injected+=c[j+1:].without_noise()
        s,o=injected.compile_detector_sampler(seed=20270101202001+i).sample(2,separate_observables=True,bit_packed=True)
        assert np.all(s==s[0]) and np.all(o==o[0])
        assert (int.from_bytes(s[0].tobytes(),'little'),int(o[0,0]))==sig
    return {'passed':True,'basis':b,'distance':d,'total_categorical_single_alternatives':total,'nonzero_signature_single_alternatives':int(k.sum()),
            'zero_signature_alternatives_inferred':total-int(k.sum()),'unique_nonzero_signatures':len(expl),'ambiguous_syndromes':sum(len(v)>1 for v in amb.values()),
            'ordinary_failed_single_alternatives':int(k[x!=v].sum()),'correlated_failed_single_alternatives':int(k[y!=v].sum()),
            'direct_injection_alternatives':len(samples),'direct_injection_lanes':2*len(samples),'signature_locations_sha256':dig.hexdigest(),
            'circuit_sha256':sha(c),'dem_sha256':sha(dem),'wall_seconds':time.perf_counter()-t}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 rows=[]
 for d in (5,7,9,13):
  for b in 'xz':
   r=run(b,d);rows.append(r);print(json.dumps(r),flush=True);a.out.write_text(json.dumps({'scope':__doc__,'rows':rows},sort_keys=True,indent=2))
