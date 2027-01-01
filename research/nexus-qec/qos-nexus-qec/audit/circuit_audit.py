"""Independent extraction-noise construction, empirical matched replay and CIs.
No import of producer circuit_noise.py, same pinned Stim/PyMatching libraries.
"""
from pathlib import Path
import collections,hashlib,json,math,sys
import numpy as np,stim,pymatching
from scipy.stats import binom
from scipy.optimize import brentq
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
def require(v,msg):
    if not v:raise ValueError(msg)
def sha(x):return hashlib.sha256(str(x).encode()).hexdigest()
def build(profile,b,d,p=.001):
    name='surface_code:rotated_memory_'+b
    if profile=='phenomenological':
        a=stim.Circuit.generated(name,distance=d,rounds=d,before_round_data_depolarization=p,before_measure_flip_probability=p)
        # Preserve generated repeat blocks in the original phenomenological model.
        text=[]
        for line in str(a).splitlines():
            if 'DEPOLARIZE1' in line:text.extend((line.replace('DEPOLARIZE1','X_ERROR'),line.replace('DEPOLARIZE1','Z_ERROR')))
            else:text.append(line)
        return stim.Circuit('\n'.join(text)),dict(data_round_independent_x_z=True,gate=0,idle_tick=0,reset=0,readout=p)
    require(profile=='gate-idle','unsupported noise profile')
    src=stim.Circuit.generated(name,distance=d,rounds=d).flattened()
    active=set(src.get_final_qubit_coordinates());dead=set();counts=collections.Counter();out=stim.Circuit();slot=[]
    # Independent slot grouping and sequential materialization; no producer code.
    def emit(slot,has_tick):
        touched=[]
        for i in slot:
            op=i.name;targets=i.targets_copy()
            if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):out.append(i);continue
            q=[x.value for x in targets]
            require(all(t.is_qubit_target for t in targets),'unexpected physical target')
            touched+=q
            if op in ('R','RX'):
                out.append(i);out.append('X_ERROR'if op=='R'else'Z_ERROR',q,p);counts['reset_locations']+=len(q)
            elif op=='H':
                out.append(i);out.append('DEPOLARIZE1',q,p);counts['gate_1q_locations']+=len(q)
            elif op=='CX':
                out.append(i);out.append('DEPOLARIZE2',q,p);counts['gate_2q_locations']+=len(q)//2
            elif op in('M','MR','MX','MRX'):
                err='X_ERROR'if op in('M','MR')else'Z_ERROR';out.append(err,q,p);out.append(i);counts['readout_locations']+=len(q)
                if op in('MR','MRX'):out.append(err,q,p);counts['reset_locations']+=len(q)
                else:dead.update(q)
            else:raise ValueError(op)
        require(len(touched)==len(set(touched)),'overlapping physical operation in slot')
        if has_tick:
            unused=sorted(active-set(touched)-dead)
            if unused:out.append('DEPOLARIZE1',unused,p);counts['idle_tick_locations']+=len(unused)
            out.append('TICK');counts['ticks']+=1
    for i in src:
        if i.name=='TICK':emit(slot,True);slot=[]
        else:slot.append(i)
    emit(slot,False);require(out.without_noise()==src,'noisy structure changed')
    return out,dict(counts)
def ci(k,n,alpha):
    # Invert binomial CDF/survival independently, not producer Beta.ppf.
    high=1. if k==n else brentq(lambda p:binom.cdf(k,n,p)-alpha,0.,1.,xtol=1e-15)
    low=0. if k==0 else brentq(lambda p:binom.sf(k-1,n,p)-alpha,0.,1.,xtol=1e-15)
    return low,high
