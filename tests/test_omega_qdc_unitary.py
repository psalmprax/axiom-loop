import copy,json,random
import pytest
from axiom_loop.research.omega_qdc_unitary import compile_unitary,redesign_unitary,openqasm3
from apedp_dyn.omega_qdc_unitary import replay

def p(mode,n,**kw):return dict(schema='axiom.qdc.unitary/v1',mode=mode,qubits=n,**kw)
def test_qft_native_and_routed():
    for topo in (None,'line','ring','grid'):
        r=compile_unitary(p('qft',3),topology=topo);s=r['selected']['certificate']['resources'];b=r['baseline']['certificate']['resources']
        assert s['t']==15<b['t']==21 and s['width']==b['width']==4
        assert replay(json.loads(json.dumps(r)))['columns']==8
        assert 'OPENQASM 3.0' in openqasm3(r)

def test_pauli_cancellation_and_shared_basis():
    r=compile_unitary(p('pauli',3,rotations=[('XYI',1),('IYZ',1),('XYI',7)]),topology='line')
    assert r['selected']['certificate']['resources']['t']==1 and replay(r)
    assert all(x['status']!='REJECTED' for x in r['ledger'])
    bad=copy.deepcopy(r);bad['selected']['gates']+=(('G1',),)
    with pytest.raises(ValueError):replay(bad)
    bad=copy.deepcopy(r);bad['selected']['certificate']['resources']['t']=True
    with pytest.raises(ValueError):replay(bad)
    bad=copy.deepcopy(r);bad['bounds']['t']=0
    with pytest.raises(ValueError):replay(bad)
    assert compile_unitary(p('qft',3),bounds={'width':3})['status']=='NO_CERTIFIED_FEASIBLE_CIRCUIT'

def test_source_general_signed_clifford_frame():
    rng=random.Random(38491)
    for _ in range(8):
        g=[]
        for j in range(16):
            op=rng.choice(['H','S','SDG','T','TDG','X','Z','CX'])
            q=rng.randrange(3);g.append((op,q,(q+1)%3) if op=='CX' else (op,q))
        r=redesign_unitary({'width':3,'gates':g},3)
        assert replay(r) and all(x['status']!='REJECTED' for x in r['ledger'])
    r=redesign_unitary({'width':3,'gates':[('CCX',0,1,2),('T',2),('CCX',0,1,2)]},2)
    assert r['selected']['certificate']['resources']['t']<=9 and replay(r)
    r=redesign_unitary({'width':3,'gates':[('H',2),('H',2),('T',0)]},1)
    assert r['selected']['width']==1 and replay(r)

def test_dirty_proof_sees_measurement_and_phase():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/research'))
    from omega_qdc_dirty_lifetime import check_lifetime
    def ev(o,*q):return (o,q,None,None)
    # Compute, use, then undo use and compute: dirty restoration.
    assert check_lifetime([ev(33,0,2),ev(33,2,1),ev(33,2,1),ev(33,0,2)],2,0)['status']=='PROVED_DIRTY_SUBSTITUTION'
    assert check_lifetime([ev(33,2,1)],2,0)['status']=='NOT_PROVED'
    assert check_lifetime([ev(16,2)],2,0)['status']=='NOT_PROVED'
    assert check_lifetime([(80,(2,),0,None)],2,0)['status']=='MEASUREMENT_EQUALITY_NOT_PROVED'

def test_versioned_architecture_dispatch():
    from axiom_loop.research.omega_qdc import compile_architecture,export_architecture
    for spec in (p('qft',1),{'schema':'axiom.qdc.problem/v1','mode':'xor','inputs':1,'tables':[2]}):
        r=compile_architecture(spec);assert export_architecture(r).startswith('OPENQASM 3.0;')
