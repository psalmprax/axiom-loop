"""R6 Bell seam scheduler: mutation/evaluation/verification of same scoped experiment."""
import hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
for p in ('qos-nexus-qec-r5/gate','qos-nexus-qec-r5/extraction','qos-nexus-qec-r4/circuit','qos-nexus-qec-r2/circuit','qos-nexus-qec-r3/surface/deps'):
    sys.path.append(str(ROOT/p))
import stim
from bell import build,patch,noisy,decoder
from independent import propagate
SCOPE='R6 repeated categorical circuit-level p=.001 native RX/MRX two-patch transversal Bell preparation, X/Z separate readouts; actual finite samples, no joint extreme tail hardware guarantee'
SHOTS=50000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def strsha(s):return hashlib.sha256(str(s).encode()).hexdigest()
def qset(inst):
    return {t.value for t in inst.targets_copy() if t.is_qubit_target}
def split_ticks(c):
    blocks=[[]]
    for i in c:
        if i.name=='TICK':blocks.append([])
        else:blocks[-1].append(i)
    return blocks
def pair_instruction(pairs):
    c=stim.Circuit()
    if pairs:c.append('CX',[q for p in pairs for q in p])
    return list(c)
def schedule(b,d,mode):
    c=build(d,b,True);blocks=split_ticks(c)
    coords,data,anc,*_=patch(d);off=max(coords)+1;pairs=[(q,q+off) for q in data]
    target=[q for p in pairs for q in p]
    seam=[k for k,block in enumerate(blocks) if len(block)==1 and block[0].name=='CX' and [t.value for t in block[0].targets_copy()]==target]
    assert len(seam)==1;k=seam[0];prev=blocks[k-1];early=blocks[k-2];late=blocks[k+1]
    assert all(i.name in ('MR','MRX','DETECTOR') for i in prev)
    assert all(i.name=='CX' for i in early+late)
    def used(block):return set().union(*(qset(i) for i in block))
    assert not used(prev)&set(target)
    ev=[];lv=[];mv=[]
    if mode=='baseline':return c,dict(seam_tick=k,early_pairs=[],late_pairs=[],merged_pairs=0)
    if mode not in ('fused','early','late','both'):raise ValueError('unsupported seam mode')
    for p in pairs:
        if mode in ('early','both') and not set(p)&used(early):ev.append(p)
        elif mode in ('late','both') and not set(p)&used(late):lv.append(p)
        else:mv.append(p)
    # Every crossed physical operation is disjoint. Detector instructions refer
    # only to existing classical measurements. Moves do not reorder records.
    assert not any(set(p)&used(prev+early) for p in ev)
    assert not any(set(p)&used(late) for p in lv)
    blocks[k-2]+=pair_instruction(ev)
    blocks[k-1]+=pair_instruction(mv)
    blocks[k+1]=pair_instruction(lv)+blocks[k+1]
    del blocks[k]
    out=stim.Circuit()
    for j,block in enumerate(blocks):
        if j:out.append('TICK')
        touched=set()
        for i in block:
            if i.name not in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):
                qq=qset(i);assert not touched&qq;touched|=qq
            out.append(i)
    assert out.num_measurements==c.num_measurements and out.num_detectors==c.num_detectors and out.num_observables==c.num_observables
    # Ignore ticks and split CX pairs; same non-CX stream and CX multiset.
    def census(x):
        non=[];cx=Counter()
        for i in x:
            if i.name=='TICK':continue
            if i.name=='CX':
                ts=[q.value for q in i.targets_copy()];cx.update(zip(ts[::2],ts[1::2]))
            else:non.append(str(i))
        return non,cx
    assert census(c)==census(out)
    out.detector_error_model()
    return out,dict(seam_tick=k,early_pairs=[list(p) for p in ev],late_pairs=[list(p) for p in lv],merged_pairs=len(mv),removed_ticks=1)
def baseline_config():return {'distance':3,'mode':'baseline'}
def generate(round_index,incumbent_config):
    if round_index==0:return [{'distance':incumbent_config['distance'],'mode':m} for m in ('fused','early','late','both')]
    return []