def rowcheck(row,replay=False):
    c,locations=build(row['profile'],row['basis'],row['distance'],row['location_error_probability'])
    raw=c.detector_error_model(decompose_errors=False);dem=c.detector_error_model(decompose_errors=True)
    require(sha(c)==row['circuit_sha256'] and sha(raw)==row['raw_dem_sha256'] and sha(dem)==row['decomposed_dem_sha256'],'independent circuit/DEM digest')
    require(locations==row['noise_location_counts'] and c.num_detectors==row['detectors'] and len(c.get_final_qubit_coordinates())==row['physical_qubits'] and c.num_qubits==row['allocated_index_range'],'noise/resource mismatch')
    hist=collections.Counter();logical0=0
    for i in raw.flattened():
        if i.type!='error':continue
        d=sum(t.is_relative_detector_id()for t in i.targets_copy());hist[d]+=1
        logical0+=d==0 and any(t.is_logical_observable_id()for t in i.targets_copy())
    info=row['dem_analysis']
    require(dict((str(k),v)for k,v in sorted(hist.items()))==info['raw_detector_count_histogram']and sum(v for k,v in hist.items()if k>2)==info['raw_hyperedge_mechanisms']and logical0==info['zero_detector_logical_mechanisms'],'raw hyperedge analysis')
    require(len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False))==info['decomposed_graphlike_shortest_path'],'graphlike shortest mismatch')
    n=row['shots'];a=row['counts'];u=a['standard_only_failure'];v=a['correlated_only_failure'];both=a['both_failure']
    require(a['standard_failures']==u+both and a['correlated_failures']==v+both and min(u,v,both)>=0 and u+v+both<=n,'discordance counts')
    alpha=row['upper_alpha_each'];pairalpha=row['paired_alpha_each'];require(alpha==.05/24 and pairalpha==.05/12,'confidence family mismatch')
    for key in ('standard','correlated'):
        k=a[key+'_failures'];lo,hi=ci(k,n,alpha)
        require(abs(lo-row[key+'_lower'])<1e-12 and abs(hi-row[key+'_upper'])<1e-12 and abs(k/n-row[key+'_rate'])<1e-15,'CP or point estimate mismatch')
        require(min(1.,10_000_000*hi)==row[key+'_10M_union_upper_from_sampling']==1.,'10M sample upper mismatch')
    # Exact rational paired binomial tail on the discordant shots.
    from fractions import Fraction
    p=Fraction(sum(math.comb(u+v,i)for i in range(u,u+v+1)),1<<(u+v))if u+v else Fraction(1)
    require(abs(float(p)-row['paired_one_sided_pvalue'])<1e-12 and (u>v and p<Fraction(1,240))==row['paired_improvement_familywise_significant'],'paired p-value mismatch')
    result=dict(profile=row['profile'],basis=row['basis'],distance=row['distance'],shots=n,seed=row['seed'],circuit_sha256=sha(c),raw_dem_sha256=sha(raw),paired_exact_numerator=str(p.numerator),paired_exact_denominator=str(p.denominator),all_metadata_and_CI_match=True,actual_replay=False)
    if replay:
        # Exact same seed/batching and actual data hashes; independent runner.
        sampler=c.compile_detector_sampler(seed=row['seed'])
        std=pymatching.Matching.from_detector_error_model(dem)
        corr=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True)
        hashes=[hashlib.sha256()for _ in range(4)];counts=collections.Counter()
        for st in range(0,n,4096):
            ds,obs=sampler.sample(min(4096,n-st),separate_observables=True,bit_packed=True)
            a0=std.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True)
            a1=corr.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)
            for h,x in zip(hashes,(ds,obs,a0,a1)):h.update(x.tobytes())
            f=a0[:,0]!=obs[:,0];g=a1[:,0]!=obs[:,0]
            counts.update({'standard_failures':int(f.sum()),'correlated_failures':int(g.sum()),'standard_only_failure':int((f&~g).sum()),'correlated_only_failure':int((g&~f).sum()),'both_failure':int((f&g).sum()),'uncorrected_failures':int(obs.sum()),'nonzero_syndrome_shots':int(np.any(ds,axis=1).sum())})
        require(dict(counts)==row['counts'],'independently replayed count mismatch')
        require([h.hexdigest()for h in hashes]==[row[k]for k in('syndrome_sha256','actual_observable_sha256','ordinary_pred_sha256','correlated_pred_sha256')],'independently replayed output byte digest mismatch')
        result.update(actual_replay=True,replayed_shots=n,counts=dict(counts))
    return result
def main():
    require((stim.__version__,pymatching.__version__,np.__version__)==('1.16.0','2.4.0','2.3.5'),'runtime version')
    files=[P.parent/'circuit'/f for f in ('x-panel.json','z-panel.json','confirm-x.json','confirm-z.json')]
    rows=[]
    for f in files:
        d=json.loads(f.read_text())
        for row in d['rows']:
            rows.append(rowcheck(row,replay=True))
    out=dict(passed=True,problem_id='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116',producer_receipts={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in files},rows=rows,actual_replayed_shots=sum(r.get('replayed_shots',0)for r in rows),scope='same pinned Stim/PyMatching execution reconstructed independently; empirical synthetic extraction under stated gate-idle/readout/reset; upper intervals one-sided within each predeclared family; confirmation not pooled into original family; decomposed graph distance not full circuit distance; 10M sampling union upper remains1')
    (P/'circuit-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items()if k!='rows'}))
if __name__=='__main__':main()
