import os
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector,Pauli
from axiom_loop.vqc.hybrid import compile_hybrid, exact_expectation, Categorical, _thresholds
from axiom_gtc.exact_frame_simulator import Cyclo,CONE,CZERO
from apedp_dyn.nexus_qwp_r14 import exact_basis_probabilities

def check(n,gates,basis):
    p=compile_hybrid(n,gates,basis)
    qc=QuantumCircuit(n)
    for name,*qs in gates:getattr(qc,name.lower())(*qs)
    ref=Statevector.from_instruction(qc)
    for i,c in enumerate(basis):
        if c=='Y':qc.sdg(i)
        if c in 'XY':qc.h(i)
    mass,den=p.exact_probabilities()
    actual=np.array([(complex(m)/complex(den)).real for m in mass])
    np.testing.assert_allclose(actual,Statevector.from_instruction(qc).probabilities(),rtol=0,atol=2e-12)
    return p,ref,den,mass

@pytest.mark.parametrize('seed',range(40))
def test_random_exact(seed):
    rng=np.random.default_rng(seed)
    n=2+seed%5
    gates=[]
    for j in range(24):
        name=str(rng.choice(['H','S','SDG','X','Y','Z','T','TDG','CX','CZ','SWAP']+(['CCX','CCZ'] if n>=3 else [])))
        k=3 if name in ('CCX','CCZ') else 2 if name in ('CX','CZ','SWAP') else 1
        gates.append((name,*map(int,rng.choice(n,k,replace=False))))
    for basis in ('Z'*n,''.join(rng.choice(list('XYZ'),n))):
        p,ref,den,mass=check(n,gates,basis)
        for _ in range(3):
            s=''.join(rng.choice(list('IXYZ'),n))
            assert abs(complex(exact_expectation(n,gates,s))-ref.expectation_value(Pauli(s[::-1])))<2e-12

@pytest.mark.parametrize('seed',range(12))
def test_independent_cyclotomic(seed):
    rng=np.random.default_rng(seed)
    n=2+seed%4
    gates=[]
    for j in range(18):
        name=str(rng.choice(['H','S','SDG','X','Z','T','TDG','CX','CZ']))
        k=2 if name in ('CX','CZ') else 1
        gates.append((name,*map(int,rng.choice(n,k,replace=False))))
    basis='Z'*n
    p=compile_hybrid(n,gates,basis)
    m,d=p.exact_probabilities()
    for a,(c,e) in zip(m,exact_basis_probabilities(n,gates)):
        assert a==Cyclo(c,e)*d

def test_biased_ghz():
    g=[('H',0),('T',0),('H',0)]+[('CX',0,i) for i in range(1,40)]
    p=compile_hybrid(40,g)
    assert p.modes==('factor-local-exact',)
    assert p.uniform.rank==0 and len(p.biased)==1
    assert exact_expectation(40,g,'Z'+'I'*39)==Cyclo((0,1,0,-1),1)
    a=p.sample(100000,np.random.default_rng(42))
    assert np.all((a==0)|(a==(1<<40)-1))
    assert abs(np.mean(a!=0)-(1-2**-.5)/2)<.004

def test_mixed_components():
    gates=[('H',0),('CX',0,2),('H',1),('T',1),('H',1),('CX',1,3)]
    p,_,_,_=check(4,gates,'ZZZZ')
    assert set(p.modes)=={'factor-local-exact','clifford-affine'}
    assert p.component_sizes==(2,2)
    assert p.uniform.rank==1 and len(p.biased)==1

