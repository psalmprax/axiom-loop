"""Compile a small legal-syndrome index into actual X/CX/CCX gates.

The extension to invalid syndrome states is a deterministic permutation.
A borrowed (not clean) bit realizes high-control X recursively, and is
restored on *all* states. Exhaustive bit-parallel simulation checks the
complete unitary permutation on 13 wires. This is intentionally a small
existence construction, not a practical full DQI compiler.
"""
from itertools import combinations,product
from collections import Counter
import json
from scientia_x.omega_syndrome_index import rank_pattern
from apedp_dyn.omega_syndrome_index_certificate import multiplicative

def mcx(controls,t,width):
    controls=tuple(controls)
    if len(controls)<=2:
        yield ("X","CX","CCX")[len(controls)],(*controls,t);return
    d=next(i for i in range(width) if i!=t and i not in controls)
    k=(len(controls)+1)//2;a,b=controls[:k],controls[k:]
    for _ in range(2):
        yield from mcx(a,d,width)
        yield from mcx((*b,d),t,width)

def adjacent(a,b,n,width):
    target=(a^b).bit_length()-1
    if (a^b).bit_count()!=1:raise ValueError("not adjacent")
    controls=[x for x in range(n) if x!=target]
    neg=[x for x in controls if not a>>x&1]
    for i in neg:yield "X",(i,)
    yield from mcx(controls,target,width)
    for i in reversed(neg):yield "X",(i,)

def transpose(a,b,n,width):
    path=[a];z=a
    for i in range(n):
        if (a^b)>>i&1:z^=1<<i;path.append(z)
    pairs=list(zip(path,path[1:]))
    for x,y in pairs+pairs[-2::-1]:yield from adjacent(x,y,n,width)

def desired(mode="canonical"):
    p=0b1011;points=[1]
    for _ in range(6):points.append(multiplicative(points[-1],2,p))
    mapping={}
    for w in range(3):
        for pos in combinations(range(7),w):
            for vals in product(range(1,8),repeat=w):
                z=[0]*4
                for j,v in zip(pos,vals):
                    for i in range(4):v=multiplicative(v,points[j],p);z[i]^=v
                x=sum(v<<(3*i) for i,v in enumerate(z))
                if x in mapping:raise ValueError("collision")
                mapping[x]=rank_pattern(7,8,2,pos,vals)
    valid=len(mapping)
    if mode in ("compact","compact-shared"):
        # Preserve legal low-half states; pair legal high-half states with
        # invalid low-half states. Minimum total Hamming distance among such
        # disjoint swaps. This alternative index is NOT the combinadic index.
        import numpy as np
        from scipy.optimize import linear_sum_assignment
        high=sorted(x for x in mapping if x>=2048)
        free=sorted(set(range(2048))-set(mapping))
        cost=np.bitwise_count(np.asarray(high,dtype=np.uint16)[:,None]^np.asarray(free,dtype=np.uint16)[None,:])
        rows,cols=linear_sum_assignment(cost)
        if len(rows)!=len(high):raise ValueError("insufficient compact states")
        target=list(range(4096))
        for r,c in zip(rows,cols):
            a,b=high[int(r)],free[int(c)];target[a],target[b]=b,a
        if not all(target[x]<2048 for x in mapping):raise ValueError("not compact")
        return target,valid
    missing=iter(sorted(set(range(4096))-set(mapping.values())))
    return [mapping[i] if i in mapping else next(missing) for i in range(4096)],valid

def merged_cubes(values,mask):
    cubes={(mask,v&mask) for v in values}
    while True:
        used=set();after=set()
        for m,v in sorted(cubes):
            if (m,v) in used:continue
            partner=None
            for b in range(m.bit_length()):
                bit=1<<b
                if m&bit and (m,v^bit) in cubes and (m,v^bit) not in used:
                    partner=(m,v^bit);after.add((m^bit,v&(m^bit)));break
            if partner is None:after.add((m,v))
            else:used.add(partner)
            used.add((m,v))
        if len(after)==len(cubes):return sorted(after)
        cubes=after

