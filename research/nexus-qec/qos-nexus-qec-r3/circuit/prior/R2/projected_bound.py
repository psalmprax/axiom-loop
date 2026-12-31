"""Rigorous projected categorical graph bound for circuit-level surface memory.

Separate decoder: use only the stabilizer check type present at initial/final
memory basis, retaining logical readout. Backward sparse Pauli propagation
enumerates exactly every independent physical location's alternatives.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
import numpy as np
import stim
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'qos-nexus-qec/circuit'))
from circuit_noise import circuit as old_circuit
P=Fraction(1,1000);DEN=15000
# Signature is sorted short tuple; logical observable marker -1.
def xor(a,b):
    if not a:return b
    if not b:return a
    return tuple(sorted(set(a).symmetric_difference(b)))

def full_circuit(b,d):
    # Same contract as R1, extended odd distances. Construct actual gates.
    if b not in ('x','z') or type(d) is not int or d<3 or d>81 or d%2!=1:raise ValueError('distance domain')
    p=float(P);src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=d).flattened()
    active=set(src.get_final_qubit_coordinates());c=stim.Circuit();used=set();finished=set()
    counts={'gate_1q_locations':0,'gate_2q_locations':0,'idle_tick_locations':0,'reset_locations':0,'readout_locations':0,'ticks':0}
    for inst in src:
        op=inst.name;ts=inst.targets_copy()
        if op=='TICK':
            idle=sorted(active-used-finished)
            if idle:c.append('DEPOLARIZE1',idle,p);counts['idle_tick_locations']+=len(idle)
            c.append(inst);used.clear();counts['ticks']+=1;continue
        if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):c.append(inst);continue
        q=[t.value for t in ts];assert all(t.is_qubit_target for t in ts) and len(q)==len(set(q)) and not used.intersection(q);used.update(q)
        if op in ('R','RX'):
            c.append(inst);c.append('X_ERROR' if op=='R' else 'Z_ERROR',q,p);counts['reset_locations']+=len(q)
        elif op=='H':
            c.append(inst);c.append('DEPOLARIZE1',q,p);counts['gate_1q_locations']+=len(q)
        elif op=='CX':
            c.append(inst);c.append('DEPOLARIZE2',q,p);counts['gate_2q_locations']+=len(q)//2
        elif op in ('M','MX','MR','MRX'):
            c.append('X_ERROR' if op in ('M','MR') else 'Z_ERROR',q,p);counts['readout_locations']+=len(q);c.append(inst)
            if op in ('MR','MRX'):c.append('X_ERROR' if op=='MR' else 'Z_ERROR',q,p);counts['reset_locations']+=len(q)
            else:finished.update(q)
        else:raise ValueError(op)
    assert c.without_noise()==src
    if d in (3,5,7,9,13):assert c==old_circuit(b,d)[0]
    return c,counts

def selection(c):
    coords=c.get_detector_coordinates()
    xy={tuple(v[:2]) for v in coords.values() if v[2]==0}
    selected=[i for i,v in sorted(coords.items()) if tuple(v[:2]) in xy]
    return {i:j for j,i in enumerate(selected)},selected,coords

def project(c):
    selected,ids,coords=selection(c);N=len(ids)
    # First pass binds every selected detector and logical observable to
    # actual measurement record positions; no hidden syndrome or oracle.
    records=[[] for _ in range(c.num_measurements)];m=0;det=0;gates=list(c)
    for inst in gates:
        op=inst.name
        if op in ('M','MX','MR','MRX'):m+=len(inst.targets_copy())
        elif op=='DETECTOR':
            if det in selected:
                for q in inst.targets_copy():
                    assert q.is_measurement_record_target;records[m+q.value].append(selected[det])
            det+=1
        elif op=='OBSERVABLE_INCLUDE':
            assert inst.gate_args_copy()==[0.]
            for q in inst.targets_copy():
                assert q.is_measurement_record_target;records[m+q.value].append(-1)
    assert m==c.num_measurements and det==c.num_detectors
    rec=[tuple(sorted(set(k))) for k in records]
    # If detector appears twice in same record XOR cancellation must be handled.
    assert all(len(k)==len(set(k)) for k in records)
    xs=defaultdict(tuple);zs=defaultdict(tuple);q=Counter();domains=Counter();total_alts=0;zeros=0;location_digest=hashlib.sha256()
    def register(alts,domain,idx,slot):
        nonlocal total_alts,zeros
        assert len(alts)==domain and domain in (1,3,15)
        domains[domain]+=1;total_alts+=domain
        for sig in alts:
            if not sig:zeros+=1;continue
            l=int(-1 in sig);ds=tuple(v for v in sig if v!=-1)
            assert len(ds) in (1,2) and (not l or len(ds)==1),(idx,slot,sig)
            assert all(0<=v<N for v in ds)
            q[ds,l]+=15//domain
        location_digest.update(repr((idx,slot,alts)).encode())
    for i in range(len(gates)-1,-1,-1):
        inst=gates[i];op=inst.name
        if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','TICK','SHIFT_COORDS'):continue
        t=[x.value for x in inst.targets_copy()]
        if op in ('M','MR','MX','MRX'):
            m-=len(t)
            for k,v in enumerate(t):
                if op in ('M','MR'):xs[v]=rec[m+k];zs[v]=()
                else:zs[v]=rec[m+k];xs[v]=()
        elif op in ('R','RX'):
            for v in t:xs[v]=zs[v]=()
        elif op=='H':
            for v in t:xs[v],zs[v]=zs[v],xs[v]
        elif op=='CX':
            for a,b in zip(t[::2],t[1::2]):
                xs[a]=xor(xs[a],xs[b]);zs[b]=xor(zs[a],zs[b])
        elif op in ('X_ERROR','Z_ERROR'):
            assert inst.gate_args_copy()==[.001]
            for j,v in enumerate(t):register([xs[v] if op=='X_ERROR' else zs[v]],1,i,j)
        elif op=='DEPOLARIZE1':
            assert inst.gate_args_copy()==[.001]
            for j,v in enumerate(t):register([xs[v],zs[v],xor(xs[v],zs[v])],3,i,j)
        elif op=='DEPOLARIZE2':
            assert inst.gate_args_copy()==[.001]
            for j,(a,b) in enumerate(zip(t[::2],t[1::2])):
                aa=[(),xs[a],zs[a],xor(xs[a],zs[a])];bb=[(),xs[b],zs[b],xor(xs[b],zs[b])]
                register([xor(u,v) for x,u in enumerate(aa) for y,v in enumerate(bb) if x or y],15,i,j)
        else:raise ValueError(op)
    assert m==0 and all(not x for x in xs.values()) and all(not x for x in zs.values())
    assert total_alts==sum(k*v for k,v in domains.items()) and sum(q.values())<=15*sum(domains.values())
    return q,ids,{'categorical_location_counts':dict(domains),'total_alternatives':total_alts,'zero_projected_alternatives':zeros,'location_signature_sha256':location_digest.hexdigest()}

def explain_check(c,q):
    selected,ids,_=selection(c);other=Counter();domain={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
    for e in c.explain_detector_error_model_errors():
        ts=[t.dem_target for t in e.dem_error_terms];ds=tuple(sorted(selected[t.val] for t in ts if t.is_relative_detector_id() and t.val in selected));l=sum(t.is_logical_observable_id() for t in ts)%2
        if not ds:assert not l;continue
        for x in e.circuit_error_locations:other[ds,l]+=15//domain[x.instruction_targets.gate]
    assert other==q
    return {'passed':True,'exact_projected_edges':len(other),'sum_edge_q_numerators':sum(other.values())}

def graph(q,n):
    # Independent one-dimensional boundary leaves preserve logical labels;
    # all internal edges have l=0. Integer weights and rational bounds.
    edges=[];label0=[];label1=[];B=Fraction(101,100);S=10**9
    types={}
    for v,l in sorted(q):
        num=q[v,l];p=Fraction(num,DEN)
        assert 0<p<Fraction(1,2)
        if num not in types:
            # Choose integer decoder weight near the optimum, then verify its
            # actual rational Chernoff factor exactly. No floating bound used.
            w=max(1,round(math.log(float((1-p)/p))/(2*math.log(1.01))))
            a=B**w;factor=(1-p)/a+p*a
            top=(factor.numerator*S+factor.denominator-1)//factor.denominator
            assert Fraction(top,S)>=factor
            types[num]=(w,top)
        if len(v)==1:
            edge=(v[0],n);(label1 if l else label0).append(n);n+=1
        else:edge=v
        w,top=types[num];edges.append((*edge,l,num,w,top))
    return edges,n,label0,label1,types

def approximate(edges,n,z,a,K=256):
    # Exploratory float only; choose proof parameters, no certified claim.
    u=np.array([v for e in edges for v in e[:2]],np.int64);v=u.reshape(-1,2)[:,::-1].ravel()
    w=np.repeat(np.array([e[-1]/1e9 for e in edges]),2);rev=np.arange(len(u))^1
    mass=np.where(np.isin(u,a),w,0.);terminal=np.isin(v,z);bound=float(mass[terminal].sum());rvec=np.ones(len(u));rs=[]
    for j in range(1,17):
        sums=np.bincount(u,weights=w*rvec,minlength=n);rvec=sums[v]-w[rev]*rvec[rev];rs.append(float(rvec.max()))
    for _ in range(K-1):
        sums=np.bincount(v,weights=mass,minlength=n);mass=np.maximum(0,(sums[u]-mass[rev]))*w
        bound+=float(mass[terminal].sum())
    return bound,float(mass.sum()),rs

def run(b,d,out,check=False):
    st=time.perf_counter();c,loc=full_circuit(b,d);q,ids,info=project(c)
    check_receipt=explain_check(c,q) if check else None
    edges,n,z,a,types=graph(q,len(ids))
    approx,frontier,rs=approximate(edges,n,z,a)
    r={'basis':b,'distance':d,'physical_qubits':len(c.get_final_qubit_coordinates()),'projected_detectors':len(ids),'total_detectors':c.num_detectors,
       'noise_locations':loc,'projection':info,'explanation_check':check_receipt,'vertices':n,'edges':len(edges),'boundaries':[len(z),len(a)],
       'edge_q_denominator':DEN,'max_edge_q_numerator':max(q.values()),'edge_types':{str(k):list(v) for k,v in types.items()},
       'approximate_path_sum_256':approx,'approximate_frontier_256':frontier,'approximate_row_norms':rs,
       'circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),'wall_seconds':time.perf_counter()-st}
    p=Path(out);p.write_text(json.dumps({**r,'graph':edges,'boundary0':z,'boundary1':a,'selected_detector_ids':ids},sort_keys=True,indent=2));print(json.dumps(r),flush=True);return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--basis',choices=['x','z'],required=True);p.add_argument('--distance',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--check',action='store_true')
 a=p.parse_args();run(a.basis,a.distance,a.out,a.check)
