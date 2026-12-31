"""Actual circuit stress panel, paired independent noise samples; not hardware."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from scipy.stats import beta
import stim,pymatching
from model import construct,req,sha,HERE
SHOTS=60000; P_EVENT=.015; FAMILY=16
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def signature(src,positions):
    c=stim.Circuit()
    for i,ins in enumerate(src):
        for op,qs in positions.get(i,[]):c.append(op,qs,1.0)
        c.append(ins)
    d,o=c.compile_detector_sampler(seed=10901).sample(shots=2,separate_observables=True)
    req(np.array_equal(d[0],d[1])and np.array_equal(o[0],o[1]),'deterministic Pauli signature')
    return d[0],o[0]
def protocol(b,d):
    c,counts=construct(b,d);src=list(c.without_noise());coord=c.get_final_qubit_coordinates()
    terminal=max(i for i,ins in enumerate(src)if ins.name in ('M','MX'))
    data=[t.value for t in src[terminal].targets_copy()]
    ticks=[i for i,ins in enumerate(src)if ins.name=='TICK']
    rng=np.random.default_rng(2027010810+100*d+(b=='z'))
    pairs=[(u,v)for u in data for v in data if u<v and sum((x-y)**2 for x,y in zip(coord[u],coord[v]))<4.01]
    req(bool(pairs),'neighbor pairs')
    masks={}
    for kind in ('spatial_pair','persistent_pauli_proxy'):
        ds=[];os=[];plan=[]
        for _ in range(32):
            if kind=='spatial_pair':
                pair=pairs[int(rng.integers(len(pairs)))];idx=int(rng.choice(ticks))
                ps={idx:[('X_ERROR'if rng.integers(2)else 'Z_ERROR',list(pair))]}
            else:
                q=int(rng.choice(data));pos=int(rng.integers(len(ticks)-3));pauli='X_ERROR'if rng.integers(2)else 'Z_ERROR'
                # A single hidden event persists across four distinct actual
                # tick boundaries. Pauli proxy only (not real qutrit leakage).
                ps={j:[(pauli,[q])]for j in ticks[pos:pos+4]}
            v,l=signature(src,ps);ds.append(v);os.append(l);plan.append(ps)
        masks[kind]=(np.array(ds),np.array(os),plan)
    op='Z_ERROR'if b=='x'else 'X_ERROR'
    chain=None
    for axis in (0,1):
        for x in sorted({coord[q][axis]for q in data}):
            cand=[q for q in data if coord[q][axis]==x]
            v,l=signature(src,{terminal:[(op,cand)]})
            if not v.any()and l[0]:chain=(v,l,{terminal:[(op,cand)]});break
        if chain:break
    req(chain is not None,'hidden logical chain witness')
    masks['adverse_global_logical']=(chain[0][None,:],chain[1][None,:],[chain[2]])
    # Baseline full detector DEM, not projected proof or an oracle decoder.
    dem=c.detector_error_model(decompose_errors=True,approximate_disjoint_errors=True)
    matching=pymatching.Matching.from_detector_error_model(dem)
    sampler=c.compile_detector_sampler(seed=2027010811+100*d+(b=='z'))
    s,o=sampler.sample(shots=SHOTS,separate_observables=True)
    pred=matching.decode_batch(s);base=np.any(pred!=o,axis=1)
    rows=[]
    for kind in ('independent_baseline','spatial_pair','persistent_pauli_proxy','adverse_global_logical'):
        a=s.copy();z=o.copy();injected=0;plans=[]
        if kind!='independent_baseline':
            dd,ll,plans=masks[kind];idx=rng.integers(len(dd),size=SHOTS);apply=rng.random(SHOTS)<P_EVENT;injected=int(apply.sum())
            a[apply]^=dd[idx[apply]];z[apply]^=ll[idx[apply]]
            if kind=='adverse_global_logical':req(np.array_equal(a,s),'logical adverse no syndrome')
        predictions=matching.decode_batch(a);err=np.any(predictions!=z,axis=1);k=int(err.sum())
        upper=float(beta.ppf(1-.05/FAMILY,k+1,SHOTS-k))if k<SHOTS else 1.
        rows.append(dict(kind=kind,shots=SHOTS,failures=k,empirical_rate=k/SHOTS,familywise_CP_upper=upper,actual_injected_shots=injected,syndrome_sha256=digest(a),observable_sha256=digest(z),predictions_sha256=digest(predictions),paired_added=int((~base&err).sum()),paired_removed=int((base&~err).sum()),fault_plan_sha256=hashlib.sha256(json.dumps(plans,sort_keys=True).encode()).hexdigest()))
    return dict(basis=b,distance=d,circuit_sha256=hashlib.sha256(str(c).encode()).hexdigest(),physical_qubits=len(coord),full_detector_count=c.num_detectors,baseline_noise_locations=counts,actual_hidden_logical_chain=chain[2],rows=rows)
if __name__=='__main__':
    rows=[protocol(b,d)for d in (3,5)for b in 'xz']
    out=dict(passed=True,problem_id=json.loads((HERE.parent/'campaign.json').read_text())['problem_id'],stim=stim.__version__,pymatching=pymatching.__version__,family=FAMILY,alpha=.05,baseline_p=.001,additional_event_probability=P_EVENT,rows=rows,scope='Actual noisy Clifford circuit software samples; extra correlated Pauli event signatures from actual injected faults, spatial neighbor pairs or temporal repeated Pauli proxy (not physical leakage), and adversarial completely hidden logical chain. Exogenous iid event per run; each event internally correlated. Fixed baseline full DEM MWPM, no retraining or oracle flags. Empirical familywise bounds not target1e-23 or hardware.')
    (HERE/'stress.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
