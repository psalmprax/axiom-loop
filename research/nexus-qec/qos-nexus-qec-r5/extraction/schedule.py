"""Exact schedule rewriting under explicit native X reset/readout availability."""
import argparse, itertools, json, hashlib, time
from pathlib import Path
import numpy as np
import stim,pymatching
from scipy.stats import beta
from pair_projection import full_circuit,project_locations,graph,selection
from projected_bound import explain_check
from projected_decoder import matching,pack_project
P=.001
def sha(x):return hashlib.sha256(str(x).encode()).hexdigest()
def ideal(b,d,orders=((0,1,2,3),),direct=False):
    src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
    insts=list(src);cx=[i for i,a in enumerate(insts) if a.name=='CX'];assert len(cx)==4*d
    for ri in range(d):
        idx=cx[4*ri:4*ri+4];old=[insts[j] for j in idx];order=orders[ri%len(orders)]
        for j,k in zip(idx,order):insts[j]=old[k]
    if not direct:
        out=stim.Circuit()
        for a in insts:out.append(a)
        return out
    xs={t.value for a in insts if a.name=='H' for t in a.targets_copy()}
    assert len(xs)>0
    out=stim.Circuit();skip=False
    for a in insts:
        if skip:
            assert a.name=='TICK';skip=False;continue
        if a.name=='H':skip=True;continue
        if a.name in ('R','MR'):
            for isx,ts in itertools.groupby(a.targets_copy(),lambda t:t.value in xs):
                out.append(a.name+('X' if isx else ''),[t.value for t in ts])
        else:out.append(a)
    return out
def noisy(src):
    active=set(src.get_final_qubit_coordinates());c=stim.Circuit();used=set();finished=set()
    counts=dict(gate_1q_locations=0,gate_2q_locations=0,idle_tick_locations=0,reset_locations=0,readout_locations=0,ticks=0)
    for inst in src:
        op=inst.name;ts=inst.targets_copy()
        if op=='TICK':
            idle=sorted(active-used-finished)
            if idle:c.append('DEPOLARIZE1',idle,P);counts['idle_tick_locations']+=len(idle)
            c.append(inst);used.clear();counts['ticks']+=1;continue
        if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):c.append(inst);continue
        q=[t.value for t in ts];assert all(t.is_qubit_target for t in ts) and len(q)==len(set(q)) and not used.intersection(q);used.update(q)
        if op in ('R','RX'):
            c.append(inst);c.append('X_ERROR' if op=='R' else 'Z_ERROR',q,P);counts['reset_locations']+=len(q)
        elif op=='H':
            c.append(inst);c.append('DEPOLARIZE1',q,P);counts['gate_1q_locations']+=len(q)
        elif op=='CX':
            c.append(inst);c.append('DEPOLARIZE2',q,P);counts['gate_2q_locations']+=len(q)//2
        elif op in ('M','MX','MR','MRX'):
            c.append('X_ERROR' if op in ('M','MR') else 'Z_ERROR',q,P);counts['readout_locations']+=len(q);c.append(inst)
            if op in ('MR','MRX'):c.append('X_ERROR' if op=='MR' else 'Z_ERROR',q,P);counts['reset_locations']+=len(q)
            else:finished.update(q)
        else:raise ValueError(op)
    assert c.without_noise()==src
    return c,counts
