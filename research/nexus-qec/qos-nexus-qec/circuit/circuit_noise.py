"""Actual circuit-level surface-memory QEC, matched ordinary/correlated MWPM.

All rates below are synthetic independent location probabilities, not hardware
noise/reliability. Full 10M simultaneous union target is not established by
finite shots on individual memory blocks.
"""
from __future__ import annotations
import argparse,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
import stim,pymatching
from scipy.stats import beta,binomtest

P=0.001
SEED=20270101180147
# Predeclared 12 panels: 2 pheno comparison + 10 full gate/idle rows.
PLAN=[(profile,b,d,n) for profile,ds in [('phenomenological',[(13,20000)]),('gate-idle',[(3,200000),(5,200000),(7,100000),(9,40000),(13,20000)])] for b in ('x','z') for d,n in ds]
ALPHA=.05/(2*len(PLAN))
PAIRED_ALPHA=.05/len(PLAN)
def sha(x):return hashlib.sha256(str(x).encode()).hexdigest()
def phenom(b,d,p=P):
    c=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d,
        before_round_data_depolarization=p,before_measure_flip_probability=p)
    return stim.Circuit('\n'.join(s.replace('DEPOLARIZE1','X_ERROR')+'\n'+s.replace('DEPOLARIZE1','Z_ERROR') if 'DEPOLARIZE1' in s else s for s in str(c).splitlines()))
def circuit(b,d,p=P,profile='gate-idle'):
    if b not in ('x','z') or d not in (3,5,7,9,11,13) or not 0<p<.1:raise ValueError('unsupported benchmark contract')
    if profile=='phenomenological':
        c=phenom(b,d,p);return c,{'data_round_independent_x_z':True,'gate':0,'idle_tick':0,'reset':0,'readout':p}
    if profile!='gate-idle':raise ValueError('unsupported profile')
    src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
    active=set(src.get_final_qubit_coordinates());c=stim.Circuit();used=set();finished=set()
    counts={'gate_1q_locations':0,'gate_2q_locations':0,'idle_tick_locations':0,'reset_locations':0,'readout_locations':0,'ticks':0}
    def add_idle():
        # Noise at end of actual TICK slot on any live physical wire not acted
        # on in that slot. No phantom holes in Stim numeric index space.
        idle=sorted(active-used-finished)
        if idle:c.append('DEPOLARIZE1',idle,p);counts['idle_tick_locations']+=len(idle)
    for inst in src:
        op=inst.name;ts=inst.targets_copy();arg=inst.gate_args_copy()
        if op=='TICK':
            add_idle();c.append(inst);used.clear();counts['ticks']+=1;continue
        if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):
            c.append(inst);continue
        q=[t.value for t in ts];assert all(t.is_qubit_target for t in ts) and len(q)==len(set(q))
        # final data measurements can share extraction-readout slot with MR;
        # no physical wire is touched twice in a slot.
        assert not used.intersection(q);used.update(q)
        if op in ('R','RX'):
            c.append(inst);c.append('X_ERROR' if op=='R' else 'Z_ERROR',q,p);counts['reset_locations']+=len(q)
        elif op=='H':
            c.append(inst);c.append('DEPOLARIZE1',q,p);counts['gate_1q_locations']+=len(q)
        elif op=='CX':
            c.append(inst);c.append('DEPOLARIZE2',q,p);counts['gate_2q_locations']+=len(q)//2
        elif op in ('M','MX','MR','MRX'):
            c.append('X_ERROR' if op in ('M','MR') else 'Z_ERROR',q,p);counts['readout_locations']+=len(q);c.append(inst)
            if op in ('MR','MRX'):
                c.append('X_ERROR' if op=='MR' else 'Z_ERROR',q,p);counts['reset_locations']+=len(q)
            else:finished.update(q)
        else:raise ValueError('unexpected generated circuit gate '+op)
    # No extra idle after terminal experiment. Ideal gate structure and
    # measurement/observable definitions remain unchanged.
    assert c.without_noise()==src
    return c,counts

def upper(k,n,alpha=ALPHA):return float(beta.ppf(1-alpha,k+1,n-k)) if k<n else 1.
def lower(k,n,alpha=ALPHA):return float(beta.ppf(alpha,k,n-k+1)) if k else 0.
def inspect_dem(c):
    raw=c.detector_error_model(decompose_errors=False)
    hist={}
    logical_only=0
    for i in raw.flattened():
        if i.type!='error':continue
        ts=i.targets_copy();count=sum(t.is_relative_detector_id() for t in ts)
        hist[count]=hist.get(count,0)+1
        logical_only+=int(count==0 and any(t.is_logical_observable_id() for t in ts))
    decomp=c.detector_error_model(decompose_errors=True)
    sd=len(decomp.shortest_graphlike_error(ignore_ungraphlike_errors=False))
    return raw,decomp,{'raw_detector_count_histogram':{str(k):v for k,v in sorted(hist.items())},
        'raw_hyperedge_mechanisms':sum(v for k,v in hist.items() if k>2),'zero_detector_logical_mechanisms':logical_only,
        'decomposed_graphlike_shortest_path':sd,'graph_distance_scope':'shortest decomposed graphlike logical error, not rigorous lower bound on full circuit fault distance'}

