import hashlib,math
import numpy as np
import pytest
import stim
from tree_ghz import build,geometry,layers,sample,circuit_chunks

def test_all_widths():
    for n in list(range(1,1025))+[100000,10000000]:
        l=list(layers(n))
        assert len(l)==(n-1).bit_length()
        active=1;edges=0
        for a,b,off in l:
            assert a==0 and off==active and 0<b<=active and b+off<=n
            assert off>=b  # disjoint source/dest in each layer
            active+=b;edges+=b
        assert active==n and edges==n-1
        g=geometry(n,'balanced','x')
        assert g['cx']==n-1 and g['unitary_depth']==len(l)+2
        assert g['unitary_depth']<=geometry(n,'chain','x')['unitary_depth']

@pytest.mark.parametrize('n',[1,2,3,7,8,9,23,65])
def test_exact_state(n):
    # Compare independent Clifford tableau of preparation to chain state using
    # stabilizer generators X^n and Z0 Zi. No exponential statevector needed.
    for top in ('chain','balanced'):
        # remove terminal measurements
        c,_,_=build(n,'z',top)
        c=c[:-1]
        sim=stim.TableauSimulator();sim.do(c)
        assert sim.peek_observable_expectation(stim.PauliString('X'*n))==1
        for i in range(1,n):
            p=stim.PauliString(n);p[0]='Z';p[i]='Z'
            assert sim.peek_observable_expectation(p)==1

@pytest.mark.parametrize('n',[1,2,7,8,9,65,1234])
@pytest.mark.parametrize('basis',['x','z'])
def test_readout_equivalence(n,basis):
    # Same literal circuit and seed, old and new digest/counts must match.
    for method in ('literal-stim','exact-ghz-support'):
        a=sample(n,basis,129,99,method,batch=32,optimized=False)
        b=sample(n,basis,129,99,method,batch=32,optimized=True)
        assert a['measurement_sha256']==b['measurement_sha256'] and a['oracle']==b['oracle']
        assert b['passed']
    a=sample(n,basis,129,99,batch=32,readout='rotated')
    b=sample(n,basis,129,99,batch=32,readout='native')
    assert a['measurement_sha256']==b['measurement_sha256'] and a['oracle']==b['oracle']

def test_builders():
    for n in (1,9,100000):
        for basis in ('x','z'):
            for readout in ('native','rotated'):
                a,h,s=build(n,basis,builder='text',readout=readout)
                b,j,t=build(n,basis,builder='file',readout=readout)
                assert a==b and h==j and s==t
                assert h==hashlib.sha256(''.join(circuit_chunks(n,basis,'balanced',readout)).encode()).hexdigest()

def test_refusals():
    for args in [(10000001,'z',1,0),(1,'y',1,0),(1,'z',0,0),(1,'z',8193,0),(1,'z',1,-1)]:
        with pytest.raises(ValueError):sample(*args)
    with pytest.raises(ValueError):sample(1,'x',1,0,readout='bad')
    with pytest.raises(ValueError):sample(1,'x',1,0,topology='bad')
    with pytest.raises(ValueError):sample(10000000,'x',1,0,method='exact-ghz-support',batch=33)
