"""Independent actual circuit generation and projected Pauli fault census."""
from pathlib import Path
import sys,hashlib,json
from collections import Counter
from fractions import Fraction
import numpy as np
import stim
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,msg):
    if not v:raise ValueError(msg)
def construct(b,d,rounds=None,p=0.001):
    src=stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=d,rounds=rounds or d).flattened()
    allq=set(src.get_final_qubit_coordinates());used=set();finished=set();out=stim.Circuit()
    counts=Counter()
    for ins in src:
        op=ins.name;t=ins.targets_copy()
        if op=='TICK':
            idle=sorted(allq-used-finished)
            if idle:out.append('DEPOLARIZE1',idle,p);counts['idle_tick_locations']+=len(idle)
            out.append(ins);used.clear();counts['ticks']+=1
        elif op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','SHIFT_COORDS'):out.append(ins)
        else:
            q=[v.value for v in t];req(len(q)==len(set(q))and not used.intersection(q),'schedule overlap')
            used.update(q)
            if op in ('M','MX','MR','MRX'):
                err='Z_ERROR'if 'X'in op else 'X_ERROR'
                out.append(err,q,p);out.append(ins);counts['readout_locations']+=len(q)
                if op.startswith('MR'):out.append(err,q,p);counts['reset_locations']+=len(q)
                else:finished.update(q)
            elif op in ('R','RX'):
                out.append(ins);out.append('Z_ERROR'if op=='RX'else 'X_ERROR',q,p);counts['reset_locations']+=len(q)
            elif op=='H':
                out.append(ins);out.append('DEPOLARIZE1',q,p);counts['gate_1q_locations']+=len(q)
            elif op=='CX':
                out.append(ins);out.append('DEPOLARIZE2',q,p);counts['gate_2q_locations']+=len(q)//2
            else:raise ValueError(op)
    req(out.without_noise()==src,'ideal schedule mismatch')
    return out,dict(counts)
def project(c):
    coords=c.get_detector_coordinates();initial={tuple(v[:2])for v in coords.values()if v[2]==0}
    ids=[i for i,v in sorted(coords.items())if tuple(v[:2])in initial]
    ind={i:j for j,i in enumerate(ids)};logical=1<<len(ids)
    records=[0]*c.num_measurements;det=m=0
    gates=list(c)
    for ins in gates:
        op=ins.name;t=ins.targets_copy()
        if op in ('M','MX','MR','MRX'):m+=len(t)
        elif op=='DETECTOR':
            if det in ind:
                for x in t:records[m+x.value]^=1<<ind[det]
            det+=1
        elif op=='OBSERVABLE_INCLUDE':
            req(ins.gate_args_copy()==[0.],'one observable')
            for x in t:records[m+x.value]^=logical
    xx=[0]*c.num_qubits;zz=[0]*c.num_qubits
    q=Counter();domains=Counter();zero=0;signatures=Counter()
    def register(vals,domain):
        nonlocal zero
        req(len(vals)==domain,'categorical locations')
        domains[domain]+=1
        for v in vals:
            if not v:zero+=1;continue
            sig=v&~logical;ds=[]
            while sig:
                l=sig&-sig;ds.append(l.bit_length()-1);sig^=l
            l=bool(v&logical)
            req(len(ds) in (1,2) and (not l or len(ds)==1),'not projected graphlike')
            q[(tuple(ds),int(l))]+=15//domain
            signatures[v]+=15//domain
    for ins in reversed(gates):
        op=ins.name
        if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','TICK','SHIFT_COORDS'):continue
        ts=[x.value for x in ins.targets_copy()]
        if op in ('M','MX','MR','MRX'):
            m-=len(ts)
            for i,j in enumerate(ts):
                if 'X'in op:xx[j]=0;zz[j]=records[m+i]
                else:xx[j]=records[m+i];zz[j]=0
        elif op in ('R','RX'):
            for j in ts:xx[j]=zz[j]=0
        elif op=='H':
            for j in ts:xx[j],zz[j]=zz[j],xx[j]
        elif op=='CX':
            for a,b in zip(ts[::2],ts[1::2]):xx[a]^=xx[b];zz[b]^=zz[a]
        elif op in ('X_ERROR','Z_ERROR'):
            req(ins.gate_args_copy()==[.001],'fixed contract')
            for j in ts:register([(xx if op=='X_ERROR'else zz)[j]],1)
        elif op=='DEPOLARIZE1':
            for j in ts:register([xx[j],zz[j],xx[j]^zz[j]],3)
        elif op=='DEPOLARIZE2':
            for a,b in zip(ts[::2],ts[1::2]):
                u=[0,xx[a],zz[a],xx[a]^zz[a]];v=[0,xx[b],zz[b],xx[b]^zz[b]]
                register([x^y for i,x in enumerate(u)for j,y in enumerate(v)if i or j],15)
        else:raise ValueError(op)
    req(m==0 and not any(xx)and not any(zz),'unconsumed record or Pauli')
    return q,ids,dict(categorical_location_counts={str(k):v for k,v in domains.items()},total_alternatives=sum(k*v for k,v in domains.items()),zero_projected_alternatives=zero)
def direct_explain(c,ids):
    ind={x:i for i,x in enumerate(ids)};other=Counter();domain={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
    for e in c.explain_detector_error_model_errors():
        ts=[t.dem_target for t in e.dem_error_terms];det=tuple(sorted(ind[t.val]for t in ts if t.is_relative_detector_id()and t.val in ind));l=sum(t.is_logical_observable_id()for t in ts)%2
        if not det:req(not l,'undetected projected fault');continue
        for x in e.circuit_error_locations:other[(det,l)]+=15//domain[x.instruction_targets.gate]
    return other
def compare(b,d):
    f=ROOT/f'qos-nexus-qec-r2/circuit/graph-{b}{d}.json';r=json.loads(f.read_text());c,counts=construct(b,d)
    req(hashlib.sha256(str(c).encode()).hexdigest()==r['circuit_sha256'],'prior actual circuit hash')
    req(counts==r['noise_locations'],'location count')
    q,ids,info=project(c)
    req(ids==r['selected_detector_ids'],'selection')
    req(all(r['projection'][k]==v for k,v in info.items()),'fault census')
    obs={}
    for u,v,l,num,w,top in r['graph']:
        dkey=((u,),l)if v>=len(ids)else ((u,v),l)
        req(dkey not in obs,'duplicate edge');obs[dkey]=num
        a=Fraction(101,100)**w;f0=Fraction(1,1)-Fraction(num,15000)
        req(Fraction(top,10**9)>=f0/a+Fraction(num,15000)*a,'Chernoff weight')
    req(obs==q,'projected graph mismatch')
    if d==3:req(direct_explain(c,ids)==q,'Stim single-fault explanation mismatch')
    return dict(basis=b,distance=d,prior_graph_sha256=sha(f),circuit_sha256=r['circuit_sha256'],projected_edges=len(q),actual_location_counts=counts,actual_fault_alternatives=info['total_alternatives'],zero_projected_alternatives=info['zero_projected_alternatives'],exact_graph_match=True,independent_stim_explain_match=d==3)
if __name__=='__main__':
    rows=[compare('x',3),compare('z',3),compare('x',31)]
    out=dict(passed=True,problem_id=json.loads((HERE.parent/'campaign.json').read_text())['problem_id'],stim_version=stim.__version__,rows=rows,scope='Independent actual circuit construction and projected categorical fault census, bitset linear Pauli propagation; small d3 direct Stim single-fault explanation crosscheck. Valid only identical independent fault location model.')
    (HERE/'prior-graph-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
