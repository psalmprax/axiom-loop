"""Exact d3 single- and distinct-location double-fault census.

Directly inject every categorical Pauli outcome at p=1 into the actual
noiseless extraction circuit; compare exact detector signatures with Stim
location explanations. For the two-fault census, XOR of signatures is exact
because all gates are Clifford and noise is Pauli; locations on the same
depolarizing channel are mutually exclusive. Count weighted conditional
failure coefficients, not arbitrary event-pair independence.
"""
from __future__ import annotations
import argparse,hashlib,itertools,json,time
from pathlib import Path
from fractions import Fraction
import numpy as np
import stim,pymatching
from circuit_noise import circuit,sha,P
P_GATE={'X':stim.target_x,'Y':stim.target_y,'Z':stim.target_z}
def paulis(targets):
    return tuple(sorted((t.qubit_value,t.pauli_type) for t in targets))
def signature(terms):
    d=l=0
    for t in terms:
        if t.is_relative_detector_id():d^=1<<t.val
        elif t.is_logical_observable_id():assert t.val==0;l^=1
        else:raise ValueError('unsupported signature')
    return d,l

def census(b):
    started=time.perf_counter();c,locations=circuit(b,3);dem=c.detector_error_model(decompose_errors=True)
    assert c.num_detectors==24 and c.num_observables==1
    explain={}
    for e in c.explain_detector_error_model_errors():
        sig=signature([t.dem_target for t in e.dem_error_terms])
        for q in e.circuit_error_locations:
            assert len(q.stack_frames)==1 and q.flipped_measurement is None
            k=(q.stack_frames[0].instruction_offset,q.instruction_targets.target_range_start,paulis([p.gate_target for p in q.flipped_pauli_product]))
            assert k not in explain or explain[k]==sig
            explain[k]=sig
    events=[];loc=0;domain_counts={};zero=0;seen=set();direct_lanes=0
    for i,inst in enumerate(c):
        op=inst.name;q=[t.value for t in inst.targets_copy()]
        if op not in ('X_ERROR','Z_ERROR','DEPOLARIZE1','DEPOLARIZE2'):continue
        stride=2 if op=='DEPOLARIZE2' else 1;alphabet='IXYZ' if op.startswith('DEPOLARIZE') else op[0]
        if stride==2:opts=[x for x in itertools.product(alphabet,repeat=2) if x!=('I','I')]
        elif op=='DEPOLARIZE1':opts=[(x,) for x in 'XYZ']
        else:opts=[(op[0],)]
        domain=len(opts);pre=c[:i].without_noise();suf=c[i+1:].without_noise()
        for j in range(0,len(q),stride):
            domain_counts[domain]=domain_counts.get(domain,0)+1
            for alt in opts:
                targets=[P_GATE[p](v) for p,v in zip(alt,q[j:j+stride]) if p!='I']
                k=(i,j,paulis(targets));seen.add(k)
                injected=pre.copy();injected.append('E',targets,1);injected+=suf
                # Actual deterministic physical Pauli insertion; random gauge
                # measurements cannot change deterministic detector outcomes.
                ds,obs=injected.compile_detector_sampler(seed=2027010101+loc).sample(2,separate_observables=True,bit_packed=True)
                assert np.all(ds==ds[0]) and np.all(obs==obs[0])
                sig=(int.from_bytes(ds[0].tobytes(),'little'),int(obs[0,0]))
                assert sig==explain.get(k,(0,0)),(k,sig,explain.get(k))
                direct_lanes+=2;zero+=int(sig==(0,0));events.append((loc,domain,*sig))
            loc+=1
    assert set(explain)<=seen and len(events)==sum(k*v for k,v in domain_counts.items())
    ordinary=pymatching.Matching.from_detector_error_model(dem)
    correlated=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    def packed(ds):
        return np.ascontiguousarray(np.ascontiguousarray(ds,dtype='<u4').view(np.uint8).reshape(-1,4)[:,:3])
    a=np.array(events,dtype=np.uint32);ids=a[:,0];domains=a[:,1];dets=a[:,2];logical=a[:,3]
    def decode(ds):
        b=packed(ds)
        x=ordinary.decode_batch(b,bit_packed_shots=True,bit_packed_predictions=True)[:,0]
        y=correlated.decode_batch(b,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
        return x,y
    p0,p1=decode(dets);s0=p0!=logical;s1=p1!=logical
    totals={'single_alternatives':len(events),'single_ordinary_failed':int(s0.sum()),'single_correlated_failed':int(s1.sum()),
            'double_alternatives':0,'double_ordinary_failed':0,'double_correlated_failed':0,
            'double_ordinary_only_failed':0,'double_correlated_only_failed':0,
            'single_weighted_fail_coefficient_den225_ordinary':int((225//domains)[s0].sum()),
            'single_weighted_fail_coefficient_den225_correlated':int((225//domains)[s1].sum()),
            'double_weighted_fail_coefficient_den225_ordinary':0,'double_weighted_fail_coefficient_den225_correlated':0}
    # Cache decoder outputs for all unique syndrome combinations in one pass.
    # Enumerating every distinct-location pair remains exact; grouping changes
    # only computational work, not the physical categorical weights.
    keys=set(map(int,dets))
    for i in range(len(events)-1):
        m=ids[i+1:]!=ids[i];keys.update(map(int,dets[i]^dets[i+1:][m]))
    unique=np.array(sorted(keys),dtype=np.uint32);v0,v1=decode(unique)
    for i in range(len(events)-1):
        m=ids[i+1:]!=ids[i];ds=dets[i]^dets[i+1:][m];ls=logical[i]^logical[i+1:][m]
        index=np.searchsorted(unique,ds);assert np.array_equal(unique[index],ds)
        x=v0[index]!=ls;y=v1[index]!=ls;weights=225//(domains[i]*domains[i+1:][m])
        totals['double_alternatives']+=len(ds);totals['double_ordinary_failed']+=int(x.sum());totals['double_correlated_failed']+=int(y.sum())
        totals['double_ordinary_only_failed']+=int((x&~y).sum());totals['double_correlated_only_failed']+=int((y&~x).sum())
        totals['double_weighted_fail_coefficient_den225_ordinary']+=int(weights[x].sum());totals['double_weighted_fail_coefficient_den225_correlated']+=int(weights[y].sum())
    assert totals['double_alternatives']==(len(events)**2-sum(k*k*v for k,v in domain_counts.items()))//2
    # Every active location has total p; all alternatives equiprobable within.
    p=Fraction(1,1000);coeff={}
    remainder=1-sum(Fraction(mathc(loc,k))*p**k*(1-p)**(loc-k) for k in range(3))
    for key in ('ordinary','correlated'):
        s=Fraction(totals[f'single_weighted_fail_coefficient_den225_{key}'],225)
        t=Fraction(totals[f'double_weighted_fail_coefficient_den225_{key}'],225)
        known=s*p*(1-p)**(loc-1)+t*p*p*(1-p)**(loc-2)
        coeff[key]={'single_coefficient':str(s),'double_coefficient':str(t),'exact_known_failure_probability_float':float(known),'upper_with_all_ge3_failing_float':float(known+remainder)}
    return {'passed':True,'basis':b,'distance':3,'circuit_sha256':sha(c),'dem_sha256':sha(dem),'categorical_locations':loc,
            'domain_location_counts':{str(k):v for k,v in domain_counts.items()},'zero_signature_alternatives':zero,'direct_deterministic_injection_lanes':direct_lanes,
            'explained_nonzero_events':len(explain),'distinct_pair_syndromes_decoded':len(unique),'totals':totals,
            'probability_coefficients':coeff,'unmodeled_ge3_fault_probability_float':float(remainder),
            'event_sha256':hashlib.sha256(a.tobytes()).hexdigest(),'event_catalogue':events,'wall_seconds':time.perf_counter()-started,
            'scope':'exact all categorical single/double mechanisms of d3 gate-idle circuit; same-location depolarizing alternatives never combined; >=3 faults not decoded, conservative bound only'}

from math import comb as mathc
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();r=census(a.basis);a.out.write_text(json.dumps(r,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True))
