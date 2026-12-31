"""Independent backward Pauli propagation, exact every full cross-patch fault signature."""
from collections import Counter,defaultdict
from bell import *
def propagate(c):
 records=[0]*c.num_measurements;m=0;det=0;insts=list(c)
 for a in insts:
    op=a.name
    if op in ('M','MX','MR','MRX'):m+=len(a.targets_copy())
    elif op in ('DETECTOR','OBSERVABLE_INCLUDE'):
        k=det if op=='DETECTOR' else c.num_detectors
        for t in a.targets_copy():records[m+t.value]^=1<<k
        det+=op=='DETECTOR'
 assert det==c.num_detectors and m==c.num_measurements
 x=defaultdict(int);z=defaultdict(int);hist=Counter()
 for a in reversed(insts):
    op=a.name
    if op in ('QUBIT_COORDS','DETECTOR','OBSERVABLE_INCLUDE','TICK','SHIFT_COORDS'):continue
    q=[t.value for t in a.targets_copy()]
    if op in ('M','MX','MR','MRX'):
        m-=len(q)
        for k,v in enumerate(q):
            x[v]=records[m+k] if op in ('M','MR') else 0
            z[v]=records[m+k] if op in ('MX','MRX') else 0
    elif op in ('R','RX'):
        for v in q:x[v]=z[v]=0
    elif op=='H':
        for v in q:x[v],z[v]=z[v],x[v]
    elif op=='CX':
        for u,v in zip(q[::2],q[1::2]):x[u]^=x[v];z[v]^=z[u]
    elif op in ('X_ERROR','Z_ERROR'):
        for v in q:hist[x[v] if op=='X_ERROR' else z[v]]+=1
    elif op=='DEPOLARIZE1':
        for v in q:
            for a in (x[v],z[v],x[v]^z[v]):hist[a]+=1
    elif op=='DEPOLARIZE2':
        for u,v in zip(q[::2],q[1::2]):
            aa=(0,x[u],z[u],x[u]^z[u]);bb=(0,x[v],z[v],x[v]^z[v])
            for i,a in enumerate(aa):
                for j,b in enumerate(bb):
                    if i or j:hist[a^b]+=1
    else:raise ValueError(op)
 assert m==0 and not any(x.values()) and not any(z.values())
 return hist
def verify():
 rows=[]
 for d in (3,5):
    for b in 'xz':
        for direct in (False,True):
            c,_=noisy(build(d,b,direct));hist=propagate(c);other=Counter()
            for e in c.explain_detector_error_model_errors():
                key=0
                for t in e.dem_error_terms:
                    t=t.dem_target;key^=1<<(t.val if t.is_relative_detector_id() else c.num_detectors)
                other[key]+=len(e.circuit_error_locations)
            assert all(k for k in other) and {k:v for k,v in hist.items() if k}==other
            assert not any((k^(1<<c.num_detectors)) in hist for k in hist), 'ambiguous physical single'
            rows.append(dict(d=d,basis=b,direct=direct,circuit_sha256=h(c),alternatives=sum(hist.values()),nonzero_signatures=len(other),zero_alternatives=hist[0],exact_complete_histogram_equal=True,ambiguous_single_signatures=0,histogram_sha256=h(sorted(hist.items()))))
 return rows
if __name__=='__main__':print(json.dumps(verify(),indent=2))