def test_exact_boundary_refinement():
    # 1/3 is not representable by a 64-bit cutoff. Feed its ambiguous
    # bucket through a deterministic custom BitGenerator is impractical;
    # check exact threshold interval and use rational mass on both sides.
    weights=(Cyclo((1,0,0,0)),Cyclo((2,0,0,0)))
    norm,cdf,cuts,aligned=_thresholds(weights)
    assert cuts==((1<<64)//3,) and aligned==(False,)
    assert (cdf[0].dyadic(-64)-norm*cuts[0]).real_sign()>0
    assert (cdf[0].dyadic(-64)-norm*(cuts[0]+1)).real_sign()<0
    c=Categorical((5,7),weights)
    out=c.sample(100000,np.random.default_rng(77))
    assert abs(np.mean(out==5)-1/3)<.006

def test_budget():
    with pytest.raises(ValueError):compile_hybrid(2,[('BAD',0)])
    with pytest.raises(ValueError):compile_hybrid(2,[('T',True)])
    p=compile_hybrid(1,[('T',0)])
    with pytest.raises(ValueError):p.sample(1_000_001,np.random.default_rng(2))
    with pytest.raises(ValueError):list(p.stream(1_000_000_001,np.random.default_rng(2)))

def test_bounded_nonlocal():
    # Nonlocal restrictions are typically found in random Clifford+T words.
    # Bounded exact fallback still matches the independent dense oracle.
    g=[('H',0),('T',0),('H',1),('T',1),('CX',0,1),('H',1)]
    p,_,_,_=check(2,g,'ZZ')
    assert sum(p.component_sizes)==2

def test_exact_ambiguous_bins_native():
    weights=(Cyclo((1,0,0,0)),Cyclo((2,0,0,0)))
    c=Categorical((5,7),weights)
    cut=(1<<64)//3
    tape=np.array([0,cut-1,cut,cut+1,(1<<64)-1,cut,cut],dtype=np.uint64)
    for seed in range(20):
        expected=[]
        rng=np.random.default_rng(seed)
        for word in tape:
            if word<cut:expected.append(5)
            elif word>cut:expected.append(7)
            else:
                extra=int(rng.bit_generator.random_raw())
                # 128-bit rational comparison, independent of production Cyclo.
                p=(int(word)<<64)|extra
                assert (p+1)*3!=(1<<128) and p*3!=(1<<128)
                expected.append(5 if (p+1)*3<1<<128 else 7)
        np.testing.assert_array_equal(c.decode_tape(tape,np.random.default_rng(seed)),expected)
        np.testing.assert_array_equal(c.decode_tape(tape,np.random.default_rng(seed),native=False),expected)
        np.testing.assert_array_equal(c.decode_tape(tape,np.random.default_rng(seed),native=False,method='compare'),expected)

def test_tiny_duplicate_cutoffs():
    # Several distinct CDFs fall in the same uint64 bin, including a zero floor.
    weights=(CONE.dyadic(100),CONE.dyadic(99),CONE-CONE.dyadic(100)*3)
    c=Categorical((1,2,3),weights)
    norm,cdf,cuts,aligned=_thresholds(weights)
    assert cuts==(0,0)
    tape=np.array([0,1,0,2,(1<<64)-1],dtype=np.uint64)
    np.testing.assert_array_equal(c.decode_tape(tape,np.random.default_rng(42)),c.decode_tape(tape,np.random.default_rng(42),native=False))

def test_discovery_fuses_nonlocal_measurement_factors():
    g=[('CZ',2,1),('S',0),('H',0),('S',3),('TDG',3),('TDG',2),('CZ',2,3),('TDG',3),
       ('S',3),('CX',0,1),('TDG',0),('CX',3,2),('H',3),('H',2),('H',1),('T',1)]
    p,_,_,_=check(4,g,'ZZZZ')
    assert p.modes==('factor-fused-exact',)
    assert p.frame_metrics[0]['measurement_factor_merges']>0
    # Link two independent small tensor groups through a cancelling Clifford
    # pair; graph has a single component but sparse frame readout can fuse
    # only measured conflict groups rather than all physical wires.
    n=40
    expanded=[]
    for q in range(0,n,4):
        expanded.extend((op,*(i+q for i in qs)) for op,*qs in g)
    for i in range(0,n-4,4):expanded.extend([('CX',i,i+4),('CX',i,i+4)])
    big=compile_hybrid(n,expanded)
    assert big.component_sizes==(40,) and big.modes==('factor-fused-exact',)
    assert big.frame_metrics[0]['measurement_factor_merges']>0
    out=big.sample(10000,np.random.default_rng(42))
    assert np.all(out>>40==0)

def test_tensor_portfolio_crosscheck():
    from axiom_loop.vqc.hybrid import portfolio_expectation
    g=[('H',0),('T',0),('H',0),('CX',0,1),('CX',1,2),('CX',2,3)]
    result=portfolio_expectation(4,g,'ZIII',tensor_crosscheck=True)
    assert result['exact']==Cyclo((0,1,0,-1),1).json()
    assert result['tensor']['agrees_1e-10']
    assert result['tensor']['discarded_norm_sum']<1e-12

@pytest.mark.parametrize('k',[2,8,16,128,256])
def test_prefix_classification_exact(k):
    rng=np.random.default_rng(42)
    weights=tuple(Cyclo((int(i),0,0,0)) for i in rng.integers(1,1000,k))
    c=Categorical(tuple(range(k)),weights)
    _,_,cuts,_=_thresholds(weights)
    tape=np.concatenate((rng.bit_generator.random_raw(30000),np.asarray(cuts,dtype=np.uint64)))
    expected=c.decode_tape(tape,np.random.default_rng(73),native=False)
    np.testing.assert_array_equal(c.decode_tape(tape,np.random.default_rng(73),method='prefix'),expected)
    np.testing.assert_array_equal(c.decode_tape(tape,np.random.default_rng(73),method='binary'),expected)

def test_discovery_nonuniform_translation_quotient():
    g=[('CX',2,0),('T',2),('TDG',1),('CZ',1,0),('TDG',1),('H',0),('H',0),('H',3),('S',2),
       ('CX',1,0),('S',3),('S',3),('CX',0,2),('TDG',1),('TDG',2),('TDG',0),('CZ',3,1),('T',3),('S',0),
       ('T',2),('H',3),('T',0),('TDG',3),('CZ',1,2),('CX',3,2),('H',2),('T',1),('CZ',2,0),('S',3),('H',1)]
    p,_,_,_=check(4,g,'ZZZZ')
    assert p.modes==('factor-fused-exact',)
    assert p.uniform.rank==2 and len(p.biased)==1 and len(p.biased[0].words)==2