def run(profile,b,d,n,seed):
    started=time.perf_counter();c,locations=circuit(b,d,profile=profile);raw,dem,info=inspect_dem(c)
    standard=pymatching.Matching.from_detector_error_model(dem)
    correlated=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
    sampler=c.compile_detector_sampler(seed=seed)
    counts={'standard_failures':0,'correlated_failures':0,'standard_only_failure':0,'correlated_only_failure':0,'both_failure':0,'uncorrected_failures':0,'nonzero_syndrome_shots':0}
    h=hashlib.sha256();o=hashlib.sha256();pred0=hashlib.sha256();pred1=hashlib.sha256();decode_ns=[0,0];sample_ns=0
    for k in range(0,n,4096):
        m=min(4096,n-k);t=time.perf_counter_ns()
        ds,obs=sampler.sample(m,separate_observables=True,bit_packed=True);sample_ns+=time.perf_counter_ns()-t
        assert ds.shape==(m,(c.num_detectors+7)//8) and obs.shape==(m,1)
        assert not np.any(obs>1)
        h.update(ds.tobytes());o.update(obs.tobytes())
        t=time.perf_counter_ns();p0=standard.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True);decode_ns[0]+=time.perf_counter_ns()-t
        t=time.perf_counter_ns();p1=correlated.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True);decode_ns[1]+=time.perf_counter_ns()-t
        assert p0.shape==p1.shape==obs.shape and not np.any(p0>1) and not np.any(p1>1)
        pred0.update(p0.tobytes());pred1.update(p1.tobytes())
        a=np.any(p0!=obs,axis=1);z=np.any(p1!=obs,axis=1)
        counts['standard_failures']+=int(a.sum());counts['correlated_failures']+=int(z.sum())
        counts['standard_only_failure']+=int((a&~z).sum());counts['correlated_only_failure']+=int((z&~a).sum());counts['both_failure']+=int((a&z).sum())
        counts['uncorrected_failures']+=int(np.sum(obs));counts['nonzero_syndrome_shots']+=int(np.any(ds,axis=1).sum())
    a=counts['standard_failures'];z=counts['correlated_failures'];u=counts['standard_only_failure'];v=counts['correlated_only_failure']
    assert a==u+counts['both_failure'] and z==v+counts['both_failure']
    # Exact paired one-sided McNemar/binomial conditional test on discordant shots.
    pval=float(binomtest(u,u+v,p=.5,alternative='greater').pvalue) if u+v else 1.
    upper0=upper(a,n);upper1=upper(z,n)
    return {'profile':profile,'basis':b,'distance':d,'rounds':d,'shots':n,'seed':seed,'location_error_probability':P,
            'noise_location_counts':locations,'physical_qubits':len(c.get_final_qubit_coordinates()),'detectors':c.num_detectors,'allocated_index_range':c.num_qubits,
            'circuit_sha256':sha(c),'raw_dem_sha256':sha(raw),'decomposed_dem_sha256':sha(dem),'dem_analysis':info,
            'counts':counts,'standard_rate':a/n,'correlated_rate':z/n,'standard_upper':upper0,'correlated_upper':upper1,
            'standard_lower':lower(a,n),'correlated_lower':lower(z,n),'paired_one_sided_pvalue':pval,
            'paired_improvement_familywise_significant':u>v and pval<PAIRED_ALPHA,
            'upper_alpha_each':ALPHA,'paired_alpha_each':PAIRED_ALPHA,
            'standard_10M_union_upper_from_sampling':min(1,10_000_000*upper0),'correlated_10M_union_upper_from_sampling':min(1,10_000_000*upper1),
            'syndrome_sha256':h.hexdigest(),'actual_observable_sha256':o.hexdigest(),'ordinary_pred_sha256':pred0.hexdigest(),'correlated_pred_sha256':pred1.hexdigest(),
            'sampling_ns':sample_ns,'standard_decode_ns':decode_ns[0],'correlated_decode_ns':decode_ns[1],'wall_seconds':time.perf_counter()-started}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--indices',type=int,nargs='+')
    a=parser.parse_args();indices=a.indices if a.indices is not None else list(range(len(PLAN)))
    if len(set(indices))!=len(indices) or any(not 0<=i<len(PLAN) for i in indices):raise ValueError('invalid plan partition')
    result={'scope':'separate rotated surface memory X/Z, d rounds; independent operation-local categorical depolarization, explicit idle tick depolarization, reset/readout flips; no hardware calibration or arbitrary logical gate fault tolerance',
            'pinned_versions':{'stim':stim.__version__,'pymatching':pymatching.__version__,'numpy':np.__version__},'plan':[list(v) for v in PLAN],
            'one_sided_upper_alpha':ALPHA,'paired_alpha':PAIRED_ALPHA,'rows':[]}
    for i in indices:
        r=run(*PLAN[i],SEED+i);r['plan_index']=i;result['rows'].append(r)
        a.out.write_text(json.dumps(result,sort_keys=True,indent=2));print(json.dumps(r,sort_keys=True),flush=True)
if __name__=='__main__':main()
