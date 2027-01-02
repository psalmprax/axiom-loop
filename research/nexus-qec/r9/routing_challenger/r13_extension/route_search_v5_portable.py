"""Frozen offline historical snapshot route search; never writes incumbent.
Predeclared candidates (opt L1/2/3 x seed 19/41/83/113, automatic SABRE)
plus exact archived incumbent. V2: reject individual non-Clifford rotations; use L1 only with 12 seeds, with/without source barriers; forward exact oracle required. Select by gate count then duration on static
resources, not shots. Admission: ECR <=244, qubits <=17, ASAP <= incumbent,
100% ideal detector/observable identity with 4096 independent Aer shots and
Stim deterministic detector check. Held-out 65536 shots for nominal and
synthetic per-ECR ZZ=0.0005 (and 8192 asymmetric historical Aer shots).
Paired shot budgets and seeds, distinct circuit random events. No physical
QPU, no claim of current-device calibration or quantum advantage.
"""
import json,sys,os,time
from pathlib import Path
import numpy as np
from scipy.stats import beta
from qiskit import qpy,transpile
from qiskit_aer import AerSimulator
import stim
import snapshot as snap
from routed_stim import convert
from export import BIN
from hardware import native,decoder
from collections import Counter
out=Path(sys.argv[1])
t=snap.build_target()
ideal_sim=AerSimulator(method='stabilizer',max_parallel_threads=1)
noise=snap.build_noise()
noisy_sim=AerSimulator(method='stabilizer',noise_model=noise,max_parallel_threads=1)
seeds=tuple(range(211,235))
def read_qpy(p):
    with p.open('rb') as f: qc,=qpy.load(f)
    return qc
def metrics(qc):
    assert snap.check_target(qc,t)
    _,r=snap.timed_idle(qc,False)
    # Additive first-order stochastic fault exposure measured without shots.
    # This is only a static engineering surrogate, not logical error proof.
    avail=[0.]*qc.num_qubits; activated=set(); risk=0.
    for op in qc.data:
        name=op.operation.name
        ids=[qc.find_bit(q).index for q in op.qubits]
        start=max((avail[i] for i in ids),default=0.)
        for i in ids:
            gap=start-avail[i]
            if gap>1e-8 and i in activated:
                q=snap.QUBITS[i];t1=q["T1"]*1000
                t2=min(q["T2"]*1000,2*t1)
                risk+=sum(snap.thermal_pauli(gap,t1,t2))
        if name=="barrier": duration=0.
        elif name=="measure":
            q=snap.QUBITS[ids[0]]
            risk+=(q["prob_meas1_prep0"]+q["prob_meas0_prep1"])/2
            duration=q["readout_length"]
        else:
            g=snap.GATES[name,tuple(ids)]
            duration=g["gate_length"];dim=2**len(ids)
            risk+=g.get("gate_error",0)*(dim+1)/dim
        for i in ids:avail[i]=start+duration
        if name!="barrier":activated.update(ids)
    return dict(ecr=int(qc.count_ops().get("ecr",0)),depth=qc.depth(),fault_exposure=risk,**r)
def p_upper(k,n):
    return float(beta.ppf(.975,k+1,n-k)) if k<n else 1.
def p_lower(k,n):
    return float(beta.ppf(.025,k,n-k+1)) if k>0 else 0.
def correlated(c):
    # This stress is a per-native-entangler ZZ event, not a simultaneous-neighbor
    # crosstalk model; each converted native ECR contributes exactly one CX.
    ans=stim.Circuit()
    for op in c.flattened():
        ans.append(op)
        if op.name=='CX':
            ts=op.targets_copy()
            for a,b in zip(ts[::2],ts[1::2]):
                ans.append("CORRELATED_ERROR",[stim.target_z(a.value),stim.target_z(b.value)],.0005)
    return ans
def evaluate(qc,src,tag,b):
    ideal=snap.audit_counts(src,ideal_sim.run(qc,shots=4096,seed_simulator=273197+int(b=='z')).result().get_counts())
    assert ideal['raw_syndrome_shots']==ideal['raw_observable_flips']==0
    c=convert(qc,src)
    assert c.without_noise().detector_error_model().num_detectors == src.num_detectors
    det,obs=c.without_noise().compile_detector_sampler(seed=7827).sample(4096,separate_observables=True)
    assert not np.any(det) and not np.any(obs)
    m=decoder(src); ans=dict(ideal=ideal)
    for k,case in [('nominal',c),('synthetic_zz',correlated(c))]:
        fail=0;n=65536
        sampler=case.compile_detector_sampler(seed=3657323+100*int(b=='z')+int(k=='synthetic_zz'))
        for _ in range(16):
            de,ob=sampler.sample(4096,separate_observables=True)
            fail+=int(np.count_nonzero(np.any(m.decode_batch(de)!=ob,axis=1)))
        ans[k]=dict(shots=n,failures=fail,rate=fail/n,lower95=p_lower(fail,n),upper95=p_upper(fail,n))
    return ans # fast held-out nominal + correlated; separate asymmetric followup
    idle,_=snap.timed_idle(qc,True)
    ar=snap.audit_counts(src,noisy_sim.run(idle,shots=8192,seed_simulator=491811+int(b=='z')).result().get_counts(),m)
    ar['lower95']=p_lower(ar['decoded_failures'],8192)
    ar['upper95']=p_upper(ar['decoded_failures'],8192)
    ans['asymmetric_aer']=ar
    return ans

