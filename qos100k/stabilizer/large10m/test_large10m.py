import numpy as np
import pytest
import stim
from large10m import build,sample

@pytest.mark.parametrize('n',[1,2,7,8,9,65])
@pytest.mark.parametrize('basis',['z','x'])
def test_exact_support(n,basis):
    # Compare sampled outcomes to independent Stim tableau API on small cases.
    c=build(n,basis)
    assert c.num_qubits==n and c.num_measurements==n
    s=c.compile_sampler(seed=13).sample(1024)
    for method in ('literal-stim','exact-ghz-support'):
        out=[]
        r=sample(n,basis,1024,99,method,observer=lambda a:out.extend(np.unpackbits(a,axis=1,bitorder='little')[:,:n].tolist()))
        a=np.array(out)
        assert r['passed']
        assert np.all(a==a[:,:1]) if basis=='z' else np.all(a.sum(axis=1)%2==0)
        if basis=='z' or n==1:
            assert set(map(tuple,a))==set(map(tuple,s))
        else:
            assert np.all(np.abs(a.mean(axis=0)-s.mean(axis=0)) < .12)
        if n>1 and basis=='x':
            assert np.all(np.abs(a.mean(axis=0)-.5)<.1)
def test_refusals():
    for args in [(10_000_001,'z',1,0),(1,'y',1,0),(1,'z',0,0),(1,'z',8193,0),(1,'z',1,-1)]:
        with pytest.raises(ValueError): sample(*args)
    with pytest.raises(ValueError): sample(1,'z',1,0,method='arbitrary')
    with pytest.raises(ValueError): sample(1,'z',1,0,batch=257)
