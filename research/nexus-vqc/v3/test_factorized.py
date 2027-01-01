import itertools
import numpy as np
import pytest
import stim
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from axiom_loop.vqc.factorized import compile_template, SamplingPlan, TemplateBank

def circuits(width,gates,basis=None):
    s=stim.Circuit()
    q=QuantumCircuit(width)
    for name,*qs in gates:
        s.append({'SDG':'S_DAG','CX':'CX'}.get(name,name),qs)
        getattr(q,{'SDG':'sdg'}.get(name,name.lower()))(*qs)
    if basis is not None:
        for i,b in enumerate(basis):
            if b=='Y': s.append('S_DAG',[i]); q.sdg(i)
            if b in 'XY': s.append('H',[i]); q.h(i)
    return s,q

def random_gates(rng,n,count):
    gates=[]
    for _ in range(count):
        name=rng.choice(['H','S','SDG','X','Y','Z','CX','CZ','SWAP'] if n>1 else ['H','S','SDG','X','Y','Z'])
        arity=2 if name in ('CX','CZ','SWAP') else 1
        gates.append((str(name),*map(int,rng.choice(n,arity,replace=False))))
    return gates

@pytest.mark.parametrize('seed',range(32))
def test_independent_oracles(seed):
    rng=np.random.default_rng(seed)
    n=1+seed%6
    gates=random_gates(rng,n,40)
    t=compile_template(n,gates)
    s,q=circuits(n,gates)
    sim=stim.TableauSimulator()
    sim.do(s)
    for _ in range(60):
        p=''.join(rng.choice(list('IXYZ'),n))
        assert t.expectation(p)==sim.peek_observable_expectation(stim.PauliString(p))
    for basis in ('Z'*n,''.join(rng.choice(list('XYZ'),n))):
        _,qc=circuits(n,gates,basis)
        prob=Statevector.from_instruction(qc).probabilities()
        support=t.support(basis)
        expected=np.zeros(1<<n)
        for word in range(1<<support.rank):
            value=support.decode(word)
            assert expected[value]==0
            expected[value]=2.**-support.rank
        np.testing.assert_allclose(prob,expected,atol=1e-12,rtol=0)
        tape=rng.bit_generator.random_raw(300)
        plan=SamplingPlan(support)
        truth=np.array([support.decode(int(x)) for x in tape],dtype=np.uint64)
        np.testing.assert_array_equal(plan.sample(tape),truth)
        np.testing.assert_array_equal(plan.sample(tape,native=False),truth)

def test_ghz_phase_noncontiguous():
    t=compile_template(6,[('H',0),('CX',0,2),('CX',2,4),('Z',4),('H',1),('CX',1,5)])
    assert tuple(q for q,r in t.components)==((0,2,4),(1,5),(3,))
    assert t.expectation('XIXIXI')==-1
    assert t.expectation('IXIIIX')==1
    assert t.expectation('IIIZII')==1
    assert t.support().rank==2

def test_canonical_reuse_and_limits():
    bank=TemplateBank(12)
    bank.add(3,[('H',0),('CX',0,1),('CX',0,2)],2)
    bank.add(3,[('H',0),('CX',0,2),('CX',0,1),('Z',1),('Z',1)],2)
    assert bank.active==12 and bank.distinct_states==1
    assert bank.jobs[0][1] is bank.jobs[1][1]
    with pytest.raises(ValueError): bank.add(1,[],1)
    assert bank.active==12
    np.testing.assert_array_equal(bank.sample(0,np.array([0,1],dtype=np.uint64)),[0,7])

@pytest.mark.parametrize('gates',[[('T',0)],[('CX',0,0)],[('X',True)],[('H',1)],['H'],[('BOGUS',0)]])
def test_bad_input(gates):
    with pytest.raises(ValueError): compile_template(1,gates)

def test_wide_modes():
    rng=np.random.default_rng(42)
    tapes=rng.bit_generator.random_raw(4000)
    for n,r in [(64,0),(64,1),(64,8),(64,12),(64,13),(64,63),(64,64)]:
        g=[('H',i) for i in range(r)]
        if 0<r<n:g += [('CX',i,n-1) for i in range(r)]
        p=SamplingPlan(compile_template(n,g).support())
        truth=np.array([p.support.decode(int(x)) for x in tapes],dtype=np.uint64)
        np.testing.assert_array_equal(p.sample(tapes),truth)
        np.testing.assert_array_equal(p.sample(tapes,native=False),truth)

def test_full_capacity():
    bank=TemplateBank()
    gates=[('H',0)]+[('CX',0,i) for i in range(1,40)]
    bank.add(40,gates,250000)
    assert bank.active==10_000_000
    tape=np.random.default_rng(9).bit_generator.random_raw(250000)
    a=bank.sample(0,tape)
    assert len(a)==250000 and np.all((a==0)|(a==(1<<40)-1))
    assert 0<np.count_nonzero(a)<len(a)

def test_bad_tape():
    plan=SamplingPlan(compile_template(2,[('H',0)]).support())
    with pytest.raises(ValueError): plan.sample(np.zeros(4,dtype=np.int64))
    with pytest.raises(ValueError): plan.sample(np.zeros((2,2),dtype=np.uint64))

@pytest.mark.parametrize('rank',[0,1,7,8,9,12,13,16,24,32,33,64])
def test_compact_rng_native_equals_numpy(rank):
    gates=[('H',i) for i in range(rank)]
    if 0<rank<64:gates += [('CX',i,63) for i in range(rank)]
    plan=SamplingPlan(compile_template(64,gates).support())
    for count in (1,7,8,9,8193):
        a=plan.sample_random(count,np.random.default_rng(42))
        b=plan.sample_random(count,np.random.default_rng(42),native=False)
        np.testing.assert_array_equal(a,b)
        assert len(a)==count

def test_malformed_support_rejected():
    from axiom_loop.vqc.factorized import AffineSupport
    for args in [(0,0,()),(65,0,()),(4,16,()),(4,0,(0,)),(4,0,(1,1)),(4,0,(16,)),(4,0,[1])]:
        with pytest.raises(ValueError): AffineSupport(*args)
    plan=SamplingPlan(AffineSupport(4,0,(3,)))
    with pytest.raises(AttributeError): plan.rank=100

def test_calibration_exact_distribution():
    from axiom_loop.vqc.factorized import calibrate
    plan=SamplingPlan(compile_template(4,[('H',0),('CX',0,1),('CX',1,2),('CX',2,3)]).support())
    selected=calibrate(plan,1024,73)
    assert selected.calibration_ns>0 and selected.method in dict(selected.median_ns)
    assert selected.median_ns==tuple(selected.median_ns)
    a=selected.sample(30000,np.random.default_rng(42))
    assert np.all((a==0)|(a==15))
    assert abs(np.mean(a==15)-.5)<.02
    with pytest.raises(ValueError): calibrate(plan,250001)