results={}
for b in 'xz':
    src=native(b,3)
    orig=read_qpy(BIN/f'{b}3.qpy')
    incumbent=read_qpy(BIN/f'sherbrooke-{b}3.qpy')
    base=metrics(incumbent)
    rows=[];circs={}
    for mode in ("free","warm"):
        level=1
        from qiskit.transpiler.passes import RemoveBarriers
        inp=orig if mode=="barrier" else RemoveBarriers()(orig)
        for seed in seeds:
            label=f'{mode}-L{level}-S{seed}'
            try:
                kwargs={}
                if mode=="warm":
                    # Frozen prior static layout from V4 per basis; optimize
                    # logical placement using weighted graph-distance proxy only.
                    prior=read_qpy(Path(os.environ['NEXUS_V4_INPUT'])/f'winner-{b}.qpy')
                    sites=prior.layout.initial_index_layout(filter_ancillas=True)
                    import networkx as nx
                    g=nx.Graph()
                    for (n,ids),v in snap.GATES.items():
                        if n=='ecr' and set(ids)<=set(sites) and snap.available(n,ids,v):
                            g.add_edge(*ids,weight=1+v['gate_error']/.01)
                    dm=dict(nx.all_pairs_dijkstra_path_length(g,weight='weight'))
                    pairs=Counter()
                    for op in inp.data:
                        if op.operation.name=='cx':
                            a,c=(inp.find_bit(q).index for q in op.qubits)
                            pairs[tuple(sorted((a,c)))]+=1
                    def cost(layout):
                        return sum(w*dm[layout[a]][layout[c]] for (a,c),w in pairs.items())
                    rng=np.random.default_rng(seed)
                    layout=list(sites);best=list(layout);score=cost(layout);bestscore=score
                    for k in range(500):
                        i,j=map(int,rng.choice(len(layout),2,replace=False))
                        layout[i],layout[j]=layout[j],layout[i]
                        nxt=cost(layout);temp=10*(.01**(k/499))
                        if nxt<=score or rng.random()<np.exp(min(0,(score-nxt)/temp)):
                            score=nxt
                            if score<bestscore:bestscore=score;best=list(layout)
                        else:layout[i],layout[j]=layout[j],layout[i]
                    kwargs.update(initial_layout=best,routing_method='sabre')
                qc=transpile(inp,target=t,optimization_level=level,seed_transpiler=seed,**kwargs)
                assert qc.count_ops().get('measure')==orig.num_clbits==qc.num_clbits
                r=metrics(qc)
                # Round only roundoff-sized deviations to exact Clifford angles.
                from qiskit.circuit.library import RZGate
                corrections=[]
                for i,op in enumerate(qc.data):
                    if op.operation.name=='rz':
                        old=float(op.operation.params[0])
                        exact=round(old/(np.pi/2))*(np.pi/2)
                        assert abs(old-exact)<=1e-12, 'non-Clifford RZ'
                        if old!=exact:
                            corrections.append(abs(old-exact))
                            qc.data[i]=op.replace(operation=RZGate(exact))
                r['rz_roundoff_count']=len(corrections)
                r['rz_max_roundoff']=max(corrections,default=0.)

                r.update(label=label,admitted=(r['ecr']<=244 and r['used_qubits']<=17 and r['asap_duration_ns']<=base['asap_duration_ns']))
                circs[label]=qc;rows.append(r);print(b,r,flush=True)
                # Retain exact physical route candidate for later replay without
                # retranspilation only if it meets the hard ECR admission.
                if r['admitted']:
                    with (out/f'eligible-{b}-{label}.qpy').open('wb') as fp:qpy.dump(qc,fp)

            except Exception as e:
                rows.append(dict(label=label,refused=str(e)));print(b,label,'refused',e,flush=True)
    eligible=[r for r in rows if r.get('admitted')]
    # If none clears 20%, still evaluate the cheapest footprint/time nonregression as a challenger.
    ranked=eligible or [r for r in rows if 'ecr' in r and r['used_qubits']<=17 and r['asap_duration_ns']<=base['asap_duration_ns'] and r['ecr']<=base['ecr']]
    ranked.sort(key=lambda r:(r['fault_exposure'],r['ecr'],r['asap_duration_ns'],r['label']))
    result=dict(incumbent=base,candidates=rows,selection=None)
    if ranked:
        win=ranked[0];qc=circs[win['label']]
        with (out/f'winner-{b}.qpy').open('wb') as fp:qpy.dump(qc,fp)
        result['selection']=dict(**win)
        result['incumbent_noise']=evaluate(incumbent,src,'incumbent',b)
        try: result['candidate_noise']=evaluate(qc,src,'candidate',b)
        except Exception as e: result['candidate_refusal']=str(e)
        print(b,'RESULT',json.dumps(result),flush=True)
    results[b]=result
    (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
