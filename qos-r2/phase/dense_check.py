"""Independent full-state and bounded affine-model proof diagnostics."""
import sys,json,hashlib,itertools
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'qos100k'/'audit'))
from oracle import dense_state,dense_expectation

def tapes(n,k,chain,complement=False):
    a=[3*j for j in range(k)]
    h=[('H',i) for i in range(n)]
    z=[('CZ',i,i+1) for i in range(n-1)] if chain else []
    cubic=[g for q in a for g in [('CCZ',q,q+1,q+2),('CCZ',q,q+1,q+3)]]
    chart=[('CCZ',q,q+1,q+2) for q in a]+[('CX',q+3,q+2) for q in a]
    if complement:
        chart += [('X',q+2) for q in a]
        z1=[g for g in z if g[1] not in a]
    else:z1=z
    return h+z+cubic,h+chart+z1
def support_rank(rows):
    basis={}
    for x in rows:
        while x:
            t=x.bit_length()-1
            if t not in basis:basis[t]=x;break
            x^=basis[t]
    return len(basis)
def run():
    amplitudes=paulis=mutants=cases=old_depth_checks=old_grouping_counterexamples=0;worst=0.
    rng=np.random.default_rng(20261231160411)
    for n in range(4,13):
      for k in range(1,(n-1)//3+1):
       for chain,comp in [(False,False),(True,False),(True,True)]:
        base,chart=tapes(n,k,chain,comp)
        x,y=dense_state(n,base),dense_state(n,chart)
        hp=[('H',i) for i in range(n)]
        z=[('CZ',i,i+1) for i in range(n-1)] if chain else []
        cx=[('CX',3*i+2,3*i+3) for i in range(k)]
        cc=[('CCZ',3*i,3*i+1,3*i+3) for i in range(k)]
        layers=[cx[::2],cc[::2],cx[::2]+cx[1::2],cc[1::2],cx[1::2]]
        for layer in layers:
            used=[q for gate in layer for q in gate[1:]]
            assert len(used)==len(set(used))
        old_scheduled=hp+z+[gate for layer in layers for gate in layer]
        assert np.max(np.abs(x-dense_state(n,old_scheduled)))<1e-13
        old_depth_checks+=1
        if k>=2:
            bad_group=hp+z+cx+cc[::2]+cc[1::2]+cx
            assert np.max(np.abs(x-dense_state(n,bad_group)))>1e-4
            old_grouping_counterexamples+=1
        err=float(np.max(np.abs(x-y)));worst=max(worst,err)
        assert err<1e-13
        amplitudes+=len(x);cases+=1
        for _ in range(24):
            p=[(q,str(rng.choice(['X','Y','Z']))) for q in rng.choice(n,size=int(rng.integers(1,n+1)),replace=False)]
            p=[(int(q),v)for q,v in p]
            assert abs(dense_expectation(x,p,n)-dense_expectation(y,p,n))<1e-12
            paulis+=1
        # Drop a required chart CX, or a required non-Clifford gate.
        for index in [n,n+k]:
            bad=chart[:index]+chart[index+1:]
            assert np.max(np.abs(x-dense_state(n,bad)))>1e-4;mutants+=1
        if comp:
            bad=chart[:n+2*k]+chart[n+2*k+1:]
            assert np.max(np.abs(x-dense_state(n,bad)))>1e-4;mutants+=1
    # In direct-block coordinates each 3-form contraction with a nonzero
    # covector is a rank-2 alternating matrix. Confirm rank locus on up to4 blocks.
    checked=0;locus=[]
    for k in range(1,5):
        d=3*k;found=0
        for v in range(1,1<<d):
            mat=[0]*d
            for j in range(k):
                a,b,c=3*j,3*j+1,3*j+2
                for q,r,s in [(a,b,c),(b,a,c),(c,a,b)]:
                    if v>>q&1:mat[r]^=1<<s;mat[s]^=1<<r
            r=support_rank(mat)
            active=sum(bool(v&(7<<(3*j)))for j in range(k))
            assert r==2*active
            found+=r==2;checked+=1
        assert found==7*k;locus.append([k,found])
    out=dict(passed=True,cases=cases,full_complex_amplitudes=amplitudes,signed_pauli_expectations=paulis,deliberate_gate_omissions_rejected=mutants,maximum_amplitude_delta=worst,old_five_sandwich_layer_cases=old_depth_checks,invalid_all_open_grouping_detected=old_grouping_counterexamples,rank_locus_vectors_checked=checked,rank2_nonzero_locus=locus)
    (P/'dense-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':run()