def validate(b,d,orders,direct,independent=False):
    src=ideal(b,d,orders,direct);base=ideal(b,d);c,counts=noisy(src)
    # Exact noiseless detector/observable determinism, plus complete record contract.
    assert src.num_measurements==base.num_measurements and src.num_detectors==base.num_detectors and src.num_observables==base.num_observables
    assert [str(i) for i in src if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')]==[str(i) for i in base if i.name in ('DETECTOR','OBSERVABLE_INCLUDE')]
    dem=c.detector_error_model(decompose_errors=True)
    dist=len(dem.shortest_graphlike_error())
    q,ids,info,locs=project_locations(c);edges,n,b0,b1,_=graph(q,len(ids))
    g=dict(graph=edges,boundary0=b0,boundary1=b1,projected_detectors=len(ids));m=matching(g)
    single_bad=single_count=weighted_bad=0
    # Every physical categorical alternative, including zero projection, is considered.
    for (sig,l) in q:
        ds=np.zeros((1,len(ids)),dtype=np.uint8);ds[0,list(sig)]=1
        pred=int(m.decode_batch(ds)[0,0]);ifail=int(pred!=l)
        weighted_bad+=q[sig,l]*ifail
        if ifail:single_bad+=1
    row=dict(basis=b,distance=d,orders=orders,direct=direct,circuit_sha256=sha(c),dem_sha256=sha(dem),counts=counts,graphlike_distance=dist,projection=info,unique_single_fault_signatures=len(q),bad_single_signatures=single_bad,bad_single_weight_numerator=weighted_bad)
    if independent:row['stim_independent_projection']=explain_check(c,q)
    return row,c,m,ids
def samples(row,c,m,ids,shots,seed):
    s=c.compile_detector_sampler(seed=seed);h=hashlib.sha256();fails=0;bad_uncorrected=0
    for k in range(0,shots,4096):
        ds,obs=s.sample(min(4096,shots-k),separate_observables=True,bit_packed=True)
        a=pack_project(ds,ids);pred=m.decode_batch(a,bit_packed_shots=True,bit_packed_predictions=True);fails+=int(np.sum(pred!=obs));bad_uncorrected+=int(obs.sum());h.update(a.tobytes());h.update(obs.tobytes());h.update(pred.tobytes())
    row.update(shots=shots,seed=seed,failures=fails,uncorrected=bad_uncorrected,sample_sha256=h.hexdigest(),upper95=float(beta.ppf(.95,fails+1,shots-fails)) if fails<shots else 1.)
    return row
def search():
    good=[];bad=[]
    for p in itertools.permutations(range(4)):
        rows=[]
        try:
            for b in 'xz':
                r,*_=validate(b,3,(p,),False);rows.append(r)
            if all(r['graphlike_distance']>=3 and not r['bad_single_signatures'] for r in rows):good.append(p)
            else:bad.append(dict(order=p,reason='distance or individual fault',rows=rows))
        except (ValueError,AssertionError) as e:bad.append(dict(order=p,reason=str(e)[:300]))
    return good,bad
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--shots',type=int,default=20000);a.add_argument('--holdout',type=int,default=9);args=a.parse_args()
    good,bad=search();print('valid permutations',good,flush=True)
    assert (0,1,2,3) in good
    base=(0,1,2,3);reverse=tuple(reversed(base))
    # Frozen candidate arm list, then independent seed panel.
    candidates=[('baseline',(base,),False),('direct',(base,),True)]
    if reverse in good:candidates.extend([('reverse',(reverse,),False),('alternating',(base,reverse),False),('direct-alternating',(base,reverse),True)])
    rows=[]
    for d in (3,5,7,args.holdout):
        for b in 'xz':
            c0,ct=full_circuit(b,d);assert noisy(ideal(b,d))[0]==c0 and noisy(ideal(b,d))[1]==ct
            for name,orders,direct in candidates:
                try:
                    r,c,m,ids=validate(b,d,orders,direct,independent=(d==3))
                    r['arm']=name;r['admitted']=r['graphlike_distance']>=d and not r['bad_single_signatures']
                    if r['admitted']:samples(r,c,m,ids,args.shots,20270103210000+d*100+(b=='z')*10+candidates.index((name,orders,direct)))
                    rows.append(r);print(d,b,name,r['admitted'],r.get('failures'),r['counts'],flush=True)
                except (ValueError,AssertionError) as e:rows.append(dict(distance=d,basis=b,arm=name,admitted=False,error=str(e)[:300]));print(d,b,name,'REFUSED',str(e)[:150],flush=True)
        args.out.write_text(json.dumps(dict(scope='same R4 categorical p=.001 per native physical operation, including idle ticks. Direct arm assumes native RX/MRX same cost and flip rate as R/MR; no device claim.',valid_permutations=good,rejected_permutations=bad,rows=rows),indent=2)+'\n')

def optimized_circuit(basis,distance,alternate=False):
    """Returns (noisy Stim circuit, location census). Native RX/MRX assumption."""
    p=(0,1,2,3);r=(3,2,1,0)
    return noisy(ideal(basis,distance,(p,r) if alternate else (p,),True))
