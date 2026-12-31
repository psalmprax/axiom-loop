"""R2 exact sparse Pauli propagation with per-location distributions retained.
No decoder dependency required for this mathematical bound; actual circuit and
R2 graph hashes must match independently frozen prior receipts.
"""
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
import hashlib,sys,math
import stim
ROOT=Path(__file__).resolve().parents[2]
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
    return c,counts

def selection(c):
    coords=c.get_detector_coordinates()
    xy={tuple(v[:2]) for v in coords.values() if v[2]==0}
    selected=[i for i,v in sorted(coords.items()) if tuple(v[:2]) in xy]
    return {i:j for j,i in enumerate(selected)},selected,coords

def project_locations(c,consume=None):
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
    xs=defaultdict(tuple);zs=defaultdict(tuple);q=Counter();domains=Counter();total_alts=0;zeros=0;location_digest=hashlib.sha256();location_rows=[]
    def register(alts,domain,idx,slot):
        nonlocal total_alts,zeros
        assert len(alts)==domain and domain in (1,3,15)
        domains[domain]+=1;total_alts+=domain;local=Counter()
        for sig in alts:
            if not sig:zeros+=1;continue
            l=int(-1 in sig);ds=tuple(v for v in sig if v!=-1)
            assert len(ds) in (1,2) and (not l or len(ds)==1),(idx,slot,sig)
            assert all(0<=v<N for v in ds)
            q[ds,l]+=15//domain;local[ds,l]+=15//domain
        if consume is None:location_rows.append(dict(local))
        else:consume(local)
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
    return q,ids,{'categorical_location_counts':dict(domains),'total_alternatives':total_alts,'zero_projected_alternatives':zeros,'location_signature_sha256':location_digest.hexdigest()},location_rows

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