def cube_gates(cubes,t,n,width):
    for mask,v in cubes:
        ctrl=[i for i in range(n) if mask>>i&1]
        neg=[i for i in ctrl if not v>>i&1]
        for i in neg:yield "X",(i,)
        yield from mcx(ctrl,t,width)
        for i in reversed(neg):yield "X",(i,)

def anf_gates(values,t,n,width):
    others=[i for i in range(n) if i!=t];a=[0]*(1<<len(others))
    for v in values:a[sum(((v>>i)&1)<<j for j,i in enumerate(others))]=1
    for i in range(len(others)):
        for mask in range(len(a)):
            if mask>>i&1:a[mask]^=a[mask^(1<<i)]
    for mask,x in enumerate(a):
        if x:yield from mcx([i for j,i in enumerate(others) if mask>>j&1],t,width)

def run(mode="canonical"):
    target,valid=desired(mode);n=12;width=13;size=1<<width
    wire=[sum(1<<x for x in range(size) if x>>i&1) for i in range(width)]
    full=(1<<size)-1;counts=Counter();current=list(range(1<<n));inverse=current[:];pairs=0;selected={}
    def emit(gates):
        for op,q in gates:
            counts[op]+=1
            if op=="X":wire[q[0]]^=full
            if op=="CX":wire[q[1]]^=wire[q[0]]
            if op=="CCX":wire[q[2]]^=wire[q[0]]&wire[q[1]]
    if mode=="compact-shared":
        # Disjoint output swaps commute. Batch single-coordinate swaps by
        # target, and synthesize their exact Boolean controls as cubes/ANF.
        groups={};other=[]
        for i,j in enumerate(target):
            if target[j]!=i:raise ValueError("compact mapping not involution")
            if i>=j:continue
            pairs+=1
            if (i^j).bit_count()==1:groups.setdefault((i^j).bit_length()-1,[]).append(i)
            else:other.append((i,j))
        for t,values in groups.items():
            mask=(1<<n)-1^(1<<t)
            options={"minterms":list(cube_gates([(mask,v) for v in values],t,n,width)),
                     "cubes":list(cube_gates(merged_cubes(values,mask),t,n,width)),
                     "anf":list(anf_gates(values,t,n,width))}
            key=min(options,key=lambda k:(sum(op=="CCX" for op,q in options[k]),len(options[k])))
            selected[str(t)]={"method":key,"swaps":len(values),"costs":{k:sum(op=="CCX" for op,q in g) for k,g in options.items()}}
            emit(options[key])
        for a,b in other:emit(transpose(a,b,n,width))
    else:
        for i,want in enumerate(target):
            got=current[i]
            if got==want:continue
            j=inverse[want];emit(transpose(got,want,n,width))
            current[i],current[j]=current[j],current[i];inverse[got],inverse[want]=j,i;pairs+=1
        if current!=target:raise ValueError("permutation synthesis")
    for x in range(size):
        actual=sum(((v>>x)&1)<<i for i,v in enumerate(wire))
        expect=target[x&4095]|(x&4096)
        if actual!=expect:raise ValueError("gate simulation mismatch")
    return {"status":"EXACT_SMALL_REVERSIBLE_INDEX","mode":mode,"syndrome_wires":12,"borrowed_dirty_wires":1,"valid_syndromes":valid,
            "clean_data_wires_after_transform":1,"compiled_gates":dict(counts),"transpositions":pairs,"selected_controls":selected,
            "verified_basis_states":size,"dirty_borrow_restored":True,"scale":"GF(8), m=7, k=2; not the production 900-qubit decoder"}
if __name__=="__main__":
    import sys
    print(json.dumps(run(sys.argv[1] if len(sys.argv)>1 else "canonical"),indent=2))