def _sample(c,seed):
    ds,obs=c.compile_detector_sampler(seed=seed).sample(SHOTS,separate_observables=True,bit_packed=True)
    m,dem,lookup,census,info=decoder(c)
    pred=m.decode_batch(ds,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
    for i,k in enumerate(ds):
        v=lookup.get(k.tobytes())
        if v is not None:pred[i]=v
    return ds,obs[:,0],pred,census,info
def _h(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def evaluate(config,seed,output_dir):
    d=config['distance'];mode=config['mode'];assert d in (3,5) and mode in ('baseline','fused','early','late','both')
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    rows=[];resources=None
    for b in 'xz':
        ci,proof=schedule(b,d,mode);c,counts=noisy(ci)
        ds,obs,pred,census,info=_sample(c,seed+(b=='z'))
        assert census['lookup_hybrid_failed_single_alternatives']==0
        # The complete independently replayable per-circuit result.
        row=dict(basis=b,distance=d,mode=mode,seed=seed+(b=='z'),fails=int(np.sum(obs!=pred)),shots=SHOTS,proof=proof,counts=counts,physical_qubits=len(c.get_final_qubit_coordinates()),circuit_sha256=strsha(c),ideal_sha256=strsha(ci),syndrome_sha256=_h(ds),observables_sha256=_h(obs),prediction_sha256=_h(pred),single_fault_census=census,decoder=dict(strict_decomposition=info['strict_decomposition'],unsupported_hyperedge_instructions=info['unsupported_hyperedge_instructions']))
        (out/f'{b}.stim').write_text(str(c)+'\n');rows.append(row)
        rr=dict(ticks=counts['ticks'],idle_tick_locations=counts['idle_tick_locations'],gate_2q_locations=counts['gate_2q_locations'],gate_1q_locations=counts['gate_1q_locations'],physical_qubits=row['physical_qubits'])
        if resources is None:resources=rr
        else:assert resources==rr
    (out/'detail.json').write_text(json.dumps(rows,indent=2)+'\n')
    return dict(scope=SCOPE,empirical_error={'fails':sum(r['fails'] for r in rows),'shots':sum(r['shots'] for r in rows)},resources=resources,strata={r['basis']:{'fails':r['fails'],'shots':r['shots']} for r in rows},artifacts={f:sha(out/f) for f in ('detail.json','x.stim','z.stim')})
def verify(config,seed,result,output_dir):
    """Independent structural and fault-histogram replay; exact seeded noisy output replay."""
    try:
        out=Path(output_dir);rows=json.loads((out/'detail.json').read_text())
        if len(rows)!=2 or {r['basis'] for r in rows}!={'x','z'}:return False
        if result['scope']!=SCOPE or result['empirical_error']!={'fails':sum(r['fails'] for r in rows),'shots':2*SHOTS}:return False
        if result['strata']!={r['basis']:{'fails':r['fails'],'shots':r['shots']} for r in rows}:return False
        if result['artifacts']!={f:sha(out/f) for f in ('detail.json','x.stim','z.stim')}:return False
        for r in rows:
            b=r['basis'];ci,p=schedule(b,config['distance'],config['mode']);c,counts=noisy(ci)
            if r['proof']!=p or r['counts']!=counts or r['circuit_sha256']!=strsha(c) or r['ideal_sha256']!=strsha(ci):return False
            if stim.Circuit((out/f'{b}.stim').read_text())!=c:return False
            if r['seed']!=seed+(b=='z') or r['shots']!=SHOTS:return False
            rr=dict(ticks=counts['ticks'],idle_tick_locations=counts['idle_tick_locations'],gate_2q_locations=counts['gate_2q_locations'],gate_1q_locations=counts['gate_1q_locations'],physical_qubits=len(c.get_final_qubit_coordinates()))
            if result['resources']!=rr:return False
            hist=propagate(c);obsbit=1<<c.num_detectors
            if any(k^obsbit in hist for k in hist):return False
            # Reconstruct independently exact full fault signature histogram and
            # verify same nonzero signature multiplicity as Stim.
            other=Counter()
            for e in c.explain_detector_error_model_errors():
                key=0
                for t in e.dem_error_terms:
                    t=t.dem_target;key^=1<<(t.val if t.is_relative_detector_id() else c.num_detectors)
                other[key]+=len(e.circuit_error_locations)
            if {k:v for k,v in hist.items() if k}!=other:return False
            ds,obs,pred,cc,info=_sample(c,r['seed'])
            if r['single_fault_census']!=cc or r['decoder']!=dict(strict_decomposition=info['strict_decomposition'],unsupported_hyperedge_instructions=info['unsupported_hyperedge_instructions']):return False
            if (r['syndrome_sha256'],r['observables_sha256'],r['prediction_sha256'],r['fails'])!=(_h(ds),_h(obs),_h(pred),int(np.sum(obs!=pred))):return False
        return True
    except (ValueError,AssertionError,KeyError,OSError,TypeError):return False

def source_paths():
    import bell,independent,schedule,pair_projection,projected_bound,projected_decoder,pymatching,scipy
    paths=[Path(m.__file__).resolve() for m in (bell,independent,schedule,pair_projection,projected_bound,projected_decoder,stim,pymatching,np,scipy)]
    for m in (stim,pymatching):
        paths.extend(sorted(Path(m.__file__).parent.glob('*.so')))
    return paths
