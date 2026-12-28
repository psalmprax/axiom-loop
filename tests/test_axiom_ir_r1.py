import json
from pathlib import Path
import pytest
from axiom_loop.ir.ff import Field,Bilinear
from axiom_loop.ir.rev import Node,Program,search,emit,verify_program
from axiom_loop.ir.compiler import optimize,certify
from axiom_loop.quantum.model import Circuit


def actual_ff12():
    raw=json.loads((Path(__file__).parents[1]/'docs/evidence/omega-gf12-rank42-baseline.json').read_text())
    return Bilinear(Field(12,raw['modulus']),tuple(tuple(t) for t in raw['terms']))


def test_actual_tensor_cache_frontier():
    t=actual_ff12(); gate_counts=[]
    for budget in range(3):
        c,p=optimize(t,budget)
        assert certify(t,c)['basis_products']==144
        assert len(c.clean)<=budget
        gate_counts.append(len(c.gates))
        assert p['resources']['toffoli']==42
    assert gate_counts==sorted(gate_counts,reverse=True)


def test_mutations():
    t=actual_ff12(); c,_=optimize(t,2)
    with pytest.raises(ValueError):
        certify(t,Circuit(c.wires,c.clean,c.gates+(('CX',0,24),)))
    with pytest.raises(ValueError):
        Bilinear(t.field,t.terms[:-1])
    with pytest.raises(ValueError):
        Field(4,17)


def test_exact_pebble_recomputation():
    # Chain requires changing lifetimes, rather than coloring a fixed eager DAG.
    p=Program(3,tuple([Node('and',0,1),Node('xor',1,3),Node('and',2,4),Node('xor',0,5)]),(6,))
    assert search(p,2)['status']=='INFEASIBLE'
    for budget in (3,4):
        r=search(p,budget); assert r['status']=='OPTIMAL'
        c=emit(p,r['actions'],budget)
        assert verify_program(p,c)['assignments']==16
    assert search(p,4,max_states=1)['status']=='UNKNOWN_LIMIT'


def test_allocator_rejects_bad_actions():
    p=Program(2,(Node('xor',0,1),),(2,))
    for actions in [(('copy',0),),(('toggle',0),('copy',0)),(('toggle',0),('copy',0),('copy',0),('toggle',0))]:
        with pytest.raises(ValueError): emit(p,actions,1)
    with pytest.raises(ValueError): emit(p,(('toggle',0),),0)


def test_dirty_unknown_never_assumed_zero():
    t=actual_ff12(); c,_=optimize(t,2)
    if c.clean:
        # dirty reclassification changes the input contract and must be rejected
        with pytest.raises(ValueError): certify(t,Circuit(c.wires,c.clean[1:],c.gates))


def test_cross_payload_and_joint_budget():
    import hashlib
    from copy import deepcopy
    from axiom_loop.ir.compiler import import_ff_payload,select_sequential
    f=Field(2,7); matrix=[[f.mul(1<<i,1<<j) for j in range(2)] for i in range(2)]
    terms=tuple((1<<i,1<<j,matrix[i][j]) for i in range(2) for j in range(2))
    t=Bilinear(f,terms); c,p=optimize(t,0)
    payload={'schema':'axiom.ff.mul-xor/v1','field':{'degree':2,'polynomial':7,'left_to_poly':[1,2],'right_to_poly':[1,2],'poly_to_out':[1,2]},'source_tensor':matrix,'terms':terms,'gates':c.gates,
       'source_tensor_sha256':hashlib.sha256(json.dumps(matrix,separators=(',',':')).encode()).hexdigest(),
       'resources':{'width':6,'scratch':0,'cx':len(c.gates)-4,'ccx':4,'cz':0},'interface':{'inputs':['left','right','target'],'outputs':['left','right','target XOR product'],'scratch':0,'bank_width':2,'target_initial_state':'arbitrary'}}
    imported,ic,cert=import_ff_payload(payload); assert cert['basis_products']==4
    assert ic==c
    assert select_sequential([(49,imported,(('import',ic),))],registered_width=840,scratch_cap=49)['width']==889
    assert select_sequential([(60,imported,(('import',ic),))],registered_width=840,scratch_cap=49)['status']=='INFEASIBLE_IN_CANDIDATE_SET'
    for key in ('basis','hash','counts','gates'):
        bad=deepcopy(payload)
        if key=='basis': bad['field']['left_to_poly'][1]=1
        elif key=='hash': bad['source_tensor_sha256']='bad'
        elif key=='counts': bad['resources']['ccx']=3
        else: bad['gates']=bad['gates'][:-1]
        with pytest.raises(ValueError): import_ff_payload(bad)


def test_receipt_window_commutation():
    from axiom_loop.ir.window import cancel,verify_cancellations
    a=[33,[0,1],None,None]; b=[33,[2,1],None,None]; z=[16,[1],None,None]
    seq=[a,b,a,z,a,z,a]
    live,pairs=cancel(seq)
    assert pairs==[(0,2)] and verify_cancellations(seq,pairs,live)['removed']==2
    with pytest.raises(ValueError): verify_cancellations(seq,[(4,6)], [i for i in range(len(seq)) if i not in (4,6)])
    guarded=[[129,[],None,42],a,a,[1,[],None,None]]
    assert cancel(guarded)[1]==[]


def test_source_inspired_predicate_pebble():
    from axiom_loop.ir.predicate import verify,plan,run
    a,b=verify(False),verify(True)
    assert (a['peak_local_workspace_excluding_target'],b['peak_local_workspace_excluding_target'])==(15,13)
    assert b['costed_toggles']-a['costed_toggles']==42
    assert (a['branch_assignments'],b['branch_assignments'])==(512,2048)
    p=plan(True); i=p.index(('erase','a1'))
    with pytest.raises(ValueError): run(p[:i]+(('x','a1'),)+p[i:],dict(a0=1,a1=1,b0=1,b1=1),0,0)


def test_immutable_chart_routing_and_covariance():
    from itertools import product
    from axiom_loop.ir.gauge import immutable_route,seqend_values
    f=Field(2,7)
    for a,b,c,t in product(range(4),repeat=4):
        if not (a or b):continue
        out,bit=immutable_route(f,a,b,c,t)
        assert out==t^f.mul(a or b,c)
        for m in (0,1):assert (m*bit)^(m*int(a==0))==0
    # Mutating low makes the previous chart bit unrecoverable by a new zero test.
    assert immutable_route(f,1,0,1,0)[1] != int((1^1)==0)
    A=((1,2,3),(2,3,1),(3,1,2));B=((3,1,1),(1,3,1),(2,2,1))
    for x in product(range(4),repeat=4):
        base=seqend_values(f,x,1,A,B,2)
        for l in (1,2,3):assert seqend_values(f,x,l,A,B,2)==tuple(f.mul(l,y) for y in base)
