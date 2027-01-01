import numpy as np
try:
    from .engine import *
except ImportError:
    from engine import *
try:
    from .benchmark import circuits,transfer
except ImportError:
    from benchmark import circuits,transfer
def dense(n,gates):
    z=np.zeros(1<<n,complex);z[0]=1
    ids=np.arange(1<<n)
    for name,*qs in gates:
        if name=='H':
            q=qs[0];j=ids[(ids>>q&1)==0];k=j^(1<<q);a=z[j].copy();b=z[k].copy();z[j]=(a+b)/np.sqrt(2);z[k]=(a-b)/np.sqrt(2)
        elif name=='X':z=z[ids^(1<<qs[0])]
        elif name=='SWAP':
            a,b=qs;m=((ids>>a)^(ids>>b))&1;z=z[ids^(m<<a)^(m<<b)]
        elif name=='CX':
            a,b=qs;z=z[ids^((ids>>a&1)<<b)]
        else:
            m=np.ones(len(z),bool)
            for q in qs:m&=(ids>>q&1).astype(bool)
            z[m]*=-1
    return z
def mean(state,x,z):
    n=len(state);ids=np.arange(n);xx=sum(1<<i for i in x);zz=sum(1<<i for i in z);mask=np.array([(-1)**((int(i)&zz).bit_count()%2)for i in ids])
    return np.vdot(state[ids^xx],state*mask)*(1j**len(set(x)&set(z))
    )
def test_dense_random():
    rng=np.random.default_rng(974536);checks=0
    for n in range(2,9):
        for trial in range(16):
            gs=[('H',i)for i in range(n)]
            for j in range(24):
                name=rng.choice(['X','Z','CX','CZ','SWAP']+(['CCZ']if n>=3 else []))
                k={'X':1,'Z':1,'CX':2,'CZ':2,'SWAP':2,'CCZ':3}[name];qs=tuple(map(int,rng.choice(n,k,replace=False)));gs.append((name,*qs))
            st=compile_state(n,gs);psi=dense(n,gs)
            for j in range(16):
                xx=np.flatnonzero(rng.integers(0,2,n)).tolist();zz=np.flatnonzero(rng.integers(0,2,n)).tolist()
                v=pauli_mean(st,xx,zz);exact=v['numerator']*2.**(-v['denominator_exponent']);assert abs(mean(psi,xx,zz)-exact)<2e-12
                checks+=1
    assert checks==1792
def test_chain_transfer():
    rng=np.random.default_rng(887)
    for n in (4,7,10):
        a,b=circuits(n);aa,bb=compile_state(n,a),compile_state(n,b);assert aa.sha()==bb.sha()
        for i in range(64):
            x=np.flatnonzero(rng.integers(0,2,n)).tolist();z=np.flatnonzero(rng.integers(0,2,n)).tolist();m=pauli_mean(bb,x,z)
            assert (m['numerator'],m['denominator_exponent'])==transfer(n,x,z)
def test_refusals():
    import pytest
    for gs in ([('H',0),('T',0)], [('H',0),('H',0)], [('H',0),('H',1),('X',0),('H',1)], [('H',0),('CCZ',0,1,1)]):
        with pytest.raises(Refused):compile_state(2,gs)
def test_omitted_phase_detected():
    a,b=circuits(7);b.pop(8);assert compile_state(7,a).sha()!=compile_state(7,b).sha()
