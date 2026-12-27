import copy
import pytest
from axiom_loop.research.omega_qdc import compile_problem,redesign_circuit,openqasm3
from apedp_dyn.omega_qdc_certificate import verify_boolean,verify_receipt,digest
S='axiom.qdc.problem/v1'
def table(n,f):return sum(int(f(x))<<x for x in range(1<<n))
def test_problem_first_shared_dirty_targets_and_routed():
    f=table(3,lambda x:(x&3)==3);p={'schema':S,'mode':'xor','inputs':3,'tables':[f]*3}
    r=compile_problem(p,orders=2);assert r['selected']['resources']['toffoli_like']==1
    assert r['baseline']['resources']['toffoli_like']==3 and r['selected']['width']==6
    assert verify_receipt(r)['status']=='REPLAYED_EXACT_SELECTED_CIRCUIT'
    q=compile_problem(p,orders=2,topology='line')
    assert q['feasible_baseline'] and verify_receipt(q)['resources']['toffoli_like']==1
    assert 'OPENQASM 3.0' in openqasm3(q['selected'])
    z=copy.deepcopy(q);z['selected']['resources']['gates']+=1
    with pytest.raises(ValueError):verify_receipt(z)
def test_source_recovery_and_scratch_guard():
    source={'width':5,'gates':[('CCX',0,1,3),('CCX',0,1,4)]}
    r=redesign_circuit(source,inputs=3,outputs=2,orders=2)
    assert r['selected']['resources']['toffoli_like']==1 and r['baseline']['label']=='source-incumbent'
    with pytest.raises(ValueError):redesign_circuit({'width':3,'gates':[('X',0)]},inputs=2)
    f=table(3,lambda x:x==7)
    r=compile_problem({'schema':S,'mode':'xor','inputs':3,'tables':[f]},max_width=4,orders=2)
    assert r['status']=='NO_CERTIFIED_FEASIBLE_CIRCUIT'
def test_phase_oracle_and_false_phase():
    t=table(3,lambda x:x==7);p={'schema':S,'mode':'phase','inputs':3,'tables':[t]}
    r=compile_problem(p,orders=2);assert r['selected']['resources']['toffoli_like']==1
    assert verify_receipt(r)['resources']['width']==3
    with pytest.raises(ValueError):verify_boolean(3,[t],True,3,[('CCZ',0,1,2),('NEG',)])
def test_bilinear_projection_and_phase():
    T=[[1,2],[2,3]]
    for mode,rows in [('bilinear',[1,2]),('bilinear_phase',[2])]:
        p={'schema':S,'mode':mode,'tensor':T,'rows':rows}
        r=compile_problem(p,topology='grid',orders=2)
        assert r['status']=='CERTIFIED' and verify_receipt(r)['resources']==r['selected']['resources']
def test_random_exact_ensemble_and_malformed():
    import random
    rng=random.Random(3017)
    for n in (3,4,5):
        for _ in range(5):
            p={'schema':S,'mode':'xor','inputs':n,'tables':[rng.getrandbits(1<<n) for i in range(3)]}
            r=compile_problem(p,orders=3)
            assert verify_receipt(r)['status'].startswith('REPLAYED')
            assert not [x for x in r['ledger'] if x['status']=='REJECTED_EXACT']
    with pytest.raises(ValueError):compile_problem({'schema':S,'mode':'xor','inputs':True,'tables':[1]})
    with pytest.raises(ValueError):verify_boolean(2,[8],False,3,[('CCX',False,1,2)])
    with pytest.raises(ValueError):verify_boolean(2,[8],False,4,[('CCX',0,1,2),('X',3)])
    with pytest.raises(ValueError):verify_boolean(2,[8],False,3,[('CCX',0,2,1)])

def test_exact_borrowed_dirty_output_avoids_clean_scratch():
    f=table(3,lambda x:x==7)
    r=compile_problem({'schema':S,'mode':'xor','inputs':3,'tables':[f,f]},max_width=5,orders=2)
    assert r['status']=='CERTIFIED' and r['selected']['width']==5
    assert r['selected']['resources']['toffoli_like']==4
    assert verify_receipt(r)['status'].startswith('REPLAYED')
    assert r['selected']['certificate']['method']=='exhaustive-input-and-target-bitsets'
